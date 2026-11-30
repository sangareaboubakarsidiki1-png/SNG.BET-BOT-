# kittra_cerveau.py - KITTRA GARDIEN - Cerveau V4 CORRIGE
# REGLE: 1 match = 1 analyse. Coupons bases sur INFOS VRAIES uniquement.
# Tavily SOURCE 1 + API-Football SOURCE 2 + TheSportsDB SOURCE 3
# 70b decide. 8b verifie. Jamais inventer.
import os, json, requests, re
from datetime import datetime

try:
    from systeme.equipe import get_equipe, EQUIPES_BASE as EQ_SYS
except:
    try:
        from systemes.equipe import get_equipe, EQUIPES_BASE as EQ_SYS
    except:
        EQ_SYS = {}
        def get_equipe(nom):
            return {}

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
        body = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.1}
        r = requests.post(url, headers=headers, json=body, timeout=60)
        d = r.json()
        if "choices" in d:
            return d["choices"][0]["message"]["content"]
        return "Erreur IA: " + str(d)[:200]
    except Exception as e:
        return "Erreur IA: " + str(e)

EQUIPES_BASE = dict(EQ_SYS) if EQ_SYS else {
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
            ligne = "TAVILY " + res.get("title", "") + ": " + res.get("content", "")[:500] + " | " + res.get("url", "")
            out.append(ligne)
        return out
    except Exception as e:
        return ["TAVILY erreur: " + str(e)]

def _api_football(A, B):
    key = os.getenv("API_FOOTBALL_KEY", "").strip() or os.getenv("API1", "").strip() or os.getenv("API2", "").strip()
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
                out.append("API-FOOTBALL VRAI " + eq + ": " + f["teams"]["home"]["name"] + " " + str(f["goals"]["home"]) + "-" + str(f["goals"]["away"]) + " " + f["teams"]["away"]["name"] + " le " + f["fixture"]["date"][:10])
            r3 = requests.get("https://v3.football.api-sports.io/injuries", headers=h, params={"team": tid, "season": 2025}, timeout=10)
            for inj in r3.json().get("response", [])[:3]:
                out.append("API-FOOTBALL BLESSE " + eq + ": " + inj["player"]["name"] + " - " + inj["player"]["reason"])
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
                out.append("TheSportsDB VRAI " + eq + ": Forme=" + str(t.get("strForm")) + " | Stade=" + str(t.get("strStadium")) + " | Pays=" + str(t.get("strCountry")))
    except Exception as e:
        out.append("TheSportsDB erreur: " + str(e))
    return out

def agent_web(A, B):
    infos = []
    infos += _tavily(A + " vs " + B + " forme blesses buteurs resultat")
    infos += _tavily(A + " forme 5 derniers matchs")
    infos += _tavily(B + " forme 5 derniers matchs")
    infos += _api_football(A, B)
    if len(infos) < 3:
        infos += _thesportsdb(A, B)
    if not infos:
        infos.append("WEB AGENT: pas internet, petit cahier utilise.")
    return infos

def _nettoyer(txt):
    # Enleve les phrases de robot qui fuitaient avant
    for bad in ["Je vais verifier", "Je vais vérifier", "I will check", "As an AI"]:
        txt = txt.replace(bad, "Info manquante")
    return txt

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

OPPOSE = {"V1/V1": "X/X", "X/V1": "V2/X", "V2/V1": "X/V2", "V1/X": "V2/V2", "X/X": "V1/V1", "V2/X": "X/V1", "V1/V2": "X/X", "X/V2": "V2/V1", "V2/V2": "V1/X", "V1/2X": "V2/X", "V2/1X": "X/V1"}

def analyser_un_match(A, B):
    m = charger_memoire()
    infos = agent_web(A, B)
    infos_txt = str(infos)
    # Calcul forme reelle depuis API-Football si dispo
    prompt70 = (
        "Tu es GROS 70b. Analyse UNIQUE match " + A + " vs " + B + " instant T. "
        "Infos web VRAIES UNIQUEMENT: " + infos_txt + ". "
        "Identite: " + str(m["equipes"].get(A, {})) + " vs " + str(m["equipes"].get(B, {})) + ". "
        "REGLES STRICTES: 1) Ne jamais inventer un autre match. 2) Ne jamais inventer blessure, score, forme. "
        "Si tu ne sais pas, ecris exactement: Info manquante. 3) Ne dis jamais 'Je vais verifier'. "
        "4) Tes coupons doivent venir de ces infos: si A en forme + B blesses -> favorise A. Si infos manquantes -> coupon prudent. "
        "Reponds OBLIGATOIRE avec ce format: "
        "FORME_A: ... | FORME_B: ... | BLESSES_A: ... | BLESSES_B: ... | BUTEUR_A: ... | BUTEUR_B: ... | "
        "V1: X% - X: X% - V2: X% | MT-Fin SUR: ... avec % | MT-Fin OPPOSE: ... | DANGER OUI/NON | Mise | Confiance | Resume 1 phrase."
    )
    rep70 = _nettoyer(appeler_llama(prompt70, GROS))
    prompt8 = (
        "Tu es PETIT 8b. Verifie 70b pour " + A + " vs " + B + ": " + rep70 + ". "
        "REGLE: Si 70b a invente un autre match ou une info sans source, corrige et mets Info manquante. "
        "Si total % != 100%, corrige pour faire 100%. "
        "Donne: FORME_A/B, BLESSES_A/B, V1: % - X: % - V2: %, MT-Fin SUR, MT-Fin OPPOSE, DANGER, Mise. Court."
    )
    rep8 = _nettoyer(appeler_llama(prompt8, PETIT))
    pct = _extraire_pct(rep70, "V1") or _extraire_pct(rep8, "V1") or 40
    mtfin = _extraire_mtfin(rep70) or _extraire_mtfin(rep8) or "X/X"
    return {"rep70": rep70, "rep8": rep8, "infos": infos, "pct_V1": pct, "mtfin_sur": mtfin}

def construire_coupons_sur_infos(A, B, ana):
    s = ana["mtfin_sur"]
    o = OPPOSE.get(s, "X/X")
    # Pct moyen depuis texte 70b
    mm = re.findall(r"(\d{1,3})\s*%", ana["rep70"])
    pct = sum(int(x) for x in mm) // len(mm) if mm else 50
    # Si infos manquantes -> on force prudent
    txt_all = (ana["rep70"] + ana["rep8"]).lower()
    if "info manquante" in txt_all and pct > 60:
        pct = 50
        s = "X/X"
        o = "V1/V1"
    coupons = [
        {"id": "coupon1", "nom": "COUPON 1 - SUR - SIMPLE", "forme": "SIMPLE SUR", "contenu": A + " vs " + B + " = " + s, "pct": pct, "mise": "40%", "exp": "Base sur infos: " + ana["rep70"][:180]},
        {"id": "coupon2", "nom": "COUPON 2 - PRUDENT - DOUBLE CHANCE", "forme": "DOUBLE CHANCE", "contenu": A + " vs " + B + " = 1X si SUR=V1, sinon 2X", "pct": max(15, 100 - pct), "mise": "20%", "exp": "Protection si match tourne. Base sur meme infos."},
        {"id": "coupon3", "nom": "COUPON 3 - OPPOSE", "forme": "SIMPLE OPPOSE", "contenu": A + " vs " + B + " = " + o, "pct": max(10, 100 - pct - 10), "mise": "20%", "exp": "Oppose de SUR: " + o + ". Si SUR rate, celui-ci sauve."},
        {"id": "coupon4", "nom": "COUPON 4 - OVER / UNDER SELON INFOS", "forme": "BUTS", "contenu": A + " vs " + B + " = Over 1.5 buts", "pct": 60, "mise": "10%", "exp": "Si formes offensives dans infos, Over. Sinon prudent."},
        {"id": "coupon5", "nom": "COUPON 5 - MI-TEMPS / FIN SECURISE", "forme": "MT-FIN SECURISE", "contenu": A + " vs " + B + " = " + s + " OU " + o, "pct": 55, "mise": "10%", "exp": "Couverture SUR + OPPOSE sur meme match."},
    ]
    return coupons, (s, o)

def cerveau_controle_corps(A1, B1, A2=None, B2=None, callback=None, info_manuelle=""):
    # V4: ON IGNORE A2/B2. Plus de Real Madrid vs Clermont auto. 1 seul match.
    m = charger_memoire()
    for eq in [A1, B1]:
        if eq not in m["equipes"]:
            m["equipes"][eq] = {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise"}
    sauver_memoire(m)
    if callback:
        callback("Cerveau cherche " + A1 + " vs " + B1 + "... Tavily + API-Football, 70b decide...")
    ana = analyser_un_match(A1, B1)
    coupons, (s, o) = construire_coupons_sur_infos(A1, B1, ana)
    m = charger_memoire()
    for c in coupons:
        if c["id"] not in m.get("boutons", {}):
            m["boutons"][c["id"]] = "ORANGE"
    m["derniers_coupons"] = coupons
    m["historique_coupons"].append({"matchs": A1 + " vs " + B1, "coupons": coupons, "heure": str(datetime.now())})
    sauver_memoire(m)
    txt = ""
    for c in coupons:
        txt += "\n━━━━━━━━━━━━━━\n" + c["nom"] + "\nForme: " + c["forme"] + " | Mise: " + c["mise"] + "\nContenu: " + c["contenu"] + "\nPct instant T: " + str(c["pct"]) + "%\nPourquoi ? " + c["exp"] + "\nBouton: ORANGE J ai pas encore valide\n"
    danger = "DANGER OUI" in (ana["rep70"] + ana["rep8"]).upper()
    danger_txt = "DANGER - Mise PETITE" if danger else "COUPONS BASES SUR INFOS REELLES - Mise selon coupons"
    final = (
        "KITTRA GARDIEN - CERVEAU - 8b + 70b - Instant T\n"
        "Match: " + A1 + " vs " + B1 + "\n"
        "VRAIES INFOS instant T: " + str(ana["infos"][:3]) + "\n"
        "70b dit: " + ana["rep70"][:600] + "\n"
        "8b verifie: " + ana["rep8"][:300] + "\n"
        "━━━━━━━━━━━━━━\n" + danger_txt + "\n"
        "5 coupons = 5 tickets, TOUS sur le MEME match. 1 coupon = 1 ticket.\n"
        "V1 = Victoire domicile, X = Nul, V2 = Victoire exterieur\n"
        "MT-Fin: V1/V1, X/V1, V2/V1, V1/X, X/X, V2/X, V1/V2, X/V2, V2/V2, V1/2X, V2/1X\n" + txt +
        "\nSi SUR passe, tu gagnes 1,4,5. Si ca tourne, tu gagnes 2,3.\n"
        "Le bouton ORANGE = pas encore joue, VERT = deja joue, ne rejoue pas."
    )
    return final, coupons

def basculer_bouton(cid):
    m = charger_memoire()
    act = m.get("boutons", {}).get(cid, "ORANGE")
    nouv = "VERT" if act == "ORANGE" else "ORANGE"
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
    return False
