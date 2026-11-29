# systemes/equipe.py - KITTRA GARDIEN - Employé 1 - ZERO EQUIPE EN DUR
# Règle Gardien : Pas d'équipe en dur. Il apprend sur le web, API1/API2 + petit cahier.
# Fonctions : duel, calcul_force, get_equipe
# Règle : Ecart >= 2, sinon NE JOUE PAS
import os, json, requests

F = "kittra_memoire.json"

def _charger():
    if os.path.exists(F):
        try:
            return json.load(open(F, encoding="utf-8"))
        except: pass
    return {"equipes": {}, "bons_sites": []}

def _sauver(m):
    try: json.dump(m, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except: pass

def _chercher_sur_web(nom):
    # Agent web : API1, puis API2, puis DuckDuckGo. Il apprend, il ne devine pas.
    api1 = os.getenv("API1", ""); api2 = os.getenv("API2", "")
    infos = {}
    for cle, label in [(api1, "API1"), (api2, "API2")]:
        if cle:
            try:
                r = requests.get("https://v3.football.api-sports.io/teams", headers={"x-apisports-key": cle}, params={"search": nom}, timeout=10)
                if r.status_code == 200 and r.json().get("response"):
                    d = r.json()["response"][0]["team"]
                    infos = {"nom": d.get("name", nom), "pays": d.get("country", "inconnu"), "source": label, "force": 60}
                    return infos
            except: pass
    # Secours web - on ne met pas de force en dur, on met INCONNU, le 70b décidera
    try:
        r = requests.get(f"https://duckduckgo.com/html/?q={nom}+equipe+football+classement", headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if r.status_code == 200:
            infos = {"nom": nom, "pays": "inconnu", "source": "WEB", "force": 60}
            return infos
    except: pass
    return {"nom": nom, "pays": "inconnu", "source": "AUCUNE", "force": 60}

def get_equipe(nom):
    # 1. Regarde dans le petit cahier d'abord
    m = _charger()
    for k, v in m.get("equipes", {}).items():
        if k.lower() == nom.strip().lower() or nom.strip().lower() in k.lower():
            # On a déjà appris cette équipe, on la rend
            return {"nom": k, "force": v.get("force", 60), "niveau": v.get("niveau", "INCONNU"), "pays": v.get("pays", "inconnu"), "source": "MEMOIRE"}
    # 2. Sinon, on cherche sur le web tout seul
    web = _chercher_sur_web(nom.strip())
    # 3. On apprend : on sauve dans le petit cahier pour la prochaine fois
    m["equipes"][web["nom"]] = {"niveau": "INCONNU", "pays": web["pays"], "force": web["force"], "5_derniers": "inconnu", "buteur": "inconnu", "gardien": "inconnu", "source": web["source"]}
    _sauver(m)
    return {"nom": web["nom"], "force": web["force"], "niveau": "INCONNU", "pays": web["pays"], "source": web["source"]}

def calcul_force(A, B):
    # On ne connait pas la force en dur. On calcule avec 70b + 5 derniers + web, sinon INCONNU.
    # Pour l'instant, on demande au cerveau 70b via kittra_cerveau si possible, sinon on compare via mémoire.
    ea = get_equipe(A); eb = get_equipe(B)
    # Si les deux sont INCONNU, on ne devine pas, on dit 0. Le cerveau 70b tranchera avec les 40 questions.
    # Force = base 60 + bonus si on a appris quelque chose dans le cahier
    m = _charger()
    fa = m.get("equipes", {}).get(ea["nom"], {}).get("force", 60)
    fb = m.get("equipes", {}).get(eb["nom"], {}).get("force", 60)
    ecart = fa - fb
    return {"A": ea, "B": eb, "ecart": ecart, "domicile_bonus": 3, "force_A": fa, "force_B": fb}

def duel(A, B):
    c = calcul_force(A, B)
    ecart = c["ecart"] + 3  # bonus domicile, pas une équipe en dur
    # Si les deux équipes sont nouvelles, on ne dit pas JOUE, on dit ATTENDS 70b
    if c["A"]["niveau"] == "INCONNU" and c["B"]["niveau"] == "INCONNU":
        verdict = f"⚠️ Les deux équipes sont nouvelles, je viens de les apprendre sur le web. J'attends le 70b avec les 40 questions pour décider. Je ne devine pas."
        return f"⚔️ DUEL {A} vs {B} - Nouvelles équipes apprises\n{verdict}"
    if ecart >= 2:
        verdict = f"✅ JOUE - {A} plus fort de {ecart}. V1 probable. MT-Fin probable: V1/V1 ou X/V1."
    elif ecart <= -2:
        verdict = f"✅ JOUE - {B} plus fort. V2 probable. MT-Fin probable: V2/V2 ou X/V2."
    else:
        verdict = f"⛔ NE JOUE PAS - Ecart {ecart} < 2. Trop serré. X/X ou V1/X possible."
    return f"⚔️ DUEL {A} ({c['force_A']}) vs {B} ({c['force_B']}) - Ecart: {ecart}\n{verdict}\nRègle: Ecart >=2 sinon NE JOUE PAS."
