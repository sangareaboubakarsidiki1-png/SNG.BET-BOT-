# securite.py - Ne jamais afficher les cles
import os

def masquer(cle):
    if not cle or len(cle) < 8:
        return "***"
    return cle[:4] + "***" + cle[-3:]

def check_env():
    manquants = []
    # On verifie TOUTES les cles, surtout API_FOOTBALL_KEY
    for k in ["TELEGRAM_TOKEN", "API_FOOTBALL_KEY", "TAVILY_API_KEY", "BRAIN_API_KEY", "OPENROUTER_API_KEY"]:
        if not os.getenv(k):
            manquants.append(k)
    return manquants

def log_cles():
    # Pour voir dans Render sans montrer les cles
    for k in ["TELEGRAM_TOKEN", "API_FOOTBALL_KEY", "TAVILY_API_KEY", "BRAIN_API_KEY"]:
        v = os.getenv(k, "")
        print(f"{k} : {'OK ' + masquer(v) if v else 'MANQUANT ❌'}")
