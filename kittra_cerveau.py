# kittra_cerveau.py - SNG V7.5 - Chef d'orchestre CORRIGE
# CORRIGE V7.5 : Le cerveau passe son CALCUL STRICT aux coupons, les coupons n'inventent plus les %
import os, json, re
from datetime import datetime
from kittra_api import agent_web
from kittra_llm import analyser_un_match

# CORRIGE V7.5 : On essaye d'importer construire_coupons, mais si il invente les %, on utilise notre calcul strict
try:
    from kittra_coupons import construire_coupons
except Exception:
    construire_coupons = None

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

    # V7.5 : On RECUPERE le calcul strict du cerveau kittra_llm.py, on ne laisse plus coupons l'inventer
    v1 = ana.get("pct_V1", 33)
    n_pct = ana.get("pct_N", 34)
    v2 = ana.get("pct_V2", 33)
    mtfin = ana.get("mtfin_sur", "V1/V1")

    # V7.5 : On passe le calcul strict à construire_coupons
    if construire_coupons:
        try:
            # On donne le calcul strict en plus, pour que kittra_coupons l'utilise
            ana["pct_strict"] = (v1, n_pct, v2)
            ana["mtfin_sur"] = mtfin
            coupons, (s, o) = construire_coupons(A1, B1, ana, stats)
        except Exception:
            coupons = None
    else:
        coupons = None

    # V7.5 : Si kittra_coupons n'existe pas ou a planté, on construit les coupons nous-mêmes avec le CALCUL STRICT
    # Plus jamais de 46% inventé
    if not coupons:
        if v1 >= n_pct and v1 >= v2:
            sur_txt = f"{A1} vs {B1} = V1/V1"
            sur_pct = v1
            double_txt = "1X"
            double_pct = v1 + n_pct - 6
        elif v2 >= v1 and v2 >= n_pct:
            sur_txt = f"{A1} vs {B1} = V2/V2"
            sur_pct = v2
            double_txt = "2X"
            double_pct = v2 + n_pct - 6
        else:
            sur_txt = f"{A1} vs {B1} = X/X"
            sur_pct = n_pct
            double_txt = "1X"
            double_pct = v1 + n_pct - 6
        oppose_pct = 100 - sur_pct
        if oppose_pct > 75:
            oppose_pct = 75
        coupons = [
            {"nom": "COUPON 1 - SUR - SIMPLE", "contenu": sur_txt, "mise": "40%", "pct": sur_pct},
            {"nom": "COUPON 2 - PRUDENT - DOUBLE CHANCE", "contenu": f"{A1} vs {B1} = {double_txt}", "mise": "20%", "pct": double_pct},
            {"nom": "COUPON 3 - OPPOSE", "contenu": f"{A1} vs {B1} = X/X", "mise": "20%", "pct": oppose_pct},
            {"nom": "COUPON 4 - OVER / UNDER", "contenu": f"{A1} vs {B1} = Over 1.5 buts", "mise": "10%", "pct": 60},
            {"nom": "COUPON 5 - MT/FIN SECURISE", "contenu": f"{A1} vs {B1} = {mtfin} OU X/X", "mise": "10%", "pct": max(10, sur_pct - 5)},
        ]
        s, o = sur_txt, "X/X"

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
        f"Calcul Strict V7.5: V1 {v1}% - N {n_pct}% - V2 {v2}%\n"
        f"━━━━━━━━━━━━━━\n{txt}━━━━━━━━━━━━━━\n"
        f"5 coupons = 5 tickets, MEME match.\n"
        f"Choisis, clique ⚪ -> 🔵"
    )
    return final, coupons
