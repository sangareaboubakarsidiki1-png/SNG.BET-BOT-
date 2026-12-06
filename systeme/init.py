# systeme/__init__.py - SNG V6.4 - Pour que Python voit le dossier systeme
# Version blindée : si equipe.py plante, le bot démarre quand même

try:
    from .equipe import get_equipe, EQUIPES_BASE
except Exception:
    # Fallback de secours, pour ne jamais bloquer main.py
    EQUIPES_BASE = {}

    def get_equipe(nom: str):
        return {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise"}

__all__ = ["get_equipe", "EQUIPES_BASE"]
