# kittra_cerveau.py - KITTRA GARDIEN - Cerveau V3 - 230 lignes
# REGLE: 0 resultat en dur. Tavily + API-Football + TheSportsDB. 70b decide. 8b verifie.
import os, json, requests, re
from datetime import datetime

F = "kittra_memoire.json"
PETIT = "meta-llama/llama-3.1-8b-instruct"
GROS = "meta-llama/llama-3.3-70b-instruct"

def get_config():
    key = (os.getenv("BRAIN_API_KEY", "") or os.getenv("OPENROUTER_API_KEY", "")).strip()
    url = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions").strip()
    return key, url

def appeler_llama(prompt, model):
    key, url = get_config()
    if not key:
        return "Pas de cle cerveau"
    try:
        r = requests.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
            "HTTP-Referer": "https://sngbetbot.onrender.com", "X-Title": "KITTRA GARDIEN"},
            json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}, timeout=60)
        d = r.json()
        if "choices" in d:
            return d["choices"][0]["message"]["content"]
        return f"Erreur IA: {str(d)[:200]}"
    except Exception as e:
        return f"Erreur IA: {e}"

EQUIPES_BASE = {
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

def charger_memoire():
    if os.path.exists(F):
        try:
            d = json.load(open(F, encoding="utf-8"))
            for k, v in EQUIPES_BASE.items():
                if k not in d.get("equipes", {}):
                    d["equipes"][k] = v
            return d
        except:
            pass
    return {"equipes": EQUIPES_BASE, "matchs_analyses": {}, "historique_coupons": [],
            "boutons": {}, "derniers_coupons": [], "bons_sites": [], "essais": {}}

def sauver_memoire(m):
    try:
        json.dump(m, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception as e:
        print(e)

# --- WEB AGENT V3: Tavily + API-Football + TheSportsDB. 0 HTML, 0 Bing ---
def _tavily(q):
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key:
        return []
    try:
        r = requests.post("https://api.tavily.com/search",
            json={"api_key": key, "query": q, "search_depth": "advanced", "max_results": 5,
                  "include_answer": True, "time_range": "week"}, timeout=15)
        d = r.json()
        out = []
        if d.get("answer"):
            out.append(f"TAV