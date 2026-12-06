# systemes/equipe.py - SNG BET-BOT V8.3 - Base equipes
# Utilise par kittra_cerveau.py, jamais en dur dans le cerveau
# FIX V8.3 : Rajout alias equipes = EQUIPES_BASE pour corriger Erreur: 'equipes'
# Le bot cherchait equipes en minuscule, mais le fichier avait EQUIPES_BASE en majuscule

EQUIPES_BASE = {
    # PRO - Europe
    "Arsenal": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Meilleure defense PL"},
    "Man City": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Domine PL"},
    "Manchester City": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Domine PL"},
    "Manchester United": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Pressing"},
    "Liverpool": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Pressing Anfield"},
    "Chelsea": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Jeune effectif"},
    "PSG": {"niveau": "PRO", "pays": "France", "histoire": "Domine Ligue 1"},
    "Paris Saint Germain": {"niveau": "PRO", "pays": "France", "histoire": "Domine Ligue 1"},
    "Real Madrid": {"niveau": "PRO", "pays": "Espagne", "histoire": "15 LDC"},
    "Barcelona": {"niveau": "PRO", "pays": "Espagne", "histoire": "Possession"},
    "Barcelone": {"niveau": "PRO", "pays": "Espagne", "histoire": "Possession"},
    "Villarreal": {"niveau": "PRO", "pays": "Espagne", "histoire": "Sous-marin jaune, marque beaucoup"},
    "Bayern Munich": {"niveau": "PRO", "pays": "Allemagne", "histoire": "Domine Bundesliga"},
    "Leverkusen": {"niveau": "PRO", "pays": "Allemagne", "histoire": "Champion Bundesliga, banc fort"},
    "Bayer Leverkusen": {"niveau": "PRO", "pays": "Allemagne", "histoire": "Champion Bundesliga, banc fort"},
    "Borussia Dortmund": {"niveau": "PRO", "pays": "Allemagne", "histoire": "Mur jaune, craque fin de match"},
    "Dortmund": {"niveau": "PRO", "pays": "Allemagne", "histoire": "Mur jaune, craque fin de match"},
    "Inter Milan": {"niveau": "PRO", "pays": "Italie", "histoire": "Tactique italienne"},
    "Napoli": {"niveau": "PRO", "pays": "Italie", "histoire": "Attaque rapide"},
    # V7.5 - LIGUE 1 FRANCE - C'etait le trou, Marseille et Nice manquaient
    "Marseille": {"niveau": "PRO", "pays": "France", "histoire": "Velodrome chaud, attaque forte a domicile, craque en defense"},
    "Olympique Marseille": {"niveau": "PRO", "pays": "France", "histoire": "Velodrome chaud, attaque forte a domicile, craque en defense"},
    "OM": {"niveau": "PRO", "pays": "France", "histoire": "Velodrome chaud, attaque forte a domicile"},
    "Nice": {"niveau": "PRO", "pays": "France", "histoire": "Solide defense, joue en contre, fort a l'exterieur"},
    "OGC Nice": {"niveau": "PRO", "pays": "France", "histoire": "Solide defense, joue en contre"},
    "Monaco": {"niveau": "PRO", "pays": "France", "histoire": "Attaque rapide, jeune effectif"},
    "AS Monaco": {"niveau": "PRO", "pays": "France", "histoire": "Attaque rapide, jeune effectif"},
    "Lille": {"niveau": "PRO", "pays": "France", "histoire": "Solide, tactique"},
    "LOSC Lille": {"niveau": "PRO", "pays": "France", "histoire": "Solide, tactique"},
    "Lyon": {"niveau": "PRO", "pays": "France", "histoire": "Possession, irregulier"},
    "Olympique Lyonnais": {"niveau": "PRO", "pays": "France", "histoire": "Possession, irregulier"},
    "Rennes": {"niveau": "PRO", "pays": "France", "histoire": "Attaque, irregulier"},
    "Stade Rennais": {"niveau": "PRO", "pays": "France", "histoire": "Attaque, irregulier"},
    "Lens": {"niveau": "PRO", "pays": "France", "histoire": "Pressing, fort a domicile"},
    "RC Lens": {"niveau": "PRO", "pays": "France", "histoire": "Pressing, fort a domicile"},
    "Toulouse": {"niveau": "MOYEN", "pays": "France", "histoire": "Milieu de tableau"},
    "Montpellier": {"niveau": "MOYEN", "pays": "France", "histoire": "Milieu de tableau"},
    "Nantes": {"niveau": "MOYEN", "pays": "France", "histoire": "Defensif, joue le maintien"},
    "Strasbourg": {"niveau": "MOYEN", "pays": "France", "histoire": "Jeune, attaque"},
    "Brest": {"niveau": "MOYEN", "pays": "France", "histoire": "Surprend a domicile"},
    "Le Havre": {"niveau": "MOYEN", "pays": "France", "histoire": "Defensif"},
    "Auxerre": {"niveau": "MOYEN", "pays": "France", "histoire": "Promu, combat"},
    "Angers": {"niveau": "MOYEN", "pays": "France", "histoire": "Promu, combat"},
    "Saint-Etienne": {"niveau": "MOYEN", "pays": "France", "histoire": "Historique, chaudron"},
    "Paris FC": {"niveau": "MOYEN", "pays": "France", "histoire": "Promu, Sinayoko buteur"},
    # MOYEN
    "Werder Bremen": {"niveau": "MOYEN", "pays": "Allemagne", "histoire": "Marque tot a domicile, craque apres 70e"},
    "Werder": {"niveau": "MOYEN", "pays": "Allemagne", "histoire": "Marque tot a domicile"},
    "Gladbach": {"niveau": "MOYEN", "pays": "Allemagne", "histoire": "Irregulier"},
    "Celta": {"niveau": "MOYEN", "pays": "Espagne", "histoire": "Milieu de tableau"},
    "Getafe": {"niveau": "MOYEN", "pays": "Espagne", "histoire": "Defensif"},
    "Slavia Prague": {"niveau": "MOYEN", "pays": "Tchequie", "histoire": "Solide a domicile"},
    # FAIBLE - UCL / CI
    "Sabah": {"niveau": "FAIBLE", "pays": "Azerbaidjan", "histoire": "Fort en championnat, faible en UCL"},
    "Sabah FK": {"niveau": "FAIBLE", "pays": "Azerbaidjan", "histoire": "Fort en championnat, faible en UCL"},
    "Viking": {"niveau": "FAIBLE", "pays": "Norvege", "histoire": "Joue en contre"},
    "ASEC Mimosas": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Plus grand CI"},
    "Racing d Abidjan": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Surprend"},
    "Africa Sports": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Historique CI"},
    "Stade Abidjan": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Jeune"},
}

# FIX V8.3 - ALIAS : C'est ca qui corrige Erreur: 'equipes'
# main.py et kittra_cerveau.py cherchent equipes en minuscule
# On leur donne le meme dictionnaire, en minuscule et en majuscule, pour ne plus planter
equipes = EQUIPES_BASE
EQUIPES = EQUIPES_BASE

def _nettoyer(nom: str) -> str:
    return (nom or "").strip().lower()

def get_equipe(nom: str):
    n = _nettoyer(nom)
    if not n:
        return {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise"}
    # 1. Exact
    for k, v in EQUIPES_BASE.items():
        if _nettoyer(k) == n:
            return v
    # 2. Contient
    for k, v in EQUIPES_BASE.items():
        kl = _nettoyer(k)
        if kl in n or n in kl:
            return v
    return {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise"}

# Alias pour que tous les imports marchent, quel que soit le nom utilise dans main.py
get_equipe_base = get_equipe
get_equipes = get_equipe
