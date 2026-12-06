# kittra_api.py - SNG V7 - 8b + Tavily auto
import os, requests

API_KEY = os.getenv("API_FOOTBALL_KEY", "").strip()
TAVILY_KEY = os.getenv("TAVILY_API_KEY", "").strip()
BASE = "https://v3.football.api-sports.io"

ALIAS = {
    "psg": "Paris Saint Germain",
    "paris": "Paris Saint Germain",
    "om": "Olympique Marseille",
    "marseille": "Olympique Marseille",
    "real": "Real Madrid",
    "barca": "FC Barcelona",
    "barcelona": "FC Barcelona",
}

def _cherche_equipe(nom):
    n = ALIAS.get(nom.lower().strip(), nom)
    try:
        r = requests.get(f"{BASE}/teams", params={"search": n}, headers={"x-apisports-key": API_KEY}, timeout=15)
        resp = r.json().get("response", [])
        if resp:
            return resp[0]
    except Exception as e:
        print(f"API-FOOTBALL erreur: {e}", flush=True)
    return None

def _tavily_search(query):
    # 8b cherche seul sur internet via Tavily
    print(f"TAVILY: recherche auto: {query}", flush=True)
    try:
        r = requests.post("https://api.tavily.com/search", json={
            "api_key": TAVILY_KEY,
            "query": query,
            "max_results": 3,
            "search_depth": "basic",
            "include_answer": True
        }, timeout=20)
        data = r.json()
        ans = data.get("answer", "")
        results = data.get("results", [])
        texte = ans + " "
        for x in results[:3]:
            texte += x.get("content", "")[:500] + " "
        print(f"TAVILY: OK {len(texte)} caracteres", flush=True)
        return texte[:3000]
    except Exception as e:
        print(f"TAVILY erreur: {e}", flush=True)
        return ""

def agent_web(A, B):
    eq_a = _cherche_equipe(A)
    eq_b = _cherche_equipe(B)

    if eq_a and eq_b:
        print("API-FOOTBALL: OK, on utilise API", flush=True)
        # Ici on garde ta forme simple, pour ne pas casser
        infos = f"{A} vs {B} donnees API-Football."
        return infos, "API-FOOTBALL", {"forme_a": "Manquant", "forme_b": "Manquant", "buteur_a": "-", "buteur_b": "-"}

    # Si API rate, 8b cherche seul sur internet
    print("API-FOOTBALL: ECHEC, 8b cherche seul via Tavily", flush=True)
    t1 = _tavily_search(f"{A} forme derniers matchs resultats 2026")
    t2 = _tavily_search(f"{B} forme derniers matchs resultats 2026")
    t3 = _tavily_search(f"{A} meilleur buteur actuel absents blesses")
    t4 = _tavily_search(f"{B} meilleur buteur actuel absents blesses")

    infos = f"""
    INFO INTERNET pour {A}: {t1} {t3}
    INFO INTERNET pour {B}: {t2} {t4}
    REGLE: Si tu ne trouves pas un buteur ou un absent dans ce texte, mets "-". N'invente jamais un nom.
    """
    return infos, "TAVILY_AUTO", {"forme_a": "Manquant", "forme_b": "Manquant", "buteur_a": "-", "buteur_b": "-"}
