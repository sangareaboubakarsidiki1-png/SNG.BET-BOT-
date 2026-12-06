# kittra_api.py - SNG V7.5 - 8b + Tavily auto
# CORRIGE V7.5 : Tavily en WEEK + ADVANCED, pour ne plus prendre les vieux joueurs 2022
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

def _tavily_search(query, time_range="week"):
    # V7.5 : time_range = week, pour ne prendre que les infos de cette semaine, pas 2022
    print(f"TAVILY V7.5: recherche auto: {query} | time_range={time_range}", flush=True)
    try:
        r = requests.post("https://api.tavily.com/search", json={
            "api_key": TAVILY_KEY,
            "query": query,
            "max_results": 4,
            "search_depth": "advanced",
            "include_answer": True,
            "time_range": time_range,
        }, timeout=20)
        data = r.json()
        ans = data.get("answer", "")
        results = data.get("results", [])
        texte = ans + " "
        for x in results[:4]:
            texte += x.get("content", "")[:700] + " "
        print(f"TAVILY V7.5: OK {len(texte)} caracteres", flush=True)
        return texte[:4000]
    except Exception as e:
        print(f"TAVILY erreur: {e}", flush=True)
        return ""

def agent_web(A, B):
    eq_a = _cherche_equipe(A)
    eq_b = _cherche_equipe(B)

    if eq_a and eq_b:
        print("API-FOOTBALL: OK, on utilise API", flush=True)
        # V7.5 : On donne au cerveau le vrai nom officiel, pas une phrase vide
        nom_a = eq_a.get("team", {}).get("name", A)
        nom_b = eq_b.get("team", {}).get("name", B)
        infos = f"{A} = {nom_a} donnees API-Football OK. {B} = {nom_b} donnees API-Football OK. Utilise les noms officiels pour la recherche."
        return infos, "API-FOOTBALL", {"forme_a": "Manquant", "forme_b": "Manquant", "buteur_a": "-", "buteur_b": "-"}

    # Si API rate, 8b cherche seul sur internet, en WEEK seulement
    print("API-FOOTBALL: ECHEC, 8b cherche seul via Tavily V7.5", flush=True)
    t1 = _tavily_search(f"{A} forme derniers matchs resultats 2026", "week")
    t2 = _tavily_search(f"{B} forme derniers matchs resultats 2026", "week")
    t3 = _tavily_search(f"{A} meilleur buteur effectif actuel 2026 absents blesses", "week")
    t4 = _tavily_search(f"{B} meilleur buteur effectif actuel 2026 absents blesses", "week")

    infos = f"""INFO INTERNET pour {A}: {t1} {t3}
INFO INTERNET pour {B}: {t2} {t4}
REGLE V7.5 :
- Si tu ne trouves pas un buteur ou un absent dans ce texte, mets "-". N'invente jamais un nom.
- 1 INFO VRAIE VAUT MIEUX QUE 10 FAUSSES. Si tu as 1 info vraie, garde-la. Si tu n'en as aucune, mets "-".
- JOUEUR ACTUEL 2026 SEULEMENT. Si un joueur a quitte le club avant 2026 (ex: Sanchez / Payet ont quitte Marseille, Atal / Moffi ont quitte Nice), tu JETTES, tu mets "-".
"""
    return infos, "TAVILY_AUTO", {"forme_a": "Manquant", "forme_b": "Manquant", "buteur_a": "-", "buteur_b": "-"}
