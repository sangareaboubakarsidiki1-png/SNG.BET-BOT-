# securite.py - Ne jamais afficher les cles
import os
def masquer(cle):
    if not cle or len(cle) < 8:
        return "***"
    return cle[:4] + "***" + cle[-3:]
def check_env():
    manquants = []
    for k in ["TELEGRAM_TOKEN", "TAVILY_API_KEY", "BRAIN_API_KEY"]:
        if not os.getenv(k):
            manquants.append(k)
    return manquants
