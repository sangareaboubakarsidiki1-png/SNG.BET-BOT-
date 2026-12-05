# ---------- COUCHE 1 : API-FOOTBALL - CORRIGEE ----------
ALIAS = {
    "Psg": "Paris Saint Germain",
    "PSG": "Paris Saint Germain",
    "Paris": "Paris Saint Germain",
    "Barcelone": "Barcelona",
    "Barca": "Barcelona",
    "Real": "Real Madrid",
    "Marseille": "Olympique Marseille",
    "Asec": "ASEC Mimosas",
    "Africa": "Africa Sports",
}

def _api_football(A, B):
    key = os.getenv("API_FOOTBALL_KEY", "").strip()
    if not key:
        print("API-FOOTBALL: PAS DE KEY")
        return [], "SANS_API_PAS_DE_KEY"
    h = {"x-apisports-key": key}
    out = []
    try:
        saison = datetime.now().year
        # Si on est en aout-dec, saison = annee en cours, sinon annee-1
        # Pour 2026-27, saison = 2026, c'est bon
        for eq in [A, B]:
            nom_recherche = ALIAS.get(eq, eq)
            print(f"API-FOOTBALL: recherche equipe {eq} -> {nom_recherche}")
            r = requests.get("https://v3.football.api-sports.io/teams", headers=h, params={"search": nom_recherche}, timeout=10)
            d = r.json()
            print(f"API-FOOTBALL: teams {eq} status={r.status_code} nb={len(d.get('response', []))}")
            if not d.get("response"):
                continue
            tid = d["response"][0]["team"]["id"]
            # ICI LE FIX : on ajoute season
            r2 = requests.get("https://v3.football.api-sports.io/fixtures", headers=h, params={"team": tid, "season": saison, "last": 5}, timeout=10)
            print(f"API-FOOTBALL: fixtures {eq} status={r2.status_code} nb={len(r2.json().get('response', []))}")
            for f in r2.json().get("response", [])[:5]:
                out.append(f"VRAI {eq}: {f['teams']['home']['name']} {f['goals']['home']}-{f['goals']['away']} {f['teams']['away']['name']} le {f['fixture']['date'][:10]} | MT {f['score']['halftime']['home']}-{f['score']['halftime']['away']}")
            r3 = requests.get("https://v3.football.api-sports.io/injuries", headers=h, params={"team": tid, "season": saison}, timeout=10)
            for inj in r3.json().get("response", [])[:3]:
                out.append(f"BLESSE {eq}: {inj['player']['name']} - {inj['player']['reason']}")
            r4 = requests.get("https://v3.football.api-sports.io/fixtures", headers=h, params={"team": tid, "season": saison, "next": 1}, timeout=10)
            if r4.json().get("response"):
                f = r4.json()["response"][0]
                out.append(f"PROCHAIN {eq}: {f['teams']['home']['name']} vs {f['teams']['away']['name']} le {f['fixture']['date'][:10]}")
        print(f"API-FOOTBALL: total infos={len(out)}")
        return out, "API-FOOTBALL_OK" if out else "API_VIDE"
    except Exception as e:
        print(f"API-FOOTBALL: ERREUR {e}")
        return [], f"API_HS: {e}"
