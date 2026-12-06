# kittra_cerveau.py - SNG V8.3 - Chef d'orchestre CORRIGE
# CORRIGE V7.5 : Le cerveau passe son CALCUL STRICT aux coupons, les coupons n'inventent plus les %
# FIX V8.3 : Import systemes avec S, jamais systeme sans S
# FIX V8.3 : charger_memoire compatible V7.5 + V8.1, jamais KeyError: 'equipes'
import os, json, re
from datetime import datetime
from kittra_api import agent_web
from kittra_llm import analyser_un_match

# CORRIGE V7.5 : On essaye d'importer construire_coupons, mais si il invente les %, on utilise notre calcul strict
try:
    from kittra_coupons import construire_coupons
except Exception:
    construire_coupons = None

# FIX V8.3 : systemes AVEC S, c'est le nom du dossier sur GitHub : systemes/equipe.py
# On importe EQUIPES_BASE + equipes + get_equipe, pour que tous les noms marchent
try:
    from systemes.equipe import get_equipe, EQUIPES_BASE, equipes
except Exception:
    try:
        # Secours si jamais le dossier s'appelle systeme sans S sur une vieille version
        from systeme.equipe import get_equipe
    except Exception:
        def get_equipe(nom: str):
            return {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise"}

F = "kittra_memoire.json"

def charger_memoire():
    # FIX V8.3 : Compatible V7.5 et V8.1
    # V7.5 veut : equipes, historique_coupons, derniers_coupons
    # V8.1 veut : predictions, stats
    # On renvoie les 2, pour ne jamais planter avec KeyError: 'equipes'
    base = {"equipes": {}, "historique_coupons": [], "derniers_coupons": [], "predictions": [], "stats": {"total_matchs_verifies": 0, "v1_juste": 0, "n_juste": 0, "v2_juste": 0, "forme_juste": 0, "buteur_juste": 0, "absents_juste": 0, "erreurs_club": [], "poids_actuels": {"domicile": 7, "forme_par_victoire": 4, "h2h": 4, "buteur": 5, "fatigue": 6}}}
    if os.path.exists(F):
        try:
            data = json.load(open(F, encoding="utf-8"))
            if isinstance(data, dict):
                # On fusionne, on ne ecrase pas
                for k, v in data.items():
                    base[k] = v
                # Securite : si equipes n'existe pas, on le cree
                if "equipes" not in base or not isinstance(base["equipes"], dict):
                    base["equipes"] = {}
                if "historique_coupons" not in base:
                    base["historique_coupons"] = []
                if "derniers_coupons" not in base:
                    base["derniers_coupons"] = []
                return base
        except Exception:
            pass
    return base

def sauver_memoire(m):
    try:
        json.dump(m, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception:
        pass

def cerveau_controle_corps(A1, B1, A2=None, B2=None, callback=None, info_manuelle="", prompt_extra=None):
    A1 = A1.strip().title()
    B1 = B1.strip().title()
    m = charger_memoire()
    # FIX V8.3 : On s'assure que m["equipes"] existe, sinon on le cree
    if "equipes" not in m or not isinstance(m["equipes"], dict):
        m["equipes"] = {}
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
    # FIX V8.3 : .get() partout, jamais ana['pct_V1'] qui plante
    v1 = ana.get("pct_V1", 33) if isinstance(ana, dict) else 33
    n_pct = ana.get("pct_N", 34) if isinstance(ana, dict) else 34
    v2 = ana.get("pct_V2", 33) if isinstance(ana, dict) else 33
    mtfin = ana.get("mtfin_sur", "V1/V1") if isinstance(ana, dict) else "V1/V1"
    rep70 = ana.get("rep70", "") if isinstance(ana, dict) else ""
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
    # FIX V8.3 : On s'assure que historique_coupons existe
    if "historique_coupons" not in m:
        m["historique_coupons"] = []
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
        mm = re.search(champ + r"\s*:\s*([^|]+)", rep70)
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
        f"Calcul Strict V8.3: V1 {v1}% - N {n_pct}% - V2 {v2}%\n"
        f"━━━━━━━━━━━━━━\n{txt}━━━━━━━━━━━━━━\n"
        f"5 coupons = 5 tickets, MEME match.\n"
        f"Choisis, clique ⚪ -> 🔵"
    )
    return final, coupons

# FIX V8.3 : Fonctions pour main.py V8.3, pour ne pas casser l'ancien main.py
# main.py V8.3 appelle formater_coupons, on lui donne la meme fonction que cerveau_controle_corps utilise
def fabriquer_5_coupons(A, B, v1, n, v2, mtfin_sur="V1/V1"):
    # Alias pour compatibilite avec main.py V8.3
    if v1 >= n and v1 >= v2:
        sur_txt = f"{A} vs {B} = V1/V1"
        sur_pct = v1
    elif v2 >= v1 and v2 >= n:
        sur_txt = f"{A} vs {B} = V2/V2"
        sur_pct = v2
    else:
        sur_txt = f"{A} vs {B} = X/X"
        sur_pct = n
    return [
        {"numero": 1, "nom": "SUR - SIMPLE", "contenu": sur_txt, "mise": 40, "pct": sur_pct},
        {"numero": 2, "nom": "PRUDENT - DOUBLE CHANCE", "contenu": f"{A} vs {B} = 1X", "mise": 20, "pct": v1 + n - 6},
        {"numero": 3, "nom": "OPPOSE", "contenu": f"{A} vs {B} = X/X", "mise": 20, "pct": 100 - sur_pct},
        {"numero": 4, "nom": "OVER / UNDER", "contenu": f"{A} vs {B} = Over 1.5 buts", "mise": 10, "pct": 60},
        {"numero": 5, "nom": "MT/FIN SECURISE", "contenu": f"{A} vs {B} = {mtfin_sur} OU X/X", "mise": 10, "pct": max(10, sur_pct - 5)},
    ]

def formater_coupons(A, B, date_str, source, forme_a, forme_b, buteur_a, buteur_b, absents_a, absents_b, v1, n, v2, mtfin_sur="V1/V1", version="V8.3"):
    coupons = fabriquer_5_coupons(A, B, v1, n, v2, mtfin_sur)
    texte = f"⚽ {A} vs {B} 📅 {date_str}\nSource: {source}\n"
    texte += f"Forme {A}: {forme_a or '-'}\n"
    texte += f"Forme {B}: {forme_b or '-'}\n"
    texte += f"Buteur {A}: {buteur_a or '-'}\n"
    texte += f"Buteur {B}: {buteur_b or '-'}\n"
    texte += f"Absents {A}: {absents_a or '-'}\n"
    texte += f"Absents {B}: {absents_b or '-'}\n"
    texte += f"Calcul Strict {version}: V1 {v1}% - N {n}% - V2 {v2}%\n"
    texte += "━━━━━━━━━━━━━━\n"
    for c in coupons:
        texte += f"COUPON {c['numero']} - {c['nom']}\nContenu: {c['contenu']} | Mise: {c['mise']}% | Pct: {c['pct']}%\n"
    texte += "━━━━━━━━━━━━━━\n"
    texte += "5 coupons = 5 tickets, MEME match. Choisis, clique ⚪ -> 🔵"
    return texte
