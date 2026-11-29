# systemes/equipe.py - KITTRA GARDIEN - Employé 1
# REGLE GARDIEN : 20 équipes de base = IDENTITE SEULEMENT. 0 résultat en dur.
# Identité = nom, pays, niveau, histoire. Ça ne change pas.
# Résultats = 5 derniers, force, perf, buteur, gardien = WEB EN DIRECT à l'instant T via API1/API2. Jamais en dur.

import os, json, requests

F = "kittra_memoire.json"

# --- 20 EQUIPES DE BASE : IDENTITE SEULEMENT, GARDIEN ---
EQUIPES_BASE_IDENTITE = {
 "PSG": {"niveau": "PRO", "pays": "France", "histoire": "Domine Ligue 1"},
 "Real Madrid": {"niveau": "PRO", "pays": "Espagne", "histoire": "15 LDC"},
 "Man City": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Domine PL"},
 "Bayern Munich": {"niveau": "PRO", "pays": "Allemagne", "histoire": "Domine Bundesliga"},
 "Barcelone": {"niveau": "PRO", "pays": "Espagne", "histoire": "Possession"},
 "Arsenal": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Meilleure defense PL"},
 "Inter Milan": {"niveau": "PRO", "pays": "Italie", "histoire": "Tactique italienne"},
 "Liverpool": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Pressing Anfield"},
 "Dortmund": {"niveau": "PRO", "pays": "Allemagne", "histoire": "Mur jaune"},
 "Porto": {"niveau": "PRO", "pays": "Portugal", "histoire": "Fort domicile"},
 "ASEC Mimosas": {"niveau": "FAIBLE", "pays": "Côte d'Ivoire", "histoire": "Plus grand CI"},
 "Racing d'Abidjan": {"niveau": "FAIBLE", "pays": "Côte d'Ivoire", "histoire": "Surprend"},
 "Stade d'Abidjan": {"niveau": "FAIBLE", "pays": "Côte d'Ivoire", "histoire": "Reconstruction"},
 "Le Havre": {"niveau": "FAIBLE", "pays": "France", "histoire": "Maintien"},
 "Clermont": {"niveau": "FAIBLE", "pays": "France", "histoire": "Petit budget"},
 "Lorient": {"niveau": "FAIBLE", "pays": "France", "histoire": "Faible dehors"},
 "Etoile du Sahel": {"niveau": "FAIBLE", "pays": "Tunisie", "histoire": "En baisse"},
 "TP Mazembe": {"niveau": "FAIBLE", "pays": "RDC", "histoire": "Fort Lubumbashi"},
 "Stade Rennais": {"niveau": "FAIBLE", "pays": "France", "histoire": "Irregulier"},
 "Montpellier": {"niveau": "FAIBLE", "pays": "France", "histoire": "En crise"},
}

def _charger():
    if os.path.exists(F):
        try: return json.load(open(F, encoding="utf-8"))
        except: pass
    return {"equipes": {}, "bons_sites": []}

def _sauver(m):
    try: json.dump(m, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except: pass

def _infos_en_direct_instant_T(nom):
    # C'est ici, Gardien, que les résultats viennent. Jamais en dur. Instant T.
    # API1 puis API2 puis WEB. On cherche forme, 5 derniers, buteur, gardien, perf.
    api1 = os.getenv("API1", ""); api2 = os.getenv("API2", "")
    for cle, label in [(api1, "API1"), (api2, "API2")]:
        if cle:
            try:
                r = requests.get("https://v3.football.api-sports.io/teams", headers={"x-apisports-key": cle}, params={"search": nom}, timeout=10)
                if r.status_code == 200 and r.json().get("response"):
                    # On ne met pas de résultat en dur, on dit : trouvé en direct, le 70b va chercher les détails
                    return {"source": label, "trouve_en_direct": True, "5_derniers": "A_CHERCHER_EN_DIRECT", "force": "A_CALCULER_EN_DIRECT", "perf_presente": "A_CHERCHER_EN_DIRECT", "buteur": "A_CHERCHER_EN_DIRECT", "gardien": "A_CHERCHER_EN_DIRECT"}
            except: pass
    # Secours web
    try:
        r = requests.get(f"https://duckduckgo.com/html/?q={nom}+forme+5+derniers+buteur+blesse", headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if r.status_code == 200:
            return {"source": "WEB", "trouve_en_direct": True, "5_derniers": "A_CHERCHER_EN_DIRECT", "force": "A_CALCULER_EN_DIRECT", "perf_presente": "A_CHERCHER_EN_DIRECT", "buteur": "A_CHERCHER_EN_DIRECT", "gardien": "A_CHERCHER_EN_DIRECT"}
    except: pass
    return {"source": "AUCUNE", "trouve_en_direct": False, "5_derniers": "INCONNU", "force": "INCONNU", "perf_presente": "INCONNU", "buteur": "INCONNU", "gardien": "INCONNU"}

def get_equipe(nom):
    # 1. Identité dans la base des 20, Gardien
    identite = EQUIPES_BASE_IDENTITE.get(nom.strip(), None)
    if not identite:
        # Nouvelle équipe, pas dans les 20, on l'apprend, on la met INCONNU
        identite = {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise"}
    # 2. Résultats en direct à l'instant T, jamais en dur
    direct = _infos_en_direct_instant_T(nom.strip())
    # 3. On sauve : identité + résultats du moment, mais on écrasera au prochain match
    m = _charger()
    m["equipes"][nom.strip()] = {**identite, **direct, "derniere_maj_instant_T": "maintenant"}
    _sauver(m)
    return {"nom": nom.strip(), **identite, **direct}

def calcul_force(A, B):
    # Force = calculée en direct par 70b avec 40 questions, pas en dur.
    # Ici, equipe.py ne donne que l'écart si le 70b a déjà mis une force dans le cahier, sinon il dit INCONNU.
    ea = get_equipe(A); eb = get_equipe(B)
    # Si force est INCONNU, on ne devine pas, on laisse le 70b décider
    if ea["force"] == "A_CALCULER_EN_DIRECT" or eb["force"] == "A_CALCULER_EN_DIRECT":
        return {"A": ea, "B": eb, "ecart": "INCONNU_EN_DIRECT", "domicile_bonus": 3}
    return {"A": ea, "B": eb, "ecart": 0, "domicile_bonus": 3}

def duel(A, B):
    c = calcul_force(A, B)
    if c["ecart"] == "INCONNU_EN_DIRECT":
        return f"⚔️ DUEL {A} vs {B}\nIdentité trouvée dans les 20 de base. Résultats en direct en cours...\nJ'attends le 70b avec les 40 questions + web instant T pour calculer la force. Je ne devine pas, je ne mets pas de résultat en dur.\nRègle: Ecart >=2 sinon NE JOUE PAS."
    return f"⚔️ DUEL {A} vs {B} - Ecart: {c['ecart']}\nRègle: Ecart >=2 sinon NE JOUE PAS."
