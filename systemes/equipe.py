# systeme/equipe.py - KITTRA GARDIEN - Petit cahier des equipes
# Role: 1 seule source pour les equipes. cerveau.py lit ici, Gardien.
# Si tu veux ajouter une equipe, Gardien, tu ajoutes ici, Gardien, pas ailleurs, Gardien.

EQUIPES_BASE = {
    "PSG": {"niveau": "PRO", "pays": "France", "histoire": "Domine Ligue 1", "force_dom": 90, "force_ext": 80},
    "Real Madrid": {"niveau": "PRO", "pays": "Espagne", "histoire": "15 LDC", "force_dom": 92, "force_ext": 88},
    "Man City": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Domine PL", "force_dom": 92, "force_ext": 85},
    "Bayern Munich": {"niveau": "PRO", "pays": "Allemagne", "histoire": "Domine Bundesliga", "force_dom": 90, "force_ext": 82},
    "Barcelone": {"niveau": "PRO", "pays": "Espagne", "histoire": "Possession", "force_dom": 88, "force_ext": 80},
    "Arsenal": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Meilleure defense PL", "force_dom": 88, "force_ext": 82},
    "Inter Milan": {"niveau": "PRO", "pays": "Italie", "histoire": "Tactique italienne", "force_dom": 86, "force_ext": 78},
    "Liverpool": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Pressing Anfield", "force_dom": 90, "force_ext": 82},
    "Dortmund": {"niveau": "PRO", "pays": "Allemagne", "histoire": "Mur jaune", "force_dom": 86, "force_ext": 75},
    "Porto": {"niveau": "PRO", "pays": "Portugal", "histoire": "Fort domicile", "force_dom": 84, "force_ext": 72},
    "ASEC Mimosas": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Plus grand CI", "force_dom": 70, "force_ext": 55},
    "Racing d Abidjan": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Surprend", "force_dom": 62, "force_ext": 50},
    "Stade d Abidjan": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Reconstruction", "force_dom": 60, "force_ext": 48},
    "Le Havre": {"niveau": "FAIBLE", "pays": "France", "histoire": "Maintien", "force_dom": 58, "force_ext": 42},
    "Clermont": {"niveau": "FAIBLE", "pays": "France", "histoire": "Petit budget", "force_dom": 55, "force_ext": 40},
    "Lorient": {"niveau": "FAIBLE", "pays": "France", "histoire": "Faible dehors", "force_dom": 58, "force_ext": 38},
    "Etoile du Sahel": {"niveau": "FAIBLE", "pays": "Tunisie", "histoire": "En baisse", "force_dom": 62, "force_ext": 48},
    "TP Mazembe": {"niveau": "FAIBLE", "pays": "RDC", "histoire": "Fort Lubumbashi", "force_dom": 72, "force_ext": 50},
    "Stade Rennais": {"niveau": "FAIBLE", "pays": "France", "histoire": "Irregulier", "force_dom": 65, "force_ext": 52},
    "Montpellier": {"niveau": "FAIBLE", "pays": "France", "histoire": "En crise", "force_dom": 55, "force_ext": 40},
}

def get_equipe(nom):
    if not nom:
        return {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise", "force_dom": 50, "force_ext": 50}
    nom = nom.strip()
    if nom in EQUIPES_BASE:
        return EQUIPES_BASE[nom]
    for cle in EQUIPES_BASE:
        if cle.lower() == nom.lower():
            return EQUIPES_BASE[cle]
    return {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise", "force_dom": 50, "force_ext": 50}

def ajouter_equipe(nom, niveau, pays, histoire, force_dom=50, force_ext=50):
    EQUIPES_BASE[nom] = {"niveau": niveau, "pays": pays, "histoire": histoire, "force_dom": force_dom, "force_ext": force_ext}
    return True

def liste_equipes():
    return list(EQUIPES_BASE.keys())

def liste_par_niveau(niveau):
    out = []
    for nom, info in EQUIPES_BASE.items():
        if info.get("niveau") == niveau:
            out.append(nom)
    return out

def comparer_forces(A, B):
    ea = get_equipe(A)
    eb = get_equipe(B)
    score_a = ea.get("force_dom", 50) - eb.get("force_ext", 50)
    score_b = eb.get("force_dom", 50) - ea.get("force_ext", 50)
    return {"avantage_dom_A": score_a, "avantage_dom_B": score_b, "A": ea, "B": eb}

def est_pro(nom):
    return get_equipe(nom).get("niveau") == "PRO"

def est_faible(nom):
    return get_equipe(nom).get("niveau") == "FAIBLE"
