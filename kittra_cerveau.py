# kittra_cerveau.py - SNG.BET-BOT V6.3 - CLEAN
# API-Football en 1er, sinon Sans API -> Tavily + TheSportsDB
# A=INTERIEUR / B=EXTERIEUR - Jamais inverser - Jamais inventer
import os, json, re, requests
from datetime import datetime

F = "kittra_memoire.json"
PETIT = "meta-llama/llama-3.1-8b-instruct"
GROS = "meta-llama/llama-3.3-70b-instruct"

def get_config():
    k = os.getenv("BRAIN_API_KEY", "") or os.getenv("OPENROUTER_API_KEY", "")
    u = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions").strip()
    return k.strip(), u

def appeler_llama(prompt, model):
    key, url = get_config()
    if not key:
        return "Manquant - Pas de cle cerveau"
    try:
        r = requests.post(url, headers={"Authorization": "Bearer " + key, "Content-Type": "application/json", "HTTP-Referer": "https://sngbetbot.onrender.com", "X-Title": "SNG BET BOT"}, json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.1}, timeout=60)
        d = r.json()
        return d["choices"][0]["message"]["content"] if "choices" in d else "Manquant"
    except Exception as e:
        return "Manquant - Erreur IA: " + str(e)

def charger_memoire():
    if os.path.exists(F):
        try:
            return json.load(open(F, encoding="utf-8"))
        except:
            pass
    return {"equipes": {}, "historique_coupons": [], "derniers_coupons": []}

def sauver_memoire(m):
    try:
        json.dump(m, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except:
        pass

# ---------- COUCHE 1 : API-FOOTBALL - CORRIGEE V6.3 ----------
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
    "Man City": "Manchester City",
    "Man United": "Manchester United",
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
        for eq in [A, B]:
            nom_recherche = ALIAS.get(eq, eq)
            print("API-FOOTBALL: recherche equipe " + eq + " -> " + nom_recherche)
            r = requests.get("https://v3.football.api-sports.io/teams", headers=h, params={"search": nom_recherche}, timeout=10)
            d = r.json()
            print("API-FOOTBALL: teams " + eq + " status=" + str(r.status_code) + " nb=" + str(len(d.get("response", []))))
            if not d.get("response"):
                if nom_recherche != eq:
                    r = requests.get("https://v3.football.api-sports.io/teams", headers=h, params={"search": eq}, timeout=10)
                    d = r.json()
                    if not d.get("response"):
                        continue
                else:
                    continue
            tid = d["response"][0]["team"]["id"]
            r2 = requests.get("https://v3.football.api-sports.io/fixtures", headers=h, params={"team": tid, "season": saison, "last": 5}, timeout=10)
            print("API-FOOTBALL: fixtures " + eq + " status=" + str(r2.status_code) + " nb=" + str(len(r2.json().get("response", []))))
            for f in r2.json().get("response", [])[:5]:
                out.append("VRAI " + eq + ": " + f["teams"]["home"]["name"] + " " + str(f["goals"]["home"]) + "-" + str(f["goals"]["away"]) + " " + f["teams"]["away"]["name"] + " le " + f["fixture"]["date"][:10] + " | MT " + str(f["score"]["halftime"]["home"]) + "-" + str(f["score"]["halftime"]["away"]))
            r3 = requests.get("https://v3.football.api-sports.io/injuries", headers=h, params={"team": tid, "season": saison}, timeout=10)
            for inj in r3.json().get("response", [])[:3]:
                out.append("BLESSE " + eq + ": " + inj["player"]["name"] + " - " + inj["player"]["reason"])
            r4 = requests.get("https://v3.football.api-sports.io/fixtures", headers=h, params={"team": tid, "season": saison, "next": 1}, timeout=10)
            if r4.json().get("response"):
                f = r4.json()["response"][0]
                out.append("PROCHAIN " + eq + ": " + f["teams"]["home"]["name"] + " vs " + f["teams"]["away"]["name"] + " le " + f["fixture"]["date"][:10])
        print("API-FOOTBALL: total infos=" + str(len(out)))
        return out, "API-FOOTBALL_OK" if out else "API_VIDE"
    except Exception as e:
        print("API-FOOTBALL: ERREUR " + str(e))
        return [], "API_HS: " + str(e)

# ---------- COUCHE 2 : SANS API ----------
def _tavily(q):
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key:
        return []
    try:
        r = requests.post("https://api.tavily.com/search", json={"api_key": key, "query": q, "search_depth": "advanced", "max_results": 4, "include_answer": True, "time_range": "week"}, timeout=15)
        d = r.json()
        out = []
        if d.get("answer"):
            out.append("WEB: " + d["answer"][:600])
        for res in d.get("results", [])[:3]:
            out.append("WEB " + res.get("title", "") + ": " + res.get("content", "")[:400])
        return out
    except:
        return []

def _thesportsdb(A, B):
    out = []
    for eq in [A, B]:
        try:
            r = requests.get("https://www.thesportsdb.com/api/v1/json/3/searchteams.php?t=" + requests.utils.quote(eq), timeout=8)
            d = r.json()
            if d.get("teams"):
                t = d["teams"][0]
                out.append("DB " + eq + ": Forme=" + str(t.get("strForm")) + " | Stade=" + str(t.get("strStadium")) + " | Pays=" + str(t.get("strCountry")))
        except:
            pass
    return out

def agent_web(A, B):
    infos, source = _api_football(A, B)
    if infos:
        return infos, "API-FOOTBALL"
    infos = []
    infos += _tavily(A + " vs " + B + " forme blesses buteurs date heure")
    infos += _tavily(A + " 5 derniers matchs resultats MT Fin")
    infos += _tavily(B + " 5 derniers matchs resultats MT Fin")
    infos += _tavily(A + " vs " + B + " date prochain match")
    infos += _thesportsdb(A, B)
    if not infos:
        infos = ["WEB: pas internet"]
    return infos, "SANS_API_WEB"

QUESTIONS_30 = "A=INTERIEUR domicile. B=EXTERIEUR exterieur. Ne jamais inverser. 1) A 5 derniers scores ? 2) B 5 derniers scores ? 3) A MT/Fin 5 matchs ? 4) B MT/Fin 5 matchs ? 5) A combien fois menait MT ? 6) B combien fois menait MT ? 7) A buts marq/enc 5 matchs ? 8) B buts marq/enc 5 matchs ? 9) A clean sheet ? 10) B clean sheet ? 11) Dernier A score, buteur, MT/Fin ? 12) Avant-dernier A score, buteur, MT/Fin ? 13) Dernier B score, buteur, MT/Fin ? 14) Avant-dernier B score, buteur, MT/Fin ? 15) Buteurs A 2 derniers memes ? 16) Buteurs B 2 derniers memes ? 17) Defense A 2 derniers, solide ou craque ? 18) Defense B 2 derniers, solide ou craque ? 19) Defenseurs A fatigues ? 20) Defenseurs B fatigues ? 21) Buteur principal A joue ou blesse ? 22) Buteur principal B joue ou blesse ? 23) Defenseur principal A joue ou blesse ? 24) Defenseur principal B joue ou blesse ? 25) A manque defenseurs ? 26) B manque defenseurs ? 27) Date prochain match A vs B ? 28) A match dans 24h ? 29) B match dans 24h ? 30) A et B matchs semaine ? Fatigue ?"

def _extraire_pct(t, cle="V1"):
    m = re.search(cle + r"\s*[:=]?\s*(\d{1,3})\s*%", t, re.IGNORECASE)
    return int(m.group(1)) if m else None

def _extraire_mtfin(t):
    for c in ["V1/V1","X/V1","V2/V1","V1/X","X/X","V2/X","V1/V2","X/V2","V2/V2","V1/2X","V2/1X"]:
        if c in t:
            return c
    return None

OPPOSE = {"V1/V1":"X/X","X/V1":"V2/X","V2/V1":"X/V2","V1/X":"V2/V2","X/X":"V1/V1","V2/X":"X/V1","V1/V2":"X/X","X/V2":"V2/V1","V2/V2":"V1/X","V1/2X":"V2/X","V2/1X":"X/V1"}

def analyser_un_match(A, B):
    infos, source = agent_web(A, B)
    infos_txt = "\n".join(infos[:8])
    prompt70 = "Tu es 70b. Analyse UNIQUE " + A + " (INTERIEUR) vs " + B + " (EXTERIEUR). Source: " + source + ". Infos VRAIES: " + infos_txt + ". 30 QUESTIONS: " + QUESTIONS_30 + ". REGLES: 1) Ne jamais inverser A/B. 2) Ne jamais inventer. Si tu ne sais pas, ecris Manquant. 3) Ne dis jamais Je vais verifier. 4) Si 2+ Manquant -> V1 33% - N 34% - V2 33%, SUR=X, Mise petite. 5) Si joue dans 24h + semaine chargee -> baisse confiance. Reponds FORMAT: FORME_A: ... | FORME_B: ... | MT/FIN_A: ... | MT/FIN_B: ... | BLESSES_A: ... | BLESSES_B: ... | BUTEUR_A: ... | BUTEUR_B: ... | DEFENSE_A: ... | DEFENSE_B: ... | DATE: ... | V1: X% - N: X% - V2: X% | MT-Fin SUR: ... | MT-Fin OPPOSE: ... | DANGER OUI/NON | Mise | Resume 1 phrase."
    rep70 = appeler_llama(prompt70, GROS)
    prompt8 = "Tu es 8b. Verifie 70b pour " + A + " vs " + B + ": " + rep70 + ". Si 70b a invente, inverse A/B, ou info sans source, corrige et mets Manquant. Si total % != 100%, corrige pour 100%. Si 2+ Manquant, force V1 33% - N 34% - V2 33% et SUR=X. Donne: FORME_A/B, BLESSES_A/B, V1-N-V2, MT-Fin SUR, MT-Fin OPPOSE, DANGER, Mise. Court."
    rep8 = appeler_llama(prompt8, PETIT)
    pct = _extraire_pct(rep70, "V1") or _extraire_pct(rep8, "V1") or 40
    mtfin = _extraire_mtfin(rep70) or _extraire_mtfin(rep8) or "X/X"
    return {"rep70": rep70, "rep8": rep8, "infos": infos, "source": source, "pct_V1": pct, "mtfin_sur": mtfin}

def construire_coupons(A, B, ana):
    s = ana["mtfin_sur"]
    o = OPPOSE.get(s, "X/X")
    txt_all = (ana["rep70"] + ana["rep8"]).lower()
    nb_manquant = txt_all.count("manquant")
    pct = ana["pct_V1"]
    if nb_manquant >= 2 and pct > 60:
        pct = 50
        s = "X/X"
        o = "V1/V1"
    mises = ["10%", "30%", "20%", "20%", "20%"] if nb_manquant >= 2 else ["40%", "20%", "20%", "10%", "10%"]
    return [ {"id": "coupon1", "nom": "COUPON 1 - SUR - SIMPLE", "forme": "SIMPLE SUR", "contenu": A + " vs " + B + " = " + s, "pct": pct, "mise": mises[0], "exp": "Choix principal du cerveau."}, {"id": "coupon2", "nom": "COUPON 2 - PRUDENT - DOUBLE CHANCE", "forme": "DOUBLE CHANCE", "contenu": A + " vs " + B + " = 1X si SUR=V1, sinon 2X", "pct": max(15, 100-pct), "mise": mises[1], "exp": "Protection si match tourne."}, {"id": "coupon3", "nom": "COUPON 3 - OPPOSE", "forme": "SIMPLE OPPOSE", "contenu": A + " vs " + B + " = " + o, "pct": max(10, 100-pct-10), "mise": mises[2], "exp": "Oppose de SUR: " + o + "."}, {"id": "coupon4", "nom": "COUPON 4 - OVER / UNDER", "forme": "BUTS", "contenu": A + " vs " + B + " = Over 1.5 buts", "pct": 60, "mise": mises[3], "exp": "Si formes offensives, Over. Sinon prudent."}, {"id": "coupon5", "nom": "COUPON 5 - MT/FIN SECURISE", "forme": "MT-FIN SECURISE", "contenu": A + " vs " + B + " = " + s + " OU " + o, "pct": 55, "mise": mises[4], "exp": "Couverture SUR + OPPOSE."}, ], (s, o)

# ---------- FONCTION QUE MAIN.PY ATTEND - NE PAS RENOMMER ----------
def cerveau_controle_corps(A1, B1, A2=None, B2=None, callback=None, info_manuelle="", prompt_extra=None):
    A1_raw = A1.strip()
    B1_raw = B1.strip()
    A1 = A1_raw.title()
    B1 = B1_raw.title()
    m = charger_memoire()
    for eq in [A1, B1]:
        if eq not in m["equipes"]:
            m["equipes"][eq] = {"niveau": "INCONNU", "pays": "inconnu"}
    sauver_memoire(m)
    if callback:
        callback("Cerveau cherche " + A1 + " vs " + B1 + "...")
    ana = analyser_un_match(A1, B1)
    coupons, (s, o) = construire_coupons(A1, B1, ana)
    m = charger_memoire()
    m["derniers_coupons"] = coupons
    m["historique_coupons"].append({"matchs": A1 + " vs " + B1, "coupons": coupons, "heure": str(datetime.now()), "source": ana["source"]})
    sauver_memoire(m)
    def clean(v):
        v = str(v).strip()
        if not v or v.lower() in ["manquant", "manquant -", "none", "info manquante", "manquant."]:
            return "-"
        return v
    def get(champ):
        mm = re.search(champ + r"\s*:\s*([^|]+)", ana["rep70"])
        return clean(mm.group(1) if mm else "-")
    forme_a = get("FORME_A")
    forme_b = get("FORME_B")
    buteur_a = get("BUTEUR_A")
    buteur_b = get("BUTEUR_B")
    blesses_a = get("BLESSES_A")
    blesses_b = get("BLESSES_B")
    date_m = get("DATE")
    txt = ""
    for c in coupons:
        txt += "\n" + c["nom"] + "\nContenu: " + c["contenu"] + " | Mise: " + c["mise"] + " | Pct: " + str(c["pct"]) + "%\n"
    final = ("⚽ " + A1 + " vs " + B1 + "\n" + "📅 " + date_m + "\n" + "Source: " + ana["source"] + "\n\n" + "Forme " + A1 + ": " + forme_a + "\n" + "Forme " + B1 + ": " + forme_b + "\n" + "Buteur " + A1 + ": " + buteur_a + "\n" + "Buteur " + B1 + ": " + buteur_b + "\n" + "Absents " + A1 + ": " + blesses_a + "\n" + "Absents " + B1 + ": " + blesses_b + "\n" + "━━━━━━━━━━━━━━\n" + txt + "━━━━━━━━━━━━━━\n" + "5 coupons = 5 tickets, MEME match.\n" + "Choisis, clique ⚪ -> 🔵")
    return final, coupons
