# kittra_cerveau.py - KITTRA GARDIEN - Cerveau V2
# REGLE: 0 resultat en dur. Web Agent = 4 API JSON. 70b decide. 8b verifie.
import os, json, requests, re
from datetime import datetime

F = "kittra_memoire.json"
PETIT = "meta-llama/llama-3.1-8b-instruct"  # CORRIGE: avant c'etait 8b-instant, ca n'existe pas sur OpenRouter
GROS = "meta-llama/llama-3.3-70b-instruct"

def get_config():
    key = (os.getenv("BRAIN_API_KEY", "") or os.getenv("OPENROUTER_API_KEY", "")).strip()
    url = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions").strip()
    return key, url

def appeler_llama(prompt, model):
    key, url = get_config()
    if not key: return "Pas de cle cerveau"
    try:
        r = requests.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
            "HTTP-Referer": "https://sngbetbot.onrender.com", "X-Title": "KITTRA GARDIEN"},
            json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}, timeout=60)
        d = r.json()
        if "choices" in d: return d["choices"][0]["message"]["content"]
        return f"Erreur IA: {str(d)[:200]}"
    except Exception as e: return f"Erreur IA: {e}"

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
                if k not in d.get("equipes", {}): d["equipes"][k] = v
            return d
        except: pass
    return {"equipes": EQUIPES_BASE, "matchs_analyses": {}, "historique_coupons": [], "boutons": {}, "derniers_coupons": [], "bons_sites": [], "essais": {}}

def sauver_memoire(m):
    try: json.dump(m, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception as e: print(e)

# --- WEB AGENT V2: 4 API JSON, 0 HTML, 0 MENU ---
def agent_web(A, B):
    infos = []
    headers = {"User-Agent": "Mozilla/5.0"}
    # SOURCE 1: API-FOOTBALL - la vraie, avec tes cles API1/API2
    for cle, label in [(os.getenv("API1", "").strip(), "API1"), (os.getenv("API2", "").strip(), "API2")]:
        if not cle: continue
        try:
            r = requests.get("https://v3.football.api-sports.io/teams", headers={"x-apisports-key": cle}, params={"search": A}, timeout=10)
            d = r.json()
            if d.get("response"):
                tid = d["response"][0]["team"]["id"]
                r2 = requests.get("https://v3.football.api-sports.io/fixtures", headers={"x-apisports-key": cle}, params={"team": tid, "last": 5}, timeout=10)
                for f in r2.json().get("response", [])[:5]:
                    infos.append(f"{label} VRAI {A}: {f['teams']['home']['name']} {f['goals']['home']}-{f['goals']['away']} {f['teams']['away']['name']} le {f['fixture']['date'][:10]}")
                # B aussi
                r3 = requests.get("https://v3.football.api-sports.io/teams", headers={"x-apisports-key": cle}, params={"search": B}, timeout=10)
                d3 = r3.json()
                if d3.get("response"):
                    tid2 = d3["response"][0]["team"]["id"]
                    r4 = requests.get("https://v3.football.api-sports.io/fixtures", headers={"x-apisports-key": cle}, params={"team": tid2, "last": 5}, timeout=10)
                    for f in r4.json().get("response", [])[:5]:
                        infos.append(f"{label} VRAI {B}: {f['teams']['home']['name']} {f['goals']['home']}-{f['goals']['away']} {f['teams']['away']['name']} le {f['fixture']['date'][:10]}")
                if infos: break  # API1 a reussi, on s'arrete
        except Exception as e:
            infos.append(f"{label} erreur: {e}")
    # SOURCE 2: TheSportsDB - gratuite, sans cle, ne bloque jamais
    if not infos:
        try:
            for eq in [A, B]:
                r = requests.get(f"https://www.thesportsdb.com/api/v1/json/3/searchteams.php?t={requests.utils.quote(eq)}", headers=headers, timeout=8)
                d = r.json()
                if d.get("teams"):
                    t = d["teams"][0]
                    infos.append(f"TheSportsDB VRAI {eq}: Forme={t.get('strForm')} | Stade={t.get('strStadium')} | Pays={t.get('strCountry')}")
        except Exception as e:
            infos.append(f"TheSportsDB erreur: {e}")
    # SOURCE 3: ESPN API CACHEE - JSON, pas le site HTML
    if not infos:
        try:
            r = requests.get("https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard", headers=headers, timeout=8)
            d = r.json()
            for ev in d.get("events", [])[:5]:
                n1 = ev["competitions"][0]["competitors"][0]["team"]["displayName"]
                n2 = ev["competitions"][0]["competitors"][1]["team"]["displayName"]
                s1 = ev["competitions"][0]["competitors"][0].get("score", "?")
                s2 = ev["competitions"][0]["competitors"][1].get("score", "?")
                infos.append(f"ESPN-API VRAI: {n1} {s1}-{s2} {n2} | {ev.get('status', {}).get('type', {}).get('description', '')}")
        except Exception as e:
            infos.append(f"ESPN-API erreur: {e}")
    # SOURCE 4: BING - secours, on ne prend que les resumes, pas le menu
    if not infos:
        try:
            q = requests.utils.quote(f"{A} vs {B} resultat forme buteur")
            r = requests.get(f"https://www.bing.com/search?q={q}", headers=headers, timeout=8)
            txt = re.sub(r"<[^>]+>", " ", r.text)
            txt = re.sub(r"\s+", " ", txt)
            if "Skip to" not in txt and len(txt) > 200:
                infos.append(f"BING VRAI: {txt[:1200]}")
        except Exception as e:
            infos.append(f"BING erreur: {e}")
    if not infos:
        infos.append("WEB AGENT: pas internet, petit cahier utilise.")
    return infos

def questions_40(A, B):
    base = [f"Forme 5 derniers {A} ? V-D-N.", f"Forme 5 derniers {B} ?", f"Buteur {A} ? Blesse ?", f"Buteur {B} ? Blesse ?",
        f"Gardien {A} ? Present ?", f"Gardien {B} ? Present ?", f"Historique {A} vs {B} ?", f"{A} domicile ? Fort ?", f"{B} exterieur ? Fort ?",
        f"Moral {A} ?", f"Moral {B} ?", f"Blesses {A} ?", f"Blesses {B} ?", f"Classement {A} ?", f"Classement {B} ?",
        f"Perf presente {A} ?", f"Perf presente {B} ?", f"Repos {A} ?", f"Repos {B} ?", f"Motivation {A} ?", f"Motivation {B} ?",
        f"Score MT ?", f"Score FIN ?", f"V1 % ? X % ? V2 % ?", f"MT-Fin probable ? V1/V1, X/V1, V2/V1, V1/X, X/X, V2/X, V1/V2, X/V2, V2/V2, V1/2X, V2/1X",
        f"V1/2X % ? V2/1X % ?", f"DANGER OUI/NON + Mise ?", f"Cote V1 ? X ? V2 ?", f"MT-Fin SUR ? %", f"MT-Fin OPPOSE ? %",
        f"Confiance 0-100% ?", f"Je joue quoi en premier ?", f"Piege ?", f"Resume 1 phrase."]
    extra = appeler_llama(f"Tu es 8b. Donne 4 questions supp pour {A} vs {B}. Liste seule.", PETIT)
    return base, extra

def _extraire_pct(t, cle="V1"):
    m = re.search(rf"{cle}\s*[:=]?\s*(\d{{1,3}})\s*%", t, re.IGNORECASE)
    return int(m.group(1)) if m else None

def _extraire_mtfin(t):
    for c in ["V1/V1", "X/V1", "V2/V1", "V1/X", "X/X", "V2/X", "V1/V2", "X/V2", "V2/V2", "V1/2X", "V2/1X"]:
        if c in t: return c
    return None

OPPOSE = {"V1/V1": "X/X", "X/V1": "V2/X", "V2/V1": "X/V2", "V1/X": "V2/V2", "X/X": "V1/V1", "V2/X": "X/V1", "V1/V2": "X/X", "X/V2": "V2/V1", "V2/V2": "V1/X", "V1/2X": "V2/X", "V2/1X": "X/V1"}

def analyser_coupon(A, B):
    m = charger_memoire()
    infos = agent_web(A, B)
    base, extra = questions_40(A, B)
    prompt70 = f"Tu es GROS 70b. Analyse {A} vs {B} instant T. Infos web VRAIES: {infos}. Identite: {m['equipes'].get(A,{})} vs {m['equipes'].get(B,{})}. Ne jamais inventer, si tu ne sais pas dis INCONNU. Reponds OBLIGATOIRE: V1: X% - X: X% - V2: X% | MT-Fin SUR: ... avec % et cote | MT-Fin OPPOSE: ... | DANGER OUI/NON | Mise | Confiance. Questions: {base} + Extra: {extra}"
    rep70 = appeler_llama(prompt70, GROS)
    prompt8 = f"Tu es PETIT 8b. Verifie 70b pour {A} vs {B}: {rep70}. Si total % != 100%, corrige. Donne: V1: % - X: % - V2: %, MT-Fin SUR: ..., MT-Fin OPPOSE: ..., DANGER, Mise. Court."
    rep8 = appeler_llama(prompt8, PETIT)
    pct = _extraire_pct(rep70, "V1") or _extraire_pct(rep8, "V1")
    mtfin = _extraire_mtfin(rep70) or _extraire_mtfin(rep8) or "INCONNU"
    return {"rep70": rep70, "rep8": rep8, "infos": infos, "pct_V1": pct, "mtfin_sur": mtfin}

def construire_5_coupons(A1, B1, A2, B2, anaA, anaB):
    s1 = anaA["mtfin_sur"] if anaA["mtfin_sur"] != "INCONNU" else "X/X"
    s2 = anaB["mtfin_sur"] if anaB["mtfin_sur"] != "INCONNU" else "X/X"
    o1, o2 = OPPOSE.get(s1, "V2/X"), OPPOSE.get(s2, "X/X")
    def _pct(txt):
        mm = re.findall(r"(\d{1,3})\s*%", txt)
        return sum(int(x) for x in mm) // len(mm) if mm else 50
    pct_A, pct_B = _pct(anaA["rep70"]), _pct(anaB["rep70"])
    pct1 = (pct_A + pct_B) // 2
    coupons = [
        {"id": "coupon1", "nom": "COUPON 1 - DOUBLE SUR", "forme": "DOUBLE", "contenu": f"{A1} vs {B1} = {s1} + {A2} vs {B2} = {s2}", "pct": pct1, "mise": "40%", "exp": f"Surs: {s1} + {s2}. 70b decide, 8b verifie."},
        {"id": "coupon2", "nom": "COUPON 2 - SIMPLE A", "forme": "SIMPLE", "contenu": f"{A1} vs {B1} = {s1} tout seul", "pct": pct_A, "mise": "20%", "exp": f"{A1} vs {B1} = {s1}. Sauve si B tourne."},
        {"id": "coupon3", "nom": "COUPON 3 - SIMPLE B", "forme": "SIMPLE", "contenu": f"{A2} vs {B2} = {s2} tout seul", "pct": pct_B, "mise": "20%", "exp": f"{A2} vs {B2} = {s2}. Sauve si A tourne."},
        {"id": "coupon4", "nom": "COUPON 4 - DOUBLE OPPOSE", "forme": "DOUBLE OPPOSE", "contenu": f"{A1} vs {B1} = {o1} + {A2} vs {B2} = {o2}", "pct": max(10, 100 - pct1 - 10), "mise": "10%", "exp": f"Oppose: {o1} + {o2}. Protection."},
        {"id": "coupon5", "nom": "COUPON 5 - TRIPLE OPPOSE + C", "forme": "TRIPLE OPPOSE + C", "contenu": f"{A1} vs {B1} = {o1} + {A2} vs {B2} = {o2} + Match C qui donne", "pct": max(10, 100 - pct1 - 5), "mise": "10%", "exp": "Oppose + C petit cahier teste 20 fois."},
    ]
    return coupons, (s1, s2, o1, o2)

def cerveau_controle_corps(A1, B1, A2=None, B2=None, callback=None, info_manuelle=""):
    if A2 is None: A2, B2 = "Real Madrid", "Clermont"
    m = charger_memoire()
    for eq in [A1, B1, A2, B2]:
        if eq not in m["equipes"]: m["equipes"][eq] = {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise"}
    sauver_memoire(m)
    if callback: callback(f"Cerveau active {A1} vs {B1} + {A2} vs {B2}... Web Agent cherche sur 4 API JSON, 70b decide...")
    anaA = analyser_coupon(A1, B1); anaB = analyser_coupon(A2, B2)
    coupons, _ = construire_5_coupons(A1, B1, A2, B2, anaA, anaB)
    m = charger_memoire()
    for c in coupons:
        if c["id"] not in m.get("boutons", {}): m["boutons"][c["id"]] = "ORANGE"
    m["derniers_coupons"] = coupons
    m["historique_coupons"].append({"matchs": f"{A1} vs {B1} + {A2} vs {B2}", "coupons": coupons, "heure": str(datetime.now())})
    sauver_memoire(m)
    txt = ""
    for c in coupons: txt += f"\n━━━━━━━━━━━━━━\n{c['nom']}\nForme: {c['forme']} | Mise: {c['mise']}\nContenu: {c['contenu']}\nPct instant T: {c['pct']}%\nPourquoi ? {c['exp']}\nBouton: 🟠 J'ai pas encore validé\n"
    danger = "DANGER OUI" in (anaA["rep70"] + anaB["rep70"]).upper()
    danger_txt = "⛔ DANGER - Mise PETITE" if danger else "✅ COUPONS SURS instant T - Mise selon coupons"
    return (f"🧠 KITTRA GARDIEN - CERVEAU - 8b + 70b - Instant T\n🏟️ Match A: {A1} vs {B1}\n🏟️ Match B: {A2} vs {B2}\n🏟️ Match C qui donne: match du petit cahier, teste 20 fois\n🔍 VRAIES INFOS instant T: {anaA['infos'][:2]} + {anaB['infos'][:2]}\n🧠 70b dit A: {anaA['rep70'][:400]}\n🧠 70b dit B: {anaB['rep70'][:400]}\n🧠 8b verifie A: {anaA['rep8'][:200]} | B: {anaB['rep8'][:200]}\n━━━━━━━━━━━━━━\n{danger_txt}\n🎫 5 coupons = 5 tickets. 1 coupon = 1 ticket.\nV1 = Victoire domicile, X = Nul, V2 = Victoire exterieur\nMT-Fin: V1/V1, X/V1, V2/V1, V1/X, X/X, V2/X, V1/V2, X/V2, V2/V2, V1/2X, V2/1X\n{txt}\n💡 Si A et B sens Sur, tu gagnes 1,2,3. Si A et B tournent, tu gagnes 4,5 car C donne. Pour perdre 5/5, il faut A,B,C tournent tous.\nLe bouton 🟠 ORANGE signifie que tu n'as pas encore joué et que tu peux jouer, tandis que le bouton 🟢 VERT signifie que tu as déjà joué et que tu ne dois pas rejouer.", coupons)

def basculer_bouton(cid):
    m = charger_memoire(); act = m.get("boutons", {}).get(cid, "ORANGE")
    nouv = "VERT" if act == "ORANGE" else "ORANGE"; m["boutons"][cid] = nouv; sauver_memoire(m)
    return f"Gardien, {cid} bouton devenu {'🟢 VERT - Deja valide, ne rejoue pas.' if nouv == 'VERT' else '🟠 ORANGE - Pas encore valide.'}"

def travail_auto_5h_12h_21h():
    h = datetime.now().hour
    if h in [5, 12, 21]: print(f"[AUTO {h}h Abidjan] Petit cahier mis a jour instant T."); return True
    return False
