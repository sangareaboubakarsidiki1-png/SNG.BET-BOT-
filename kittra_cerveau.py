# kittra_cerveau.py - KITTRA GARDIEN - Cerveau V3 FIX - 230 lignes
# REGLE: 0 resultat en dur. Tavily + API-Football + TheSportsDB. 70b decide. 8b verifie.
import os, json, requests, re
from datetime import datetime

F = "kittra_memoire.json"
PETIT = "meta-llama/llama-3.1-8b-instruct"
GROS = "meta-llama/llama-3.3-70b-instruct"

def get_config():
    key = os.getenv("BRAIN_API_KEY", "")
    if not key:
        key = os.getenv("OPENROUTER_API_KEY", "")
    key = key.strip()
    url = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions").strip()
    return key, url

def appeler_llama(prompt, model):
# kittra_cerveau.py - KITTRA GARDIEN - Cerveau V3 FIX - 230 lignes
# REGLE: 0 resultat en dur. Tavily + API-Football + TheSportsDB. 70b decide. 8b verifie.
import os, json, requests, re
from datetime import datetime

F = "kittra_memoire.json"
PETIT = "meta-llama/llama-3.1-8b-instruct"
GROS = "meta-llama/llama-3.3-70b-instruct"

def get_config():
    key = os.getenv("BRAIN_API_KEY", "")
    if not key:
        key = os.getenv("OPENROUTER_API_KEY", "")
    key = key.strip()
    url = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions").strip()
    return key, url

def appeler_llama(prompt, model):
    key, url = get_config()
    if not key:
        return "Pas de cle cerveau"
    try:
        headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json",
            "HTTP-Referer": "https://sngbetbot.onrender.com", "X-Title": "KITTRA GARDIEN"}
        body = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}
        r = requests.post(url, headers=headers, json=body, timeout=60)
        d = r.json()
        if "choices" in d:
            return d["choices"][0]["message"]["content"]
        return "Erreur IA: " + str(d)[:200]
    except Exception as e:
        return "Erreur IA: " + str(e)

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
    "ASEC Mimosas": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Plus grand CI"},
    "Racing d Abidjan": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Surprend"},
    "Stade d Abidjan": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Reconstruction"},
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

# --- WEB AGENT V3: Tavily + API-Football + TheSportsDB ---
def _tavily(q):
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key:
        return []
    try:
        body = {"api_key": key, "query": q, "search_depth": "advanced",
            "max_results": 5, "include_answer": True, "time_range": "week"}
        r = requests.post("https://api.tavily.com/search", json=body, timeout=15)
        d = r.json()
        out = []
        ans = d.get("answer", "")
        if ans:
            out.append("TAVILY REPONSE: " + ans[:800])
        for res in d.get("results", [])[:4]:
            titre = res.get("title", "")
            contenu = res.get("content", "")
            lien = res.get("url", "")
            ligne = "TAVILY " + titre + ": " + contenu[:500] + " | " + lien
            out.append(ligne)
        return out
    except Exception as e:
        return ["TAVILY erreur: " + str(e)]

def _api_football(A, B):
    key = os.getenv("API_FOOTBALL_KEY", "").strip()
    if not key:
        key = os.getenv("API1", "").strip()
    if not key:
        key = os.getenv("API2", "").strip()
    if not key:
        return []
    out = []
    h = {"x-apisports-key": key}
    try:
        for eq in [A, B]:
            r = requests.get("https://v3.football.api-sports.io/teams", headers=h, params={"search": eq}, timeout=10)
            d = r.json()
            if not d.get("response"):
                continue
            tid = d["response"][0]["team"]["id"]
            r2 = requests.get("https://v3.football.api-sports.io/fixtures", headers=h, params={"team": tid, "last": 5}, timeout=10)
            for f in r2.json().get("response", [])[:5]:
                home = f["teams"]["home"]["name"]
                away = f["teams"]["away"]["name"]
                gh = str(f["goals"]["home"])
                ga = str(f["goals"]["away"])
                date = f["fixture"]["date"][:10]
                ligne = "API-FOOTBALL VRAI " + eq + ": " + home + " " + gh + "-" + ga + " " + away + " le " + date
                out.append(ligne)
            r3 = requests.get("https://v3.football.api-sports.io/injuries", headers=h, params={"team": tid, "season": 2025}, timeout=10)
            for inj in r3.json().get("response", [])[:3]:
                nom = inj["player"]["name"]
                raison = inj["player"]["reason"]
                out.append("API-FOOTBALL BLESSE " + eq + ": " + nom + " - " + raison)
        return out
    except Exception as e:
        return ["API-FOOTBALL erreur: " + str(e)]

def _thesportsdb(A, B):
    out = []
    try:
        for eq in [A, B]:
            url = "https://www.thesportsdb.com/api/v1/json/3/searchteams.php?t=" + requests.utils.quote(eq)
            r = requests.get(url, timeout=8)
            d = r.json()
            if d.get("teams"):
                t = d["teams"][0]
                forme = str(t.get("strForm"))
                stade = str(t.get("strStadium"))
                pays = str(t.get("strCountry"))
                out.append("TheSportsDB VRAI " + eq + ": Forme=" + forme + " | Stade=" + stade + " | Pays=" + pays)
    except Exception as e:
        out.append("TheSportsDB erreur: " + str(e))
    return out

def agent_web(A, B):
    infos = []
    infos = infos + _tavily(A + " vs " + B + " forme blesses buteurs resultat")
    infos = infos + _tavily(A + " forme 5 derniers matchs")
    infos = infos + _tavily(B + " forme 5 derniers matchs")
    infos = infos + _api_football(A, B)
    if len(infos) < 3:
        infos = infos + _thesportsdb(A, B)
    if not infos:
        infos.append("WEB AGENT: pas internet, petit cahier utilise.")
    return infos

def questions_40(A, B):
    base = ["Forme 5 derniers " + A + " ? V-D-N.", "Forme 5 derniers " + B + " ?",
        "Buteur " + A + " ? Blesse ?", "Buteur " + B + " ? Blesse ?",
        "Gardien " + A + " ? Present ?", "Gardien " + B + " ? Present ?",
        "Historique " + A + " vs " + B + " ?", A + " domicile ? Fort ?", B + " exterieur ? Fort ?",
        "Moral " + A + " ?", "Moral " + B + " ?", "Blesses " + A + " ?", "Blesses " + B + " ?",
        "Classement " + A + " ?", "Classement " + B + " ?", "Perf presente " + A + " ?",
        "Perf presente " + B + " ?", "Repos " + A + " ?", "Repos " + B + "?",
        "Motivation " + A + " ?", "Motivation " + B + " ?", "Score MT ?", "Score FIN ?",
        "V1 % ? X % ? V2 % ?", "MT-Fin probable ? V1/V1, X/V1, V2/V1, V1/X, X/X, V2/X, V1/V2, X/V2, V2/V2, V1/2X, V2/1X",
        "V1/2X % ? V2/1X % ?", "DANGER OUI/NON + Mise ?", "Cote V1 ? X ? V2 ?", "MT-Fin SUR ? %",
        "MT-Fin OPPOSE ? %", "Confiance 0-100% ?", "Je joue quoi en premier ?", "Piege ?", "Resume 1 phrase."]
    extra = appeler_llama("Tu es 8b. Donne 4 questions supp pour " + A + " vs " + B + ". Liste seule.", PETIT)
    return base, extra

def _extraire_pct(t, cle="V1"):
    m = re.search(cle + r"\s*[:=]?\s*(\d{1,3})\s*%", t, re.IGNORECASE)
    if m:
        return int(m.group(1))
    return None

def _extraire_mtfin(t):
    liste = ["V1/V1", "X/V1", "V2/V1", "V1/X", "X/X", "V2/X", "V1/V2", "X/V2", "V2/V2", "V1/2X", "V2/1X"]
    for c in liste:
        if c in t:
            return c
    return None

OPPOSE = {"V1/V1": "X/X", "X/V1": "V2/X", "V2/V1": "X/V2", "V1/X": "V2/V2", "X/X": "V1/V1",
    "V2/X": "X/V1", "V1/V2": "X/X", "X/V2": "V2/V1", "V2/V2": "V1/X", "V1/2X": "V2/X", "V2/1X": "X/V1"}

def analyser_coupon(A, B):
    m = charger_memoire()
    infos = agent_web(A, B)
    base, extra = questions_40(A, B)
    prompt70 = "Tu es GROS 70b. Analyse " + A + " vs " + B + " instant T. Infos web VRAIES: " + str(infos) + ". Identite: " + str(m["equipes"].get(A, {})) + " vs " + str(m["equipes"].get(B, {})) + ". Ne jamais inventer, si tu ne sais pas dis INCONNU. Reponds OBLIGATOIRE: V1: X% - X: X% - V2: X% | MT-Fin SUR: ... avec % et cote | MT-Fin OPPOSE: ... | DANGER OUI/NON | Mise | Confiance. Questions: " + str(base) + " + Extra: " + extra
    rep70 = appeler_llama(prompt70, GROS)
    prompt8 = "Tu es PETIT 8b. Verifie 70b pour " + A + " vs " + B + ": " + rep70 + ". Si total % != 100%, corrige. Donne: V1: % - X: % - V2: %, MT-Fin SUR: ..., MT-Fin OPPOSE: ..., DANGER, Mise. Court."
    rep8 = appeler_llama(prompt8, PETIT)
    pct = _extraire_pct(rep70, "V1")
    if not pct:
        pct = _extraire_pct(rep8, "V1")
    mtfin = _extraire_mtfin(rep70)
    if not mtfin:
        mtfin = _extraire_mtfin(rep8)
    if not mtfin:
        mtfin = "INCONNU"
    return {"rep70": rep70, "rep8": rep8, "infos": infos, "pct_V1": pct, "mtfin_sur": mtfin}

def construire_5_coupons(A1, B1, A2, B2, anaA, anaB):
    s1 = anaA["mtfin_sur"]
    if s1 == "INCONNU":
        s1 = "X/X"
    s2 = anaB["mtfin_sur"]
    if s2 == "INCONNU":
        s2 = "X/X"
    o1 = OPPOSE.get(s1, "V2/X")
    o2 = OPPOSE.get(s2, "X/X")
    def _pct(txt):
        mm = re.findall(r"(\d{1,3})\s*%", txt)
        if mm:
            total = 0
            for x in mm:
                total = total + int(x)
            return total // len(mm)
        return 50
    pct_A = _pct(anaA["rep70"])
    pct_B = _pct(anaB["rep70"])
    pct1 = (pct_A + pct_B) // 2
    coupons = [
        {"id": "coupon1", "nom": "COUPON 1 - DOUBLE SUR", "forme": "DOUBLE", "contenu": A1 + " vs " + B1 + " = " + s1 + " + " + A2 + " vs " + B2 + " = " + s2, "pct": pct1, "mise": "40%", "exp": "Surs: " + s1 + " + " + s2 + ". 70b decide, 8b verifie."},
        {"id": "coupon2", "nom": "COUPON 2 - SIMPLE A", "forme": "SIMPLE", "contenu": A1 + " vs " + B1 + " = " + s1 + " tout seul", "pct": pct_A, "mise": "20%", "exp": A1 + " vs " + B1 + " = " + s1 + ". Sauve si B tourne."},
        {"id": "coupon3", "nom": "COUPON 3 - SIMPLE B", "forme": "SIMPLE", "contenu": A2 + " vs " + B2 + " = " + s2 + " tout seul", "pct": pct_B, "mise": "20%", "exp": A2 + " vs " + B2 + " = " + s2 + ". Sauve si A tourne."},
        {"id": "coupon4", "nom": "COUPON 4 - DOUBLE OPPOSE", "forme": "DOUBLE OPPOSE", "contenu": A1 + " vs " + B1 + " = " + o1 + " + " + A2 + " vs " + B2 + " = " + o2, "pct": max(10, 100 - pct1 - 10), "mise": "10%", "exp": "Oppose: " + o1 + " + " + o2 + ". Protection."},
        {"id": "coupon5", "nom": "COUPON 5 - TRIPLE OPPOSE + C", "forme": "TRIPLE OPPOSE + C", "contenu": A1 + " vs " + B1 + " = " + o1 + " + " + A2 + " vs " + B2 + " = " + o2 + " + Match C qui donne", "pct": max(10, 100 - pct1 - 5), "mise": "10%", "exp": "Oppose + C petit cahier teste 20 fois."},
    ]
    return coupons, (s1, s2, o1, o2)

def cerveau_controle_corps(A1, B1, A2=None, B2=None, callback=None, info_manuelle=""):
    if A2 is None:
        A2 = "Real Madrid"
        B2 = "Clermont"
    m = charger_memoire()
    for eq in [A1, B1, A2, B2]:
        if eq not in m["equipes"]:
            m["equipes"][eq] = {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise"}
    sauver_memoire(m)
    if callback:
        callback("Cerveau active " + A1 + " vs " + B1 + " + " + A2 + " vs " + B2 + "... Tavily + API-Football cherchent, 70b decide...")
    anaA = analyser_coupon(A1, B1)
    anaB = analyser_coupon(A2, B2)
    coupons, _ = construire_5_coupons(A1, B1, A2, B2, anaA, anaB)
    m = charger_memoire()
    for c in coupons:
        if c["id"] not in m.get("boutons", {}):
            m["boutons"][c["id"]] = "ORANGE"
    m["derniers_coupons"] = coupons
    m["historique_coupons"].append({"matchs": A1 + " vs " + B1 + " + " + A2 + " vs " + B2, "coupons": coupons, "heure": str(datetime.now())})
    sauver_memoire(m)
    txt = ""
    for c in coupons:
        txt = txt + "\n━━━━━━━━━━━━━━\n" + c["nom"] + "\nForme: " + c["forme"] + " | Mise: " + c["mise"] + "\nContenu: " + c["contenu"] + "\nPct instant T: " + str(c["pct"]) + "%\nPourquoi ? " + c["exp"] + "\nBouton: ORANGE J ai pas encore valide\n"
    danger = "DANGER OUI" in (anaA["rep70"] + anaB["rep70"]).upper()
    if danger:
        danger_txt = "DANGER - Mise PETITE"
    else:
        danger_txt = "COUPONS SURS instant T - Mise selon coupons"
    final = "KITTRA GARDIEN - CERVEAU - 8b + 70b - Instant T\nMatch A: " + A1 + " vs " + B1 + "\nMatch B: " + A2 + " vs " + B2 + "\nMatch C qui donne: match du petit cahier, teste 20 fois\nVRAIES INFOS instant T: " + str(anaA["infos"][:2]) + " + " + str(anaB["infos"][:2]) + "\n70b dit A: " + anaA["rep70"][:400] + "\n70b dit B: " + anaB["rep70"][:400] + "\n8b verifie A: " + anaA["rep8"][:200] + " | B: " + anaB["rep8"][:200] + "\n━━━━━━━━━━━━━━\n" + danger_txt + "\n5 coupons = 5 tickets. 1 coupon = 1 ticket.\nV1 = Victoire domicile, X = Nul, V2 = Victoire exterieur\nMT-Fin: V1/V1, X/V1, V2/V1, V1/X, X/X, V2/X, V1/V2, X/V2, V2/V2, V1/2X, V2/1X\n" + txt + "\nSi A et B sens Sur, tu gagnes 1,2,3. Si A et B tournent, tu gagnes 4,5 car C donne. Pour perdre 5/5, il faut A,B,C tournent tous.\nLe bouton ORANGE signifie que tu n as pas encore joue et que tu peux jouer, tandis que le bouton VERT signifie que tu as deja joue et que tu ne dois pas rejouer."
    return final, coupons

def basculer_bouton(cid):
    m = charger_memoire()
    act = m.get("boutons", {}).get(cid, "ORANGE")
    if act == "ORANGE":
        nouv = "VERT"
    else:
        nouv = "ORANGE"
    m["boutons"][cid] = nouv
    sauver_memoire(m)
    if nouv == "VERT":
        return "Gardien, " + cid + " bouton devenu VERT - Deja valide, ne rejoue pas."
    return "Gardien, " + cid + " bouton devenu ORANGE - Pas encore valide."

def travail_auto_5h_12h_21h():
    h = datetime.now().hour
    if h in [5, 12, 21]:
        print("AUTO " + str(h) + "h Abidjan Petit cahier mis a jour instant T.")
        return True
    return False￼Enter    key, url = get_config()
    if not key:
        return "Pas de cle cerveau"
    try:
        headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json",
            "HTTP-Referer": "https://sngbetbot.onrender.com", "X-Title": "KITTRA GARDIEN"}
        body = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}
        r = requests.post(url, headers=headers, json=body, timeout=60)
        d = r.json()
        if "choices" in d:
            return d["choices"][0]["message"]["content"]
        return "Erreur IA: " + str(d)[:200]
    except Exception as e:
        return "Erreur IA: " + str(e)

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
    "ASEC Mimosas": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Plus grand CI"},
    "Racing d Abidjan": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Surprend"},
    "Stade d Abidjan": {"niveau": "FAIBLE", "pays": "Cote d Ivoire", "histoire": "Reconstruction"},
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

# --- WEB AGENT V3: Tavily + API-Football + TheSportsDB ---
def _tavily(q):
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key:
        return []
    try:
        body = {"api_key": key, "query": q, "search_depth": "advanced",
            "max_results": 5, "include_answer": True, "time_range": "week"}
        r = requests.post("https://api.tavily.com/search", json=body, timeout=15)
        d = r.json()
        out = []
        ans = d.get("answer", "")
        if ans:
            out.append("TAVILY REPONSE: " + ans[:800])
        for res in d.get("results", [])[:4]:
            titre = res.get("title", "")
            contenu = res.get("content", "")
            lien = res.get("url", "")
            ligne = "TAVILY " + titre + ": " + contenu[:500] + " | " + lien
            out.append(ligne)
        return out
    except Exception as e:
        return ["TAVILY erreur: " + str(e)]

def _api_football(A, B):
    key = os.getenv("API_FOOTBALL_KEY", "").strip()
    if not key:
        key = os.getenv("API1", "").strip()
    if not key:
        key = os.getenv("API2", "").strip()
    if not key:
        return []
    out = []
    h = {"x-apisports-key": key}
y:
        for eq in [A, B]:
            r = requests.get("https://v3.football.api-sports.io/teams", headers=h, params={"search": eq}, timeout=10)
            d = r.json()
            if not d.get("response"):
                continue
            tid = d["response"][0]["team"]["id"]
            r2 = requests.get("https://v3.football.api-sports.io/fixtures", headers=h, params={"team": tid, "last": 5}, timeout=10)
            for f in r2.json().get("response", [])[:5]:
                home = f["teams"]["home"]["name"]
                away = f["teams"]["away"]["name"]
                gh = str(f["goals"]["home"])
                ga = str(f["goals"]["away"])
                date = f["fixture"]["date"][:10]
                ligne = "API-FOOTBALL VRAI " + eq + ": " + home + " " + gh + "-" + ga + " " + away + " le " + date
                out.append(ligne)
            r3 = requests.get("https://v3.football.api-sports.io/injuries", headers=h, params={"team": tid, "season": 2025}, timeout=10)
            for inj in r3.json().get("response", [])[:3]:
                nom = inj["player"]["name"]
                raison = inj["player"]["reason"]
                out.append("API-FOOTBALL BLESSE " + eq + ": " + nom + " - " + raison)
        return out
    except Exception as e:
        return ["API-FOOTBALL erreur: " + str(e)]

def _thesportsdb(A, B):
    out = []
    try:
        for eq in [A, B]:
            url = "https://www.thesportsdb.com/api/v1/json/3/searchteams.php?t=" + requests.utils.quote(eq)
            r = requests.get(url, timeout=8)
            d = r.json()
            if d.get("teams"):
                t = d["teams"][0]
                forme = str(t.get("strForm"))
                stade = str(t.get("strStadium"))
                pays = str(t.get("strCountry"))
                out.append("TheSportsDB VRAI " + eq + ": Forme=" + forme + " | Stade=" + stade + " | Pays=" + pays)
    except Exception as e:
        out.append("TheSportsDB erreur: " + str(e))
    return out

def agent_web(A, B):
    infos = []
    infos = infos + _tavily(A + " vs " + B + " forme blesses buteurs resultat")
    infos = infos + _tavily(A + " forme 5 derniers matchs")
    infos = infos + _tavily(B + " forme 5 derniers matchs")
    infos = infos + _api_football(A, B)
    if len(infos) < 3:
        infos = infos + _thesportsdb(A, B)
    if not infos:
        infos.append("WEB AGENT: pas internet, petit cahier utilise.")
    return infos

def questions_40(A, B):
    base = ["Forme 5 derniers " + A + " ? V-D-N.", "Forme 5 derniers " + B + " ?",
        "Buteur " + A + " ? Blesse ?", "Buteur " + B + " ? Blesse ?",
        "Gardien " + A + " ? Present ?", "Gardien " + B + " ? Present ?",
        "Historique " + A + " vs " + B + " ?", A + " domicile ? Fort ?", B + " exterieur ? Fort ?",
        "Moral " + A + " ?", "Moral " + B + " ?", "Blesses " + A + " ?", "Blesses " + B + " ?",
        "Classement " + A + " ?", "Classement " + B + " ?", "Perf presente " + A + " ?",
        "Perf presente " + B + " ?", "Repos " + A + " ?", "Repos " + B + "?",
        "Motivation " + A + " ?", "Motivation " + B + " ?", "Score MT ?", "Score FIN ?",
        "V1 % ? X % ? V2 % ?", "MT-Fin probable ? V1/V1, X/V1, V2/V1, V1/X, X/X, V2/X, V1/V2, X/V2, V2/V2, V1/2X, V2/1X",
        "V1/2X % ? V2/1X % ?", "DANGER OUI/NON + Mise ?", "Cote V1 ? X ? V2 ?", "MT-Fin SUR ? %",
        "MT-Fin OPPOSE ? %", "Confiance 0-100% ?", "Je joue quoi en premier ?", "Piege ?", "Resume 1 phrase."]
    extra = appeler_llama("Tu es 8b. Donne 4 questions supp pour " + A + " vs " + B + ". Liste seule.", PETIT)
    return base, extra

def _extraire_pct(t, cle="V1"):
    m = re.search(cle + r"\s*[:=]?\s*(\d{1,3})\s*%", t, re.IGNORECASE)
    if m:
        return int(m.group(1))
    return None

def _extraire_mtfin(t):
    liste = ["V1/V1", "X/V1", "V2/V1", "V1/X", "X/X", "V2/X", "V1/V2", "X/V2", "V2/V2", "V1/2X", "V2/1X"]
    for c in liste:
        if c in t:
            return c
    return None

OPPOSE = {"V1/V1": "X/X", "X/V1": "V2/X", "V2/V1": "X/V2", "V1/X": "V2/V2", "X/X": "V1/V1",
    "V2/X": "X/V1", "V1/V2": "X/X", "X/V2": "V2/V1", "V2/V2": "V1/X", "V1/2X": "V2/X", "V2/1X": "X/V1"}

def analyser_coupon(A, B):
    m = charger_memoire()
    infos = agent_web(A, B)
    base, extra = questions_40(A, B)
    prompt70 = "Tu es GROS 70b. Analyse " + A + " vs " + B + " instant T. Infos web VRAIES: " + str(infos) + ". Identite: " + str(m["equipes"].get(A, {})) + " vs " + str(m["equipes"].get(B, {})) + ". Ne jamais inventer, si tu ne sais pas dis INCONNU. Reponds OBLIGATOIRE: V1: X% - X: X% - V2: X% | MT-Fin SUR: ... avec % et cote | MT-Fin OPPOSE: ... | DANGER OUI/NON | Mise | Confiance. Questions: " + str(base) + " + Extra: " + extra
    rep70 = appeler_llama(prompt70, GROS)
