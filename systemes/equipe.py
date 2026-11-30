# systeme/equipe.py
EQUIPES_BASE = {
    "Arsenal": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Meilleure defense PL"},
    "Man City": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Domine PL"},
    "PSG": {"niveau": "PRO", "pays": "France", "histoire": "Domine Ligue 1"},
    "Real Madrid": {"niveau": "PRO", "pays": "Espagne", "histoire": "15 LDC"},
    "Barcelone": {"niveau": "PRO", "pays": "Espagne", "histoire": "Possession"},
    "Liverpool": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Pressing Anfield"},
    "Bayern Munich": {"niveau": "PRO", "pays": "Allemagne", "histoire": "Domine Bundesliga"},
    "Inter Milan": {"niveau": "PRO", "pays": "Italie", "histoire": "Tactique italienne"},
    "ASEC Mimosas": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Plus grand CI"},
    "Racing d Abidjan": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Surprend"},
}
def get_equipe(nom):
    for k, v in EQUIPES_BASE.items():
        if k.lower() in nom.lower() or nom.lower() in k.lower():
            return v
    return {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise"}
