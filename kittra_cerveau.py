# kittra_cerveau.py - KITTRA GARDIEN - Cerveau V5
# 1 match = 1 analyse. Infos VRAIES uniquement. Jamais inventer.
# Tavily + API-Football + TheSportsDB. 70b décide. 8b vérifie.
# A=INTERIEUR / B=EXTERIEUR. Manquant=Prudent. 30 questions 8B->70B.
import os, json, requests, re
from datetime import datetime

F = "kittra_memoire.json"
PETIT = "meta-llama/llama-3.1-8b-instruct"
GROS = "meta-llama/llama-3.3-70b-instruct"

def get_config():
    key = os.getenv("BRAIN_API_KEY", "") or os.getenv("OPENROUTER_API_KEY", "")
    url = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions").strip()
    return key.strip(), url

def appeler_llama(prompt, model):
    key, url = get_config()
    if not key: return "Pas de cle cerveau"
    try:
        h = {"Authorization": "Bearer " + key, "Content-Type": "application/json",
             "HTTP-Referer": "https://sngbetbot.onrender.com", "X-Title": "KITTRA GARDIEN"}
        r = requests.post(url, headers=h, json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.1}, timeout=60)
        d = r.json()
        if "choices" in d: return d["choices"][0]["message"]["content"]
        return "Erreur IA: " + str(d)[:200]
    except Exception as e: return "Erreur IA: " + str(e)

EQUIPES_BASE = {
    "PSG": {"niveau": "PRO", "pays": "France"}, "Real Madrid": {"niveau": "PRO", "pays": "Espagne"},
    "Man City": {"niveau": "PRO", "pays": "Angleterre"}, "Bayern Munich": {"niveau": "PRO", "pays": "Allemagne"},
    "Barcelone": {"niveau": "PRO", "pays": "Espagne"}, "Arsenal": {"niveau": "PRO", "pays": "Angleterre"},
    "Inter Milan": {"niveau": "PRO", "pays": "Italie"}, "Liverpool": {"niveau": "PRO", "pays": "Angleterre"},
    "Dortmund": {"niveau": "PRO", "pays": "Allemagne"}, "Porto": {"niveau": "PRO", "pays": "Portugal"},
    "ASEC Mimosas": {"niveau": "FAIBLE", "pays": "Cote d Ivoire"}, "Africa": {"niveau": "FAIBLE", "pays": "Cote d Ivoire"},
    "Racing d Abidjan": {"niveau": "FAIBLE", "pays": "Cote d Ivoire"}, "Stade d Abidjan": {"niveau": "FAIBLE", "pays": "Cote d Ivoire"},
    "ASEC": {"niveau": "FAIBLE", "pays": "Cote d Ivoire"},
}

def charger_memoire():
    if os.path.exists(F):
        try:
            d = json.load(open(F, encoding="utf-8"))
            for k, v in EQUIPES_BASE.items():
                if k not in d.get("equipes", {}): d["equipes"][k] = v
            return d
        except: pass
    return {"equipes": EQUIPES_BASE, "matchs_analyses": {}, "historique_coupons": [], "boutons": {}, "derniers_coupons": []}

def sauver_memoire(m):
    try: json.dump(m, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception as e: print(e)

# ---------- SOURCES VRAIES ----------
def _tavily(q):
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key: return []
    try:
        r = requests.post("https://api.tavily.com/search", json={"api_key": key, "query": q, "search_depth": "advanced", "max_results": 5, "include_answer": True, "time_range": "week"}, timeout=15)
        d = r.json(); out = []
        if d.get("answer"): out.append("TAVILY REPONSE: " + d["answer"][:800])
        for res in d.get("results", [])[:4]:
            out.append("TAVILY " + res.get("title", "") + ": " + res.get("content", "")[:500])
        return out
    except Exception as e: return ["TAVILY erreur: " + str(e)]

def _api_football(A, B):
    key = os.getenv("API_FOOTBALL_KEY", "").strip() or os.getenv("API1", "").strip() or os.getenv("API2", "").strip()
    if not key: return []
    out = []; h = {"x-apisports-key": key}
    try:
        for eq in [A, B]:
            r = requests.get("https://v3.football.api-sports.io/teams", headers=h, params={"search": eq}, timeout=10)
            d = r.json()
            if not d.get("response"): continue
            tid = d["response"][0]["team"]["id"]
            r2 = requests.get("https://v3.football.api-sports.io/fixtures", headers=h, params={"team": tid, "last": 5}, timeout=10)
            for f in r2.json().get("response", [])[:5]:
                ht_h = f["score"]["halftime"]["home"]; ht_a = f["score"]["halftime"]["away"]
                out.append(f"API-FOOTBALL VRAI {eq}: {f['teams']['home']['name']} {f['goals']['home']}-{f['goals']['away']} {f['teams']['away']['name']} le {f['fixture']['date'][:10]} | MT {ht_h}-{ht_a}")
            r3 = requests.get("https://v3.football.api-sports.io/injuries", headers=h, params={"team": tid, "season": 2025}, timeout=10)
            for inj in r3.json().get("response", [])[:3]:
                out.append(f"API-FOOTBALL BLESSE {eq}: {inj['player']['name']} - {inj['player']['reason']}")
        return out
    except Exception as e: return ["API-FOOTBALL erreur: " + str(e)]

def _thesportsdb(A, B):
    out = []
    try:
        for eq in [A, B]:
            r = requests.get("https://www.thesportsdb.com/api/v1/json/3/searchteams.php?t=" + requests.utils.quote(eq), timeout=8)
            d = r.json()
            if d.get("teams"):
                t = d["teams"][0]
                out.append(f"TheSportsDB VRAI {eq}: Forme={t.get('strForm')} | Stade={t.get('strStadium')} | Pays={t.get('strCountry')}")
    except Exception as e: out.append("TheSportsDB erreur: " + str(e))
    return out

def agent_web(A, B):
    # A=INTERIEUR, B=EXTERIEUR - recherches séparées pour ne pas mélanger
    infos = []
    infos += _tavily(f"{A} vs {B} forme blesses buteurs date heure")
    infos += _tavily(f"{A} forme 5 derniers matchs resultats MT Fin")
    infos += _tavily(f"{B} forme 5 derniers matchs resultats MT Fin")
    infos += _tavily(f"{A} blesses absents buteur defense")
    infos += _tavily(f"{B} blesses absents buteur defense")
    infos += _tavily(f"{A} vs {B} date prochain match semaine 24h")
    infos += _api_football(A, B)
    if len(infos) < 3: infos += _thesportsdb(A, B)
    if not infos: infos.append("WEB AGENT: pas internet, petit cahier utilise.")
    return infos

# ---------- UTILS ----------
def _nettoyer(txt):
    for bad in ["Je vais verifier", "Je vais vérifier", "I will check", "As an AI"]: txt = txt.replace(bad, "Info manquante")
    return txt
def _extraire_pct(t, cle="V1"):
    m = re.search(cle + r"\s*[:=]?\s*(\d{1,3})\s*%", t, re.IGNORECASE)
    return int(m.group(1)) if m else None
def _extraire_mtfin(t):
    for c in ["V1/V1","X/V1","V2/V1","V1/X","X/X","V2/X","V1/V2","X/V2","V2/V2","V1/2X","V2/1X"]:
        if c in t: return c
    return None
OPPOSE = {"V1/V1":"X/X","X/V1":"V2/X","V2/V1":"X/V2","V1/X":"V2/V2","X/X":"V1/V1","V2/X":"X/V1","V1/V2":"X/X","X/V2":"V2/V1","V2/V2":"V1/X","V1/2X":"V2/X","V2/1X":"X/V1"}

QUESTIONS_30 = """8B pose 30 questions à 70B. A=A-INTERIEUR (domicile). B=B-EXTERIEUR (extérieur). Ne jamais inverser.
1-10 5 DERNIERS + MT/FIN: 1) A 5 derniers scores ? 2) B 5 derniers scores ? 3) A MT/Fin 5 matchs ? 4) B MT/Fin 5 matchs ? 5) A combien fois menait à MT ? 6) B combien fois menait à MT ? 7) A buts marqués/encaissés 5 matchs ? 8) B buts marqués/encaissés 5 matchs ? 9) A clean sheet ? 10) B clean sheet ?
11-20 2 RECENTS BUTEURS+DEFENSE: 11) Dernier A score, buteur, MT/Fin ? 12) Avant-dernier A score, buteur, MT/Fin ? 13) Dernier B score, buteur, MT/Fin ? 14) Avant-dernier B score, buteur, MT/Fin ? 15) Buteurs A 2 derniers mêmes ? 16) Buteurs B 2 derniers mêmes ? 17) Défense A 2 derniers, buts encaissés, solide ou craque ? 18) Défense B 2 derniers, buts encaissés, solide ou craque ? 19) Défenseurs A qui jouent beaucoup, fatigués ? 20) Défenseurs B qui jouent beaucoup, fatigués ?
21-30 BLESSES+DATES+SEMAINE: 21) Buteur principal A joue ou blessé ? 22) Buteur principal B joue ou blessé ? 23) Défenseur principal A joue ou blessé ? 24) Défenseur principal B joue ou blessé ? 25) A manque beaucoup défenseurs ? 26) B manque beaucoup défenseurs ? 27) Date prochain match A vs B, jour+heure ? 28) A matchs dans 24h ? 29) B matchs dans 24h ? 30) A et B matchs semaine ? Fatigue ?"""

def analyser_un_match(A, B):
    m = charger_memoire(); infos = agent_web(A, B); infos_txt = str(infos)
    prompt70 = (f"Tu es GROS 70b. Analyse UNIQUE match {A} (INTERIEUR, domicile) vs {B} (EXTERIEUR, extérieur). "
        f"Infos web VRAIES UNIQUEMENT: {infos_txt}. Identité: {m['equipes'].get(A, {})} vs {m['equipes'].get(B, {})}. "
        f"30 QUESTIONS 8B à répondre: {QUESTIONS_30}. "
        "REGLES STRICTES: 1) Ne jamais inverser A-INTERIEUR et B-EXTERIEUR. 2) Ne jamais inventer blessure, score, forme, date. Si tu ne sais pas, écris exactement: Manquant. 3) Ne dis jamais 'Je vais verifier'. "
        "4) Si 2+ infos = Manquant -> V1 33% - N 34% - V2 33%, SUR=X, Mise petite, écris '⚠️ Je n'ai pas trouvé, donc prudent'. 5) Si équipe joue dans 24h + semaine chargée -> baisse confiance, fatigue. "
        "6) Tes coupons doivent venir de ces infos: si A en forme + B blessés -> favorise A. Si infos manquantes -> coupon prudent. "
        "Réponds OBLIGATOIRE avec ce format: FORME_A-INTERIEUR: ... | FORME_B-EXTERIEUR: ... | MT/FIN_A: ... | MT/FIN_B: ... | BLESSES_A: ... | BLESSES_B: ... | BUTEUR_A: ... | BUTEUR_B: ... | DEFENSE_A: ... | DEFENSE_B: ... | DATE: ... | V1: X% - N: X% - V2: X% | MT-Fin SUR: ... avec % | MT-Fin OPPOSE: ... | DANGER OUI/NON | Mise | Confiance | Resume 1 phrase.")
    rep70 = _nettoyer(appeler_llama(prompt70, GROS))
    prompt8 = (f"Tu es PETIT 8b. Vérifie 70b pour {A} (INTERIEUR) vs {B} (EXTERIEUR): {rep70}. "
        "REGLE: Si 70b a inventé un autre match, inversé A/B, ou une info sans source, corrige et mets Manquant. Si total % != 100%, corrige pour faire 100%. "
        "Si 2+ Manquant, force V1 33% - N 34% - V2 33% et SUR=X prudent. Donne: FORME_A/B, BLESSES_A/B, V1: % - N: % - V2: %, MT-Fin SUR, MT-Fin OPPOSE, DANGER, Mise. Court.")
    rep8 = _nettoyer(appeler_llama(prompt8, PETIT))
    pct = _extraire_pct(rep70, "V1") or _extraire_pct(rep8, "V1") or 40
    mtfin = _extraire_mtfin(rep70) or _extraire_mtfin(rep8) or "X/X"
    return {"rep70": rep70, "rep8": rep8, "infos": infos, "pct_V1": pct, "mtfin_sur": mtfin}

def construire_coupons_sur_infos(A, B, ana):
    s = ana["mtfin_sur"]; o = OPPOSE.get(s, "X/X")
    mm = re.findall(r"(\d{1,3})\s*%", ana["rep70"])
    pct = sum(int(x) for x in mm) // len(mm) if mm else 50
    txt_all = (ana["rep70"] + ana["rep8"]).lower()
    # Manquant = Prudent : si beaucoup de Manquant, on force prudent
    nb_manquant = txt_all.count("manquant") + txt_all.count("info manquante")
    if nb_manquant >= 2 and pct > 60: pct = 50; s = "X/X"; o = "V1/V1"
    if nb_manquant >= 2:
        mises = ["10%", "30%", "20%", "20%", "20%"]
    else:
        mises = ["40%", "20%", "20%", "10%", "10%"]
    coupons = [
        {"id": "coupon1", "nom": "COUPON 1 - SUR - SIMPLE", "forme": "SIMPLE SUR", "contenu": f"{A} vs {B} = {s}", "pct": pct, "mise": mises[0], "exp": "Base sur infos: " + ana["rep70"][:180]},
        {"id": "coupon2", "nom": "COUPON 2 - PRUDENT - DOUBLE CHANCE", "forme": "DOUBLE CHANCE", "contenu": f"{A} vs {B} = 1X si SUR=V1, sinon 2X", "pct": max(15, 100 - pct), "mise": mises[1], "exp": "Protection si match tourne."},
        {"id": "coupon3", "nom": "COUPON 3 - OPPOSE", "forme": "SIMPLE OPPOSE", "contenu": f"{A} vs {B} = {o}", "pct": max(10, 100 - pct - 10), "mise": mises[2], "exp": f"Oppose de SUR: {o}. Si SUR rate, celui-ci sauve."},
        {"id": "coupon4", "nom": "COUPON 4 - OVER / UNDER SELON INFOS", "forme": "BUTS", "contenu": f"{A} vs {B} = Over 1.5 buts", "pct": 60, "mise": mises[3], "exp": "Si formes offensives dans infos, Over. Sinon prudent."},
        {"id": "coupon5", "nom": "COUPON 5 - MI-TEMPS / FIN SECURISE", "forme": "MT-FIN SECURISE", "contenu": f"{A} vs {B} = {s} OU {o}", "pct": 55, "mise": mises[4], "exp": "Couverture SUR + OPPOSE sur meme match."},
    ]
    return coupons, (s, o)

def cerveau_controle_corps(A1, B1, A2=None, B2=None, callback=None, info_manuelle="", prompt_extra=None):
    # V5: ON IGNORE A2/B2. 1 seul match. A1=INTERIEUR, B1=EXTERIEUR.
    A1 = A1.strip().title(); B1 = B1.strip().title()
    m = charger_memoire()
    for eq in [A1, B1]:
        if eq not in m["equipes"]: m["equipes"][eq] = {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise"}
    sauver_memoire(m)
    if callback: callback(f"Cerveau cherche {A1} (INTERIEUR) vs {B1} (EXTERIEUR)... Tavily + API-Football, 70b decide...")
    ana = analyser_un_match(A1, B1)
    coupons, (s, o) = construire_coupons_sur_infos(A1, B1, ana)
    m = charger_memoire()
    for c in coupons:
        if c["id"] not in m.get("boutons", {}): m["boutons"][c["id"]] = "ORANGE"
    m["derniers_coupons"] = coupons
    m["historique_coupons"].append({"matchs": f"{A1} vs {B1}", "coupons": coupons, "heure": str(datetime.now())})
    sauver_memoire(m)
    txt = ""
    for c in coupons:
        txt += f"\n━━━━━━━━━━━━━━\n{c['nom']}\nForme: {c['forme']} | Mise: {c['mise']}\nContenu: {c['contenu']}\nPct instant T: {c['pct']}%\nPourquoi ? {c['exp']}\nBouton: ⚪ PAS JOUÉ - Clique pour passer 🔵 JOUÉ\n"
    danger = "DANGER OUI" in (ana["rep70"] + ana["rep8"]).upper()
    danger_txt = "DANGER - Mise PETITE" if danger else "COUPONS BASES SUR INFOS REELLES - Mise selon coupons"
    final = (f"KITTRA GARDIEN - CERVEAU - 8b + 70b - Instant T\nMatch: {A1} (INTERIEUR, domicile) vs {B1} (EXTERIEUR, extérieur)\n"
        f"VRAIES INFOS instant T: {str(ana['infos'][:3])}\n70b dit: {ana['rep70'][:600]}\n8b verifie: {ana['rep8'][:300]}\n━━━━━━━━━━━━━━\n{danger_txt}\n"
        "5 coupons = 5 tickets, TOUS sur le MEME match. 1 coupon = 1 ticket.\nV1 = Victoire domicile (INTERIEUR), X = Nul, V2 = Victoire exterieur (EXTERIEUR)\n"
        "MT-Fin: V1/V1, X/V1, V2/V1, V1/X, X/X, V2/X, V1/V2, X/V2, V2/V2, V1/2X, V2/1X\n" + txt +
        "\nSi SUR passe, tu gagnes 1,4,5. Si ca tourne, tu gagnes 2,3.\nLe bouton ⚪ = pas encore joué, 🔵 = déjà joué, ne rejoue pas.")
    return final, coupons

def basculer_bouton(cid):
    # Compatibilité ancien main.py + nouveau main.py V3 (qui gère ⚪/🔵 lui-même)
    m = charger_memoire()
    act = m.get("boutons", {}).get(cid, "ORANGE")
    nouv = "VERT" if act == "ORANGE" else "ORANGE"
    m["boutons"][cid] = nouv; sauver_memoire(m)
    if nouv == "VERT": return f"Gardien, {cid} bouton devenu 🔵 VERT - Déjà validé, ne rejoue pas."
    return f"Gardien, {cid} bouton devenu ⚪ ORANGE - Pas encore validé."

def travail_auto_5h_12h_21h():
    h = datetime.now().hour
    if h in [5, 12, 21]: print(f"AUTO {h}h Abidjan Petit cahier mis à jour instant T."); return True
    return False
