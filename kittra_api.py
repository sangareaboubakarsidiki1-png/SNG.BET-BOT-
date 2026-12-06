# kittra_api.py - SNG V6.4 - API-Football en 1er, sinon Web
import os, requests
from datetime import datetime

ALIAS = {
    "Psg": "Paris Saint Germain", "PSG": "Paris Saint Germain",
    "Paris": "Paris Saint Germain", "Barcelone": "Barcelona",
    "Barca": "Barcelona", "Real": "Real Madrid",
    "Marseille": "Olympique Marseille", "Asec": "ASEC Mimosas",
    "Africa": "Africa Sports", "Man City": "Manchester City",
    "Man United": "Manchester United",
}

def _saison_api():
    # CORRIGE : En Janvier 2027, saison = 2026, pas 2027
    now = datetime.now()
    return now.year - 1 if now.month < 7 else now.year

def _api_football(A, B):
    key = os.getenv("API_FOOTBALL_KEY", "").strip()
    if not key:
        return [], "SANS_API_PAS_DE_KEY", {"buts_A": 0, "buts_B": 0, "nb": 0}
    h = {"x-apisports-key": key}
    saison = _saison_api()
    out, stats = [], {"buts_A": 0, "buts_B": 0, "nb": 0}
    try:
        for eq in [A, B]:
            nom = ALIAS.get(eq, eq)
            r = requests.get("https://v3.football.api-sports.io/teams",
                headers=h, params={"search": nom}, timeout=10)
            d = r.json()
            if not d.get("response") and nom != eq:
                r = requests.get("https://v3.football.api-sports.io/teams",
                    headers=h, params={"search": eq}, timeout=10)
                d = r.json()
            if not d.get("response"):
                continue
            tid = d["response"][0]["team"]["id"]
            r2 = requests.get("https://v3.football.api-sports.io/fixtures",
                headers=h, params={"team": tid, "season": saison, "last": 5}, timeout=10)
            for f in r2.json().get("response", [])[:5]:
                gh, ga = f["goals"]["home"], f["goals"]["away"]
                hh, ha = f["score"]["halftime"]["home"], f["score"]["halftime"]["away"]
                is_home = f["teams"]["home"]["name"].lower() in eq.lower() or eq.lower() in f["teams"]["home"]["name"].lower()
                # Stats buts pour Over/Under
                if eq == A:
                    stats["buts_A"] += (gh if is_home else ga) or 0
                else:
                    stats["buts_B"] += (gh if is_home else ga) or 0
                stats["nb"] += 1
                out.append(f"VRAI {eq}: {f['teams']['home']['name']} {gh}-{ga} {f['teams']['away']['name']} le {f['fixture']['date'][:10]} | MT {hh}-{ha}")
            r3 = requests.get("https://v3.football.api-sports.io/injuries",
                headers=h, params={"team": tid, "season": saison}, timeout=10)
            for inj in r3.json().get("response", [])[:3]:
                out.append(f"BLESSE {eq}: {inj['player']['name']} - {inj['player']['reason']}")
            r4 = requests.get("https://v3.football.api-sports.io/fixtures",
                headers=h, params={"team": tid, "season": saison, "next": 1}, timeout=10)
            if r4.json().get("response"):
                f = r4.json()["response"][0]
                out.append(f"PROCHAIN {eq}: {f['teams']['home']['name']} vs {f['teams']['away']['name']} le {f['fixture']['date'][:10]}")
        return out, "API-FOOTBALL_OK" if out else "API_VIDE", stats
    except Exception as e:
        return [], f"API_HS: {e}", stats

def _tavily(q):
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key:
        return []
    try:
        r = requests.post("https://api.tavily.com/search",
            json={"api_key": key, "query": q, "search_depth": "advanced",
                  "max_results": 4, "include_answer": True, "time_range": "week"}, timeout=15)
        d = r.json(); out = []
        if d.get("answer"):
            out.append("WEB: " + d["answer"][:600])
        for res in d.get("results", [])[:3]:
            out.append("WEB " + res.get("title", "") + ": " + res.get("content", "")[:400])
        return out
    except Exception:
        return []

def _thesportsdb(A, B):
    out = []
    for eq in [A, B]:
        try:
            r = requests.get("https://www.thesportsdb.com/api/v1/json/3/searchteams.php?t=" + requests.utils.quote(eq), timeout=8)
            d = r.json()
            if d.get("teams"):
                t = d["teams"][0]
                out.append(f"DB {eq}: Forme={t.get('strForm')} | Stade={t.get('strStadium')} | Pays={t.get('strCountry')}")
        except Exception:
            pass
    return out

def agent_web(A, B):
    infos, source, stats = _api_football(A, B)
    if infos:
        return infos, "API-FOOTBALL", stats
    infos = []
    infos += _tavily(f"{A} vs {B} forme blesses buteurs date heure")
    infos += _tavily(f"{A} 5 derniers matchs resultats MT Fin")
    infos += _tavily(f"{B} 5 derniers matchs resultats MT Fin")
    infos += _thesportsdb(A, B)
    if not infos:
        infos = ["WEB: pas internet"]
    return infos, "SANS_API_WEB", {"buts_A": 0, "buts_B": 0, "nb": 0}
