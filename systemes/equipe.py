# systeme/equipe.py - SNG.BET-BOT V6.4 - Base equipes
# Utilise par kittra_cerveau.py, jamais en dur dans le cerveau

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
