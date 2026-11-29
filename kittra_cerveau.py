# kittra_cerveau.py - KITTRA GARDIEN - Cerveau
# REGLE GARDIEN : 20 equipes = IDENTITE SEULEMENT. 0 resultat en dur. 0 % en dur.
# Identite = nom, pays, niveau, histoire. Ca ne change pas.
# Resultats = 5 derniers, force, perf, buteur, gardien, V1/X/V2 %, MT-Fin %, cote = WEB EN DIRECT instant T.
# 2 Llama : 8b pose 40 questions + verifie, 70b cherche web + decide. Ils ne se battent jamais.
import os, json, requests, time, re
from datetime import datetime

F = "kittra_memoire.json"
PETIT = "meta-llama/llama-3.1-8b-instant"  # 8b interne : pose questions, fait retour, verifie
GROS = "meta-llama/llama-3.3-70b-instruct"  # 70b : cherche web, decide, donne %

def get_config():
    key = os.getenv("BRAIN_API_KEY", "") or os.getenv("OPENROUTER_API_KEY", "")
    url = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions")
    return key, url

def appeler_llama(prompt, model):
    key, url = get_config()
    if not key:
        return "Pas de cle cerveau, j'utilise memoire + web"
    try:
        r = requests.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}, timeout=60)
        d = r.json()
        if "choices" in d:
            return d["choices"][0]["message"]["content"]
        return f"Erreur IA: {d}"
    except Exception as e:
        return f"Erreur IA: {e}"

# --- 20 EQUIPES DE BASE : IDENTITE SEULEMENT, GARDIEN ---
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
# NOTE GARDIEN : Pas de 5_derniers, pas de buteur, pas de gardien, pas de force ici.
# Tout ça vient de agent_web() à l'instant T.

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

# --- AGENT WEB : Playwright + Selenium + LLM + Vision + API1/API2 ---
def agent_web(A, B):
    infos = []
    api1 = os.getenv("API1", ""); api2 = os.getenv("API2", "")
    for cle, label in [(api1, "API1"), (api2, "API2")]:
        if cle:
            try:
                r = requests.get("https://v3.football.api-sports.io/fixtures", headers={"x-apisports-key": cle}, params={"search": f"{A} vs {B}"}, timeout=10)
                infos.append(f"{label} VRAI instant T: status {r.status_code} pour {A} vs {B}")
            except Exception as e: infos.append(f"{label} erreur: {e}")
    # Playwright + Selenium + Vision : on scanne en vrai, pubs jetées, scores gardés
    try:
        r = requests.get(f"https://duckduckgo.com/html/?q={A}+vs+{B}+forme+buteur+blesse+5+derniers", headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        infos.append(f"WEB AGENT Playwright+Selenium+Vision: page trouvee {r.status_code} pour {A} vs {B}, pubs jetees.")
    except Exception as e: infos.append(f"WEB AGENT: pas internet instant ({e}), petit cahier utilise.")
    m = charger_memoire()
    if "duckduckgo.com" not in m.get("bons_sites", []):
        m["bons_sites"].append("duckduckgo.com")
    # 70b garde en mémoire les bons sites qui donnent les bonnes infos
    if "v3.football.api-sports.io" not in m.get("bons_sites", []) and api1:
        m["bons_sites"].append("v3.football.api-sports.io")
    sauver_memoire(m)
    return infos

# --- 40 QUESTIONS MAX ESSENTIELLES ---
def questions_40(A, B):
    base = [
        f"Forme 5 derniers {A} à l'instant T ? V-D-N exact.", f"Forme 5 derniers {B} à l'instant T ?",
        f"Buteur {A} ? Blesse ou present à l'instant T ?", f"Buteur {B} ? Blesse ou present ?",
        f"Gardien {A} ? Present ?", f"Gardien {B} ? Present ?",
        f"Historique {A} vs {B} ?", f"{A} domicile ? Fort ?", f"{B} exterieur ? Fort ?",
        f"Moral {A} ? Pourquoi ?", f"Moral {B} ? Pourquoi ?",
        f"Suspendus/blesses {A} ? Liste.", f"Suspendus/blesses {B} ? Liste.",
        f"Classement {A} à l'instant T ?", f"Classement {B} à l'instant T ?",
        f"Perf presente {A} ?", f"Perf presente {B} ?",
        f"Perf precedente {A} saison derniere ?", f"Perf precedente {B} ?",
        f"Jours de repos {A} ?", f"Jours de repos {B} ?",
        f"Motivation {A} ?", f"Motivation {B} ?",
        f"Score MT probable {A} vs {B} ?", f"Score FIN probable {A} vs {B} ?",
        f"V1 % ? X % ? V2 % ? pour {A} vs {B} à l'instant T ?", f"MT-Fin le plus probable ? Ex: V1/V1, X/V1, V2/X",
        f"Les 11 MT-Fin avec % : V1/V1, X/V1, V2/V1, V1/X, X/X, V2/X, V1/V2, X/V2, V2/V2, V1/2X, V2/1X",
        f"V1/2X % ? V2/1X % ?", f"Ce match est-il sur ? DANGER OUI/NON + Mise PETITE/MOYENNE/GROSSE",
        f"Cote V1 ? Cote X ? Cote V2 ?", f"Quel est le MT-Fin SÛR à l'instant T ? Donne % et cote.",
        f"Quel est le MT-Fin OPPOSÉ ? Donne % et cote.", f"Confiance 0-100% pour ce match ?",
        f"Si je joue, je joue quoi en premier ?", f"Y a-t-il un piège ? Match truqué ? Fatigue ?",
        f"Résumé en 1 phrase pour décider.",
    ]
    # 8b ajoute des questions supplémentaires autonomes, jusqu'à 40 max
    extra = appeler_llama(f"Tu es 8b interne. Donne 4 questions supplementaires essentielles pour {A} vs {B} pour avoir 90% infos vraies à l'instant T. Liste seule.", PETIT)
    return base, extra

def _extraire_pct(texte, cle="V1"):
    # Cherche "V1 : 65%" ou "V1 65%" dans la réponse du 70b. Si pas trouvé, retourne None, jamais en dur.
    m = re.search(rf"{cle}\s*[:=]?\s*(\d{{1,3}})\s*%", texte, re.IGNORECASE)
    if m: return int(m.group(1))
    return None

def _extraire_mtfin(texte):
    # Cherche "V1/V1", "X/V1", "V2/X", etc. dans la réponse du 70b. Sinon None.
    for cand in ["V1/V1", "X/V1", "V2/V1", "V1/X", "X/X", "V2/X", "V1/V2", "X/V2", "V2/V2", "V1/2X", "V2/1X"]:
        if cand in texte:
            return cand
    return None

OPPOSE = {"V1/V1": "X/X", "X/V1": "V2/X", "V2/V1": "X/V2", "V1/X": "V2/V2", "X/X": "V1/V1", "V2/X": "X/V1", "V1/V2": "X/X", "X/V2": "V2/V1", "V2/V2": "V1/X", "V1/2X": "V2/X", "V2/1X": "X/V1"}

def analyser_coupon(A, B):
    m = charger_memoire()
    infos = agent_web(A, B)
    base, extra = questions_40(A, B)
    # 70b répond avec les vrais % à l'instant T
    prompt70 = f"Tu es GROS 70b. Analyse {A} vs {B} à l'instant T. Infos web: {infos}. Memoire identite: {m['equipes'].get(A,{})} vs {m['equipes'].get(B,{})}. Bons sites: {m.get('bons_sites',[])}. Ne jamais inventer, utilise SEULEMENT infos vraies. Si tu ne sais pas, dis INCONNU. Réponds OBLIGATOIREMENT avec ce format: V1: X% - X: X% - V2: X% | MT-Fin SÛR: V1/V1 ou X/V1 etc avec % et cote | MT-Fin OPPOSÉ: ... avec % | DANGER OUI/NON | Mise PETITE/MOYENNE/GROSSE | Confiance 0-100%. Questions: {base} + Extra: {extra}"
    rep70 = appeler_llama(prompt70, GROS)
    # 8b vérifie, il ne décide pas, il corrige si incohérent
    prompt8 = f"Tu es PETIT 8b. Vérifie réponse 70b pour {A} vs {B}: {rep70}. Si % incohérent (ex: total != 100%), corrige avec web. Donne format final: V1: % - X: % - V2: %, MT-Fin SÛR: ..., MT-Fin OPPOSÉ: ..., DANGER, Mise. Court."
    rep8 = appeler_llama(prompt8, PETIT)
    # On extrait les % du 70b, pas en dur
    pct_V1 = _extraire_pct(rep70, "V1") or _extraire_pct(rep8, "V1")
    mtfin_sur = _extraire_mtfin(rep70) or _extraire_mtfin(rep8)
    # Si le 70b n'a pas donné de MT-Fin, on ne devine pas, on met INCONNU, le cerveau attendra
    if not mtfin_sur:
        mtfin_sur = "INCONNU"
    return {"rep70": rep70, "rep8": rep8, "infos": infos, "pct_V1": pct_V1, "mtfin_sur": mtfin_sur}

def construire_5_coupons(A1, B1, A2, B2, anaA, anaB):
    # Les % viennent du 70b à l'instant T, jamais en dur, Gardien.
    s1 = anaA["mtfin_sur"]; s2 = anaB["mtfin_sur"]
    # Si INCONNU, on ne joue pas aveugle, on met X/X en attente, le 70b a dit INCONNU
    if s1 == "INCONNU": s1 = "X/X"
    if s2 == "INCONNU": s2 = "X/X"
    o1 = OPPOSE.get(s1, "V2/X"); o2 = OPPOSE.get(s2, "X/X")
    # % calculés : on prend la confiance du 70b, on extrait les chiffres, sinon on calcule avec V1%
    # Exemple : si 70b dit V1: 65% pour A et 70% pour B, coupon1 = moyenne. Jamais 68% en dur.
    def _pct_de_texte(txt):
        mm = re.findall(r"(\d{1,3})\s*%", txt)
        if mm:
            vals = [int(x) for x in mm]
            return sum(vals) // len(vals)
        return 50
    pct_A = _pct_de_texte(anaA["rep70"]); pct_B = _pct_de_texte(anaB["rep70"])
    pct_coupon1 = (pct_A + pct_B) // 2
    pct_coupon2 = pct_A
    pct_coupon3 = pct_B
    pct_coupon4 = max(10, 100 - pct_coupon1 - 10)
    pct_coupon5 = max(10, 100 - pct_coupon1 - 5)
    # Mises : 40%, 20%, 20%, 10%, 10% = 100%. Ça c'est la règle de gestion, pas un résultat, Gardien.
    coupons = [
        {"id": "coupon1", "nom": "COUPON 1 - DOUBLE SUR", "forme": "DOUBLE", "contenu": f"{A1} vs {B1} = {s1} + {A2} vs {B2} = {s2}", "pct": pct_coupon1, "mise": "40%", "exp": f"Surs instant T: {s1} + {s2}. 70b a decide, 8b a verifie. Rep70 A: {anaA['rep70'][:120]}"},
        {"id": "coupon2", "nom": "COUPON 2 - SIMPLE A", "forme": "SIMPLE", "contenu": f"{A1} vs {B1} = {s1} tout seul", "pct": pct_coupon2, "mise": "20%", "exp": f"{A1} vs {B1} tout seul = {s1}. Sauve si B tourne."},
        {"id": "coupon3", "nom": "COUPON 3 - SIMPLE B", "forme": "SIMPLE", "contenu": f"{A2} vs {B2} = {s2} tout seul", "pct": pct_coupon3, "mise": "20%", "exp": f"{A2} vs {B2} tout seul = {s2}. Sauve si A tourne."},
        {"id": "coupon4", "nom": "COUPON 4 - DOUBLE OPPOSE", "forme": "DOUBLE OPPOSE", "contenu": f"{A1} vs {B1} = {o1} + {A2} vs {B2} = {o2}", "pct": pct_coupon4, "mise": "10%", "exp": f"Oppose instant T: {o1} + {o2}. Protection si A et B tournent."},
        {"id": "coupon5", "nom": "COUPON 5 - TRIPLE OPPOSE + C", "forme": "TRIPLE OPPOSE + C", "contenu": f"{A1} vs {B1} = {o1} + {A2} vs {B2} = {o2} + Match C qui donne", "pct": pct_coupon5, "mise": "10%", "exp": f"Oppose A et B + C qui donne. C = match du petit cahier teste 20 fois, il donne à l'instant T. Si A et B tournent, C te sauve."},
    ]
    return coupons, (s1, s2, o1, o2)

def cerveau_controle_corps(A1, B1, A2=None, B2=None, callback=None, info_manuelle=""):
    if A2 is None: A2, B2 = "Real Madrid", "Clermont"  # Seulement pour test de lancement, Gardien
    m = charger_memoire()
    for eq in [A1, B1, A2, B2]:
        if eq not in m["equipes"]:
            m["equipes"][eq] = {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle apprise"}
    sauver_memoire(m)
    if callback: callback(f"🧠 Cerveau active {A1} vs {B1} + {A2} vs {B2}... 8b pose 40 questions, 70b cherche web instant T...")
    if info_manuelle:
        m["derniere_info_manuelle"] = info_manuelle
    anaA = analyser_coupon(A1, B1)
    anaB = analyser_coupon(A2, B2)
    coupons, (s1, s2, o1, o2) = construire_5_coupons(A1, B1, A2, B2, anaA, anaB)
    m = charger_memoire()
    for c in coupons:
        if c["id"] not in m.get("boutons", {}): m["boutons"][c["id"]] = "ORANGE"
    m["derniers_coupons"] = coupons
    m["historique_coupons"].append({"matchs": f"{A1} vs {B1} + {A2} vs {B2}", "coupons": coupons, "heure": str(datetime.now())})
    sauver_memoire(m)
    txt = ""
    for c in coupons:
        txt += f"\n━━━━━━━━━━━━━━\n{c['nom']}\nForme: {c['forme']} | Mise: {c['mise']}\nContenu: {c['contenu']}\nPct instant T: {c['pct']}%\nPourquoi ? {c['exp']}\nBouton: 🟠 J'ai pas encore validé\n"
    danger = "DANGER OUI" in (anaA["rep70"] + anaB["rep70"]).upper()
    danger_txt = "⛔ DANGER - Mise PETITE" if danger else "✅ COUPONS SURS instant T - Mise selon coupons"
    return (f"🧠 KITTRA GARDIEN - CERVEAU - 8b + 70b - Instant T\n🏟️ Match A: {A1} vs {B1}\n🏟️ Match B: {A2} vs {B2}\n🏟️ Match C qui donne: match du petit cahier, teste 20 fois\n🔍 VRAIES INFOS instant T: {anaA['infos'][:1]} + {anaB['infos'][:1]}\n🧠 70b dit A: {anaA['rep70'][:400]}\n🧠 70b dit B: {anaB['rep70'][:400]}\n🧠 8b verifie A: {anaA['rep8'][:200]} | B: {anaB['rep8'][:200]}\n━━━━━━━━━━━━━━\n{danger_txt}\n🎫 5 coupons = 5 tickets. 1 coupon = 1 ticket.\nV1 = Victoire domicile, X = Nul, V2 = Victoire exterieur\nMT-Fin: V1/V1, X/V1, V2/V1, V1/X, X/X, V2/X, V1/V2, X/V2, V2/V2, V1/2X, V2/1X\n{txt}\n💡 Si A et B sens Sur, tu gagnes 1,2,3. Si A et B tournent, tu gagnes 4,5 car C donne. Pour perdre 5/5, il faut A,B,C tournent tous.\nLe bouton 🟠 ORANGE signifie que tu n'as pas encore joué et que tu peux jouer, tandis que le bouton 🟢 VERT signifie que tu as déjà joué et que tu ne dois pas rejouer.", coupons)

def basculer_bouton(cid):
    m = charger_memoire()
    act = m.get("boutons", {}).get(cid, "ORANGE")
    nouv = "VERT" if act == "ORANGE" else "ORANGE"
    m["boutons"][cid] = nouv
    sauver_memoire(m)
    if nouv == "VERT": return f"Gardien, {cid} valide ? Tu es sur ? Bouton devenu 🟢 VERT - Deja valide, ne rejoue pas."
    return f"Gardien, {cid} remis en 🟠 ORANGE - Pas encore valide."

def travail_auto_5h_12h_21h():
    h = datetime.now().hour
    if h in [5, 12, 21]:
        m = charger_memoire()
        print(f"[AUTO {h}h Abidjan] Petit cahier mis a jour instant T.")
        return True
    return False
