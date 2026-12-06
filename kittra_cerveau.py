# kittra_cerveau.py - SNG V6.4 - Chef d'orchestre CORRIGE
# Ne plante plus si dossier systeme manque sur GitHub
import os, json, re
from datetime import datetime
from kittra_api import agent_web
from kittra_llm import analyser_un_match
from kittra_coupons import construire_coupons

# CORRIGE SNG - Import systeme blindé
# Avant : from systeme.equipe import get_equipe -> plantait si dossier absent
# Après : si systeme manque, on utilise fallback INCONNU et le bot continue
try:
    from systeme.equipe import get_equipe
except Exception:
    def get_equipe(nom: str):
        return {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise"}

F = "kittra_memoire.json"

def charger_memoire():
    if os.path.exists(F):
        try:
            return json.load(open(F, encoding="utf-8"))
        except Exception:
            pass
    return {"equipes": {}, "historique_coupons": [], "derniers_coupons": []}

def sauver_memoire(m):
    try:
        json.dump(m, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception:
        pass

def cerveau_controle_corps(A1, B1, A2=None, B2=None, callback=None, info_manuelle="", prompt_extra=None):
    A1 = A1.strip().title()
    B1 = B1.strip().title()
    m = charger_memoire()
    # Utilise systeme/equipe.py si dispo, sinon INCONNU
    for eq in [A1, B1]:
        if eq not in m["equipes"]:
            try:
                m["equipes"][eq] = get_equipe(eq)
            except Exception:
                m["equipes"][eq] = {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise"}
    sauver_memoire(m)

    if callback:
        callback(f"Cerveau cherche {A1} vs {B1}...")

    infos, source, stats = agent_web(A1, B1)
    ana = analyser_un_match(A1, B1, infos, source)
    coupons, (s, o) = construire_coupons(A1, B1, ana, stats)

    m = charger_memoire()
    m["derniers_coupons"] = coupons
    m["historique_coupons"].append({
        "matchs": f"{A1} vs {B1}",
        "coupons": coupons,
        "heure": str(datetime.now()),
        "source": source
    })
    sauver_memoire(m)

    def clean(v):
        v = str(v).strip()
        if not v or v.lower() in ["manquant", "manquant -", "none", "info manquante", "manquant."]:
            return "-"
        return v

    def get(champ):
        mm = re.search(champ + r"\s*:\s*([^|]+)", ana["rep70"])
        return clean(mm.group(1) if mm else "-")

    forme_a = get("FORME_A")
    forme_b = get("FORME_B")
    buteur_a = get("BUTEUR_A")
    buteur_b = get("BUTEUR_B")
    blesses_a = get("BLESSES_A")
    blesses_b = get("BLESSES_B")
    date_m = get("DATE")

    txt = ""
    for c in coupons:
        txt += f"\n{c['nom']}\nContenu: {c['contenu']} | Mise: {c['mise']} | Pct: {c['pct']}%\n"

    final = (
        f"⚽ {A1} vs {B1}\n"
        f"📅 {date_m}\n"
        f"Source: {source}\n\n"
        f"Forme {A1}: {forme_a}\n"
        f"Forme {B1}: {forme_b}\n"
        f"Buteur {A1}: {buteur_a}\n"
        f"Buteur {B1}: {buteur_b}\n"
        f"Absents {A1}: {blesses_a}\n"
        f"Absents {B1}: {blesses_b}\n"
        f"━━━━━━━━━━━━━━\n{txt}━━━━━━━━━━━━━━\n"
        f"5 coupons = 5 tickets, MEME match.\n"
        f"Choisis, clique ⚪ -> 🔵"
    )
    return final, coupons
