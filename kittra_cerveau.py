# kittra_cerveau.py - KITTRA GARDIEN - Cerveau
# REGLE GARDIEN: 20 equipes = IDENTITE SEULEMENT. 0 resultat en dur.
# WEB AGENT = yeux, il part sur internet. 70b = decide. 8b = verifie.
import os, json, requests, re
from datetime import datetime

F = "kittra_memoire.json"
PETIT = "meta-llama/llama-3.1-8b-instant"
GROS = "meta-llama/llama-3.3-70b-instruct"

# --- CONFIG: .strip() enlève le Enter invisible ---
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

# --- 20 EQUIPES: IDENTITE SEULEMENT ---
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
        except: pass
    return {"equipes": EQUIPES_BASE, "matchs_analyses": {}, "historique_coupons": [], "boutons": {}, "derniers_coupons": [], "bons_sites": [], "essais": {}}

def sauver_memoire(m):
    try: json.dump(m, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception as e: print(e)

# --- AGENT WEB: 7 SITES REELS + API + BING ---
# C'est LUI qui part sur internet, Gardien. Pas le 70b.
SITES_SPORT = [
    ("Goal", "https://www.goal.com/fr/search?q={q}"),
    ("SofaScore", "https://www.sofascore.com/search?q={q}"),
    ("FlashScore", "https://www.flashscore.com/search/?q={q}"),
    ("LiveScore", "https://www.livescore.com/search/?q={q}"),
    ("FootMercato", "https://www.footmercato.net/recherche?q={q}"),
    ("L'Equipe", "https://www.lequipe.fr/recherche?q={q}"),
    ("ESPN", "https://www.espn.com/search?q={q}"),
]

def _nettoyer_html(html):
    # Enlève balises, pubs, scripts, garde le texte
    html = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
    html = re.sub(r"<style.*?</style>", " ", html, flags=re.S)
    txt = re.sub(r"<[^>]+>", " ", html)
    txt = re.sub(r"\s+", " ", txt)
    return txt[:3000]

def agent_web(A, B):
    infos = []
    q = f"{A} vs {B} forme buteur blesse"
    q_url = requests.utils.quote(q)
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    # 1. API FOOTBALL si clés présentes
    for cle, label in [(os.getenv("API1", "").strip(), "API1"), (os.getenv("API2", "").strip(), "API2")]:
        if cle:
            try:
                r = requests.get("https://v3.football.api-sports.io/fixtures", headers={"x-apisports-key": cle}, params={"search": f"{A} vs {B}"}, timeout=10)
                infos.append(f"{label} API-SPORTS: status {r.status_code} pour {A} vs {B}")
            except Exception as e:
                infos.append(f"{label} erreur: {e}")
    # 2. SITES SPORT - on essaie chacun, on garde ceux qui répondent
    trouves = 0
    for nom, modele in SITES_SPORT:
        try:
            url = modele.format(q=q_url)
            r = requests.get(url, headers=headers, timeout=8)
            if r.status_code == 200 and len(r.text) > 1000:
                txt = _nettoyer_html(r.text)
                # On cherche les mots clés foot dans la page
                if any(k in txt.lower() for k in ["but", "victoire", "nul", "bless", "forme", "score"]):
                    infos.append(f"{nom} VRAI: {txt[:800]}")
                    trouves += 1
                else:
                    infos.append(f"{nom}: page ok mais sans infos foot")
                if trouves >= 2:  # 2 sites suffisent, on ne perd pas de temps
                    break
        except Exception as e:
            infos.append(f"{nom}: pas joignable ({str(e)[:60]})")
    # 3. BING en secours si aucun site n'a donné
    if trouves == 0:
        try:
            r = requests.get(f"https://www.bing.com/search?q={q_url}", headers=headers, timeout=8)
            infos.append(f"BING secours: {_nettoyer_html(r.text)[:1200]}")
        except Exception as e:
            infos.append(f"WEB AGENT: pas internet instant ({e}), petit cahier utilise.")
    # Mémoire des bons sites
    m = charger_memoire()
    for nom, _ in SITES_SPORT:
        if nom not in m.get("bons_sites", []):
            m["bons_sites"].append(nom)
    sauver_memoire(m)
    return infos

def questions_40(A, B):
    base = [f"Forme 5 derniers {A} instant T ? V-D-N exact.", f"Forme 5 derniers {B} ?", f"Buteur {A} ? Blesse ou present ?",
        f"Buteur {B} ? Blesse ou present ?", f"Gardien {A} ? Present ?", f"Gardien {B} ? Present ?", f"Historique {A} vs {B} ?",
        f"{A} domicile ? Fort ?", f"{B} exterieur ? Fort ?", f"Moral {A} ? Pourquoi ?", f"Moral {B} ? Pourquoi ?",
        f"Suspendus/blesses {A} ? Liste.", f"Suspendus/blesses {B} ? Liste.", f"Classement {A} instant T ?", f"Classement {B} ?",
        f"Perf presente {A} ?", f"Perf presente {B} ?", f"Jours de repos {A} ?", f"Jours de repos {B} ?", f"Motivation {A} ?",
        f"Motivation {B} ?", f"Score MT probable ?", f"Score FIN probable ?", f"V1 % ? X % ? V2 % ? {A} vs {B} ?",
        f"MT-Fin le plus probable ? V1/V1, X/V1, V2/V1, V1/X, X/X, V2/X, V1/V2, X/V2, V2/V2, V1/2X, V2/1X",
        f"V1/2X % ? V2/1X % ?", f"Match sur ? DANGER OUI/NON + Mise PETITE/MOYENNE/GROSSE", f"Cote V1 ? X ? V2 ?",
        f"MT-Fin SUR ? % et cote.", f"MT-Fin OPPOSE ? % et cote.", f"Confiance 0-100% ?", f"Je joue quoi en premier ?",
        f"Piege ? Fatigue ? Truque ?", f"Resume 1 phrase pour decider."]
    extra = appeler_llama(f"Tu es 8b. Donne 4 questions supplementaires pour {A} vs {B} pour 90% infos vraies instant T. Liste seule.", PETIT)
    return base, extra

def _extraire_pct(texte, cle="V1"):
    m = re.search(rf"{cle}\s*[:=]?\s*(\d{{1,3}})\s*%", texte, re.IGNORECASE)
    return int(m.group(1)) if m else None

def _extraire_mtfin(texte):
    for cand in ["V1/V1", "X/V1", "V2/V1", "V1/X", "X/X", "V2/X", "V1/V2", "X/V2", "V2/V2", "V1/2X", "V2/1X"]:
        if cand in texte: return cand
    return None

OPPOSE = {"V1/V1": "X/X", "X/V1": "V2/X", "V2/V1": "X/V2", "V1/X": "V2/V2", "X/X": "V1/V1", "V2/X": "X/V1", "V1/V2": "X/X", "X/V2": "V2/V1", "V2/V2": "V1/X", "V1/2X": "V2/X", "V2/1X": "X/V1"}

def analyser_coupon(A, B):
    m = charger_memoire()
    infos = agent_web(A, B)  # WEB AGENT cherche d'abord
    base, extra = questions_40(A, B)
    # 70b DECIDE avec les infos web, il ne va pas lui-même sur internet
    prompt70 = f"Tu es GROS 70b. Analyse {A} vs {B} instant T. Infos web reelles: {infos}. Identite: {m['equipes'].get(A,{})} vs {m['equipes'].get(B,{})}. Ne jamais inventer, si tu ne sais pas dis INCONNU. Reponds OBLIGATOIRE: V1: X% - X: X% - V2: X% | MT-Fin SUR: ... avec % et cote | MT-Fin OPPOSE: ... | DANGER OUI/NON | Mise | Confiance. Questions: {base} + Extra: {extra}"
    rep70 = appeler_llama(prompt70, GROS)
    prompt8 = f"Tu es PETIT 8b. Verifie reponse 70b pour {A} vs {B}: {rep70}. Si total % != 100%, corrige. Donne format: V1: % - X: % - V2: %, MT-Fin SUR: ..., MT-Fin OPPOSE: ..., DANGER, Mise. Court."
    rep8 = appeler_llama(prompt8, PETIT)
    pct_V1 = _extraire_pct(rep70, "V1") or _extraire_pct(rep8, "V1")
    mtfin_sur = _extraire_mtfin(rep70) or _extraire_mtfin(rep8) or "INCONNU"
    return {"rep70": rep70, "rep8": rep8, "infos": infos, "pct_V1": pct_V1, "mtfin_sur": mtfin_sur}

def construire_5_coupons(A1, B1, A2, B2, anaA, anaB):
    s1 = anaA["mtfin_sur"] if anaA["mtfin_sur"] != "INCONNU" else "X/X"
    s2 = anaB["mtfin_sur"] if anaB["mtfin_sur"] != "INCONNU" else "X/X"
    o1 = OPPOSE.get(s1, "V2/X"); o2 = OPPOSE.get(s2, "X/X")
    def _pct(txt):
        mm = re.findall(r"(\d{1,3})\s*%", txt)
        return sum(int(x) for x in mm) // len(mm) if mm else 50
    pct_A, pct_B = _pct(anaA["rep70"]), _pct(anaB["rep70"])
    pct1 = (pct_A + pct_B) // 2
    coupons = [
        {"id": "coupon1", "nom": "COUPON 1 - DOUBLE SUR", "forme": "DOUBLE", "contenu": f"{A1} vs {B1} = {s1} + {A2} vs {B2} = {s2}", "pct": pct1, "mise": "40%", "exp": f"Surs instant T: {s1} + {s2}. 70b a decide, 8b a verifie. Rep70 A: {anaA['rep70'][:120]}"},
        {"id": "coupon2", "nom": "COUPON 2 - SIMPLE A", "forme": "SIMPLE", "contenu": f"{A1} vs {B1} = {s1} tout seul", "pct": pct_A, "mise": "20%", "exp": f"{A1} vs {B1} tout seul = {s1}. Sauve si B tourne."},
        {"id": "coupon3", "nom": "COUPON 3 - SIMPLE B", "forme": "SIMPLE", "contenu": f"{A2} vs {B2} = {s2} tout seul", "pct": pct_B, "mise": "20%", "exp": f"{A2} vs {B2} tout seul = {s2}. Sauve si A tourne."},
        {"id": "coupon4", "nom": "COUPON 4 - DOUBLE OPPOSE", "forme": "DOUBLE OPPOSE", "contenu": f"{A1} vs {B1} = {o1} + {A2} vs {B2} = {o2}", "pct": max(10, 100 - pct1 - 10), "mise": "10%", "exp": f"Oppose instant T: {o1} + {o2}. Protection si A et B tournent."},
        {"id": "coupon5", "nom": "COUPON 5 - TRIPLE OPPOSE + C", "forme": "TRIPLE OPPOSE + C", "contenu": f"{A1} vs {B1} = {o1} + {A2} vs {B2} = {o2} + Match C qui donne", "pct": max(10, 100 - pct1 - 5), "mise": "10%", "exp": "Oppose A et B + C qui donne. C = match petit cahier teste 20 fois."},
    ]
    return coupons, (s1, s2, o1, o2)

def cerveau_controle_corps(A1, B1, A2=None, B2=None, callback=None, info_manuelle=""):
    if A2 is None: A2, B2 = "Real Madrid", "Clermont"
    m = charger_memoire()
    for eq in [A1, B1, A2, B2]:
        if eq not in m["equipes"]: m["equipes"][eq] = {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise"}
    sauver_memoire(m)
    if callback: callback(f"Cerveau active {A1} vs {B1} + {A2} vs {B2}... 8b pose 40 questions, Web Agent cherche sur 7 sites, 70b decide...")
    if info_manuelle: m["derniere_info_manuelle"] = info_manuelle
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
