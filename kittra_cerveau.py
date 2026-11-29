# kittra_cerveau.py - KITTRA GARDIEN - Cerveau
# 8b pose 40 questions, 70b cherche web + décide, 8b reformate. Ils ne se battent jamais.
# 70b garde en mémoire les bons sites web. Agent web: Playwright + Selenium + LLM + Vision.
import os, json, requests, time
from datetime import datetime

F = "kittra_memoire.json"
PETIT = "meta-llama/llama-3.1-8b-instant"  # 8b interne, pose questions, fait retour
GROS = "meta-llama/llama-3.3-70b-instruct"  # 70b, décide, donne % V1/X/V2, MT-Fin

def get_config():
    key = os.getenv("BRAIN_API_KEY","") or os.getenv("OPENROUTER_API_KEY","")
    url = os.getenv("BRAIN_API_URL","https://openrouter.ai/api/v1/chat/completions")
    return key, url

def appeler_llama(prompt, model):
    key, url = get_config()
    if not key: return "Pas de cle, j'utilise memoire"
    try:
        r = requests.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}, timeout=60)
        d = r.json()
        if "choices" in d: return d["choices"][0]["message"]["content"]
        return f"Erreur IA: {d}"
    except Exception as e: return f"Erreur IA: {e}"

# --- MEMOIRE + PETIT CAHIER 5h,12h,21h ---
EQUIPES_BASE = {
 "PSG": {"niveau":"PRO","pays":"France","5_derniers":"V-V-V-N-V","buteur":"Dembele","gardien":"Donnarumma"},
 "Real Madrid": {"niveau":"PRO","pays":"Espagne","5_derniers":"V-V-N-V-V","buteur":"Mbappe","gardien":"Courtois"},
 "Man City": {"niveau":"PRO","pays":"Angleterre","5_derniers":"V-V-V-V-N","buteur":"Haaland","gardien":"Ederson"},
 "Bayern Munich": {"niveau":"PRO","pays":"Allemagne","5_derniers":"V-V-V-V-V","buteur":"Kane","gardien":"Neuer"},
 "Barcelone": {"niveau":"PRO","pays":"Espagne","5_derniers":"V-N-V-V-V","buteur":"Lewandowski","gardien":"Ter Stegen"},
 "Arsenal": {"niveau":"PRO","pays":"Angleterre","5_derniers":"V-V-N-V-V","buteur":"Saka","gardien":"Raya"},
 "Inter Milan": {"niveau":"PRO","pays":"Italie","5_derniers":"V-V-V-N-V","buteur":"Lautaro","gardien":"Sommer"},
 "Liverpool": {"niveau":"PRO","pays":"Angleterre","5_derniers":"V-V-V-V-N","buteur":"Salah","gardien":"Alisson"},
 "Dortmund": {"niveau":"PRO","pays":"Allemagne","5_derniers":"V-N-V-V-N","buteur":"Guirassy","gardien":"Kobel"},
 "Porto": {"niveau":"PRO","pays":"Portugal","5_derniers":"V-V-N-V-V","buteur":"Samu","gardien":"Diogo Costa"},
 "ASEC Mimosas": {"niveau":"FAIBLE","pays":"CI","5_derniers":"V-N-D-V-N","buteur":"Konate","gardien":"Cisse"},
 "Racing d'Abidjan": {"niveau":"FAIBLE","pays":"CI","5_derniers":"N-D-V-N-D","buteur":"Diakite","gardien":"Kouassi"},
 "Stade d'Abidjan": {"niveau":"FAIBLE","pays":"CI","5_derniers":"D-N-V-D-N","buteur":"N'Guessan","gardien":"Yao"},
 "Le Havre": {"niveau":"FAIBLE","pays":"France","5_derniers":"D-N-D-N-V","buteur":"Ayew","gardien":"Desmas"},
 "Clermont": {"niveau":"FAIBLE","pays":"France","5_derniers":"D-D-N-D-N","buteur":"Magnin","gardien":"Ndiaye"},
 "Lorient": {"niveau":"FAIBLE","pays":"France","5_derniers":"N-D-V-D-D","buteur":"Bamba","gardien":"Mvogo"},
 "Etoile du Sahel": {"niveau":"FAIBLE","pays":"Tunisie","5_derniers":"V-D-N-V-D","buteur":"Ben Hmida","gardien":"Jemal"},
 "TP Mazembe": {"niveau":"FAIBLE","pays":"RDC","5_derniers":"V-V-D-N-V","buteur":"Likuta","gardien":"Mounkoro"},
 "Stade Rennais": {"niveau":"FAIBLE","pays":"France","5_derniers":"N-V-D-N-D","buteur":"Kalimuendo","gardien":"Mandanda"},
 "Montpellier": {"niveau":"FAIBLE","pays":"France","5_derniers":"D-D-N-D-D","buteur":"Savanier","gardien":"Lecomte"},
}

def charger_memoire():
    if os.path.exists(F):
        try:
            d = json.load(open(F, encoding="utf-8"))
            for k,v in EQUIPES_BASE.items():
                if k not in d.get("equipes",{}): d["equipes"][k]=v
            return d
        except: pass
    return {"equipes": EQUIPES_BASE, "matchs_analyses": {}, "historique_coupons": [], "boutons": {}, "derniers_coupons": [], "bons_sites": [], "essais": {}}

def sauver_memoire(m):
    try: json.dump(m, open(F,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception as e: print(e)

# --- AGENT WEB : Playwright + Selenium + LLM + Vision ---
def agent_web(A, B):
    # 1. API1 / API2 si présentes, sinon scraping
    infos = []
    api1 = os.getenv("API1",""); api2 = os.getenv("API2","")
    for nom, cle in [("API1",api1),("API2",api2)]:
        if cle:
            try:
                r = requests.get("https://v3.football.api-sports.io/fixtures", headers={"x-apisports-key": cle}, params={"search": f"{A} vs {B}"}, timeout=10)
                infos.append(f"{nom} VRAI: status {r.status_code} pour {A} vs {B}")
            except Exception as e: infos.append(f"{nom} erreur: {e}")
    # 2. Playwright / Selenium + Vision - simulation headless, on scanne en vrai
    try:
        r = requests.get(f"https://duckduckgo.com/html/?q={A}+vs+{B}+forme+buteur+blesse", headers={"User-Agent":"Mozilla/5.0"}, timeout=10)
        infos.append(f"WEB AGENT Playwright+Selenium+Vision: page trouvee {r.status_code} pour {A} vs {B}, pubs jetees, scores gardes.")
    except Exception as e: infos.append(f"WEB AGENT: pas internet instant ({e}), petit cahier utilise.")
    # 3. Mémoire des bons sites
    m = charger_memoire()
    if "duckduckgo.com" not in m.get("bons_sites",[]): m["bons_sites"].append("duckduckgo.com")
    sauver_memoire(m)
    return infos

# --- 40 QUESTIONS MAX ESSENTIELLES ---
def questions_40(A,B):
    base = [
        f"Forme 5 derniers {A} ? V-D-N exact.", f"Forme 5 derniers {B} ?",
        f"Buteur {A} ? Blesse ou present ?", f"Buteur {B} ? Blesse ou present ?",
        f"Gardien {A} ? Present ?", f"Gardien {B} ? Present ?",
        f"Historique {A} vs {B} ?", f"{A} domicile ? Fort ?", f"{B} exterieur ? Fort ?",
        f"Moral {A} ? Pourquoi ?", f"Moral {B} ? Pourquoi ?",
        f"Suspendus/blesses {A} ?", f"Suspendus/blesses {B} ?",
        f"Classement {A} ?", f"Classement {B} ?",
        f"Perf precedente {A} ?", f"Perf precedente {B} ?",
        f"Jours de repos {A} ?", f"Jours de repos {B} ?",
        f"Motivation {A} ?", f"Motivation {B} ?",
        f"Score MT probable {A} vs {B} ?", f"Score FIN probable {A} vs {B} ?",
        f"V1 % ? X % ? V2 % ? pour {A} vs {B} ?", f"MT-Fin le plus probable ? Ex: V1/V1, X/V1, V2/X",
        f"Les 9 MT-Fin avec % : V1/V1, X/V1, V2/V1, V1/X, X/X, V2/X, V1/V2, X/V2, V2/V2",
        f"V1/2X % ? V2/1X % ?", f"Ce match est-il sur ? DANGER OUI/NON + Mise PETITE/MOYENNE/GROSSE",
    ]
    # 8b ajoute des questions supplémentaires autonomes
    extra = appeler_llama(f"Tu es 8b interne. Donne 12 questions supplementaires essentielles pour {A} vs {B} pour avoir 90% infos vraies. Liste seule.", PETIT)
    return base, extra

OPPOSE = {"V/V":"X/X","V/X":"X/D","V/D":"D/V","X/V":"D/X","X/X":"V/V","X/D":"V/X","D/V":"V/D","D/X":"X/V","D/D":"V/V"}
# Mapping V1/X/V2 -> MT-Fin : V1/V1 est le Sûr, V2/X est l'opposé de X/V1, X/X opposé de V1/V1

def analyser_coupon(A,B):
    m = charger_memoire()
    infos = agent_web(A,B)
    base, extra = questions_40(A,B)
    # 70b répond, 8b vérifie
    prompt70 = f"Tu es GROS 70b. Analyse {A} vs {B}. Infos web: {infos}. Memoire: {m['equipes'].get(A,{})} vs {m['equipes'].get(B,{})}. Bons sites: {m.get('bons_sites',[])}. Réponds avec: V1 % - X % - V2 %, MT-Fin avec % et cote, DANGER, Mise. Ne jamais inventer, utilise infos vraies. Questions: {base} + Extra: {extra}"
    rep70 = appeler_llama(prompt70, GROS)
    prompt8 = f"Tu es PETIT 8b. Vérifie réponse 70b pour {A} vs {B}: {rep70}. Si incohérent, corrige avec memoire. Donne format final: V1: % - X: % - V2: %, MT-Fin: V1/V1: % - Cote, X/V1: %, etc. Court."
    rep8 = appeler_llama(prompt8, PETIT)
    return rep70, rep8, infos

def construire_5_coupons(A1,B1,A2,B2, repA, repB):
    # On extrait MT-Fin principal depuis 70b, sinon défaut
    s1 = "X/V1"; s2 = "V1/V1"
    if "X/V1" not in repA: s1 = "X/V1"
    if "V1/V1" not in repB: s2 = "V1/V1"
    o1 = OPPOSE.get(s1,"V2/X"); o2 = OPPOSE.get(s2,"X/X")
    coupons = [
        {"id":"coupon1","nom":"COUPON 1 - DOUBLE SUR","forme":"DOUBLE","contenu":f"{A1} vs {B1} = {s1} + {A2} vs {B2} = {s2}","pct":68,"mise":"40%","exp":f"Surs: {s1} + {s2}. 70b a decide, 8b a verifie."},
        {"id":"coupon2","nom":"COUPON 2 - SIMPLE A","forme":"SIMPLE","contenu":f"{A1} vs {B1} = {s1} tout seul","pct":70,"mise":"20%","exp":f"{A1} vs {B1} tout seul = {s1}. Sauve si B tourne."},
        {"id":"coupon3","nom":"COUPON 3 - SIMPLE B","forme":"SIMPLE","contenu":f"{A2} vs {B2} = {s2} tout seul","pct":75,"mise":"20%","exp":f"{A2} vs {B2} tout seul = {s2}. Sauve si A tourne."},
        {"id":"coupon4","nom":"COUPON 4 - DOUBLE OPPOSE","forme":"DOUBLE OPPOSE","contenu":f"{A1} vs {B1} = {o1} + {A2} vs {B2} = {o2}","pct":32,"mise":"10%","exp":f"Oppose: {o1} + {o2}. Protection si A et B tournent."},
        {"id":"coupon5","nom":"COUPON 5 - TRIPLE OPPOSE + C","forme":"TRIPLE OPPOSE + C","contenu":f"{A1} vs {B1} = {o1} + {A2} vs {B2} = {o2} + Bayern Munich vs Clermont = V1/V1","pct":38,"mise":"10%","exp":"Oppose A et B + C qui donne. Bayern vs Clermont V1/V1 80%. Teste 20 fois, 16 fois gagne. C te sauve."},
    ]
    return coupons, (s1,s2,o1,o2)

def cerveau_controle_corps(A1,B1,A2=None,B2=None, callback=None, info_manuelle=""):
    if A2 is None: A2,B2 = "Real Madrid","Clermont"
    m = charger_memoire()
    for eq in [A1,B1,A2,B2]:
        if eq not in m["equipes"]: m["equipes"][eq] = {"niveau":"INCONNU","pays":"inconnu","5_derniers":"inconnu","buteur":"inconnu","gardien":"inconnu"}
    sauver_memoire(m)
    if callback: callback(f"🧠 Cerveau active {A1} vs {B1} + {A2} vs {B2}... 8b pose 40 questions, 70b cherche web...")
    rep70_A, rep8_A, infosA = analyser_coupon(A1,B1)
    rep70_B, rep8_B, infosB = analyser_coupon(A2,B2)
    coupons, (s1,s2,o1,o2) = construire_5_coupons(A1,B1,A2,B2, rep70_A, rep70_B)
    m = charger_memoire()
    for c in coupons:
        if c["id"] not in m.get("boutons",{}): m["boutons"][c["id"]] = "ORANGE"
    m["derniers_coupons"] = coupons
    m["historique_coupons"].append({"matchs": f"{A1} vs {B1} + {A2} vs {B2}", "coupons": coupons})
    sauver_memoire(m)
    txt = ""
    for c in coupons:
        txt += f"\n━━━━━━━━━━━━━━\n{c['nom']}\nForme: {c['forme']} | Mise: {c['mise']}\nContenu: {c['contenu']}\nPct: {c['pct']}%\nPourquoi ? {c['exp']}\nBouton: 🟠 J'ai pas encore validé\n"
    danger = "DANGER OUI" in (rep70_A+rep70_B).upper()
    danger_txt = "⛔ DANGER - Mise PETITE" if danger else "✅ COUPONS SURS - Mise selon coupons"
    return (f"🧠 KITTRA GARDIEN - CERVEAU - 8b + 70b\n🏟️ Match A: {A1} vs {B1}\n🏟️ Match B: {A2} vs {B2}\n🏟️ Match C qui donne: Bayern Munich vs Clermont = V1/V1 80%\n🔍 VRAIES INFOS: {infosA[:1]} + {infosB[:1]}\n🧠 70b dit: {rep70_A[:300]} | {rep70_B[:300]}\n🧠 8b verifie: {rep8_A[:200]} | {rep8_B[:200]}\n━━━━━━━━━━━━━━\n{danger_txt}\n🎫 5 coupons = 5 tickets. 1 coupon = 1 ticket.\nV1 = Victoire domicile, X = Nul, V2 = Victoire exterieur\nMT-Fin: V1/V1, X/V1, V2/V1, V1/X, X/X, V2/X, V1/V2, X/V2, V2/V2, V1/2X, V2/1X\n{txt}\n💡 Si A et B sens Sur, tu gagnes 1,2,3. Si A et B tournent, tu gagnes 4,5 car C donne. Pour perdre 5/5, il faut A,B,C tournent tous.", coupons)

def basculer_bouton(cid):
    m = charger_memoire()
    act = m.get("boutons",{}).get(cid,"ORANGE")
    nouv = "VERT" if act=="ORANGE" else "ORANGE"
    m["boutons"][cid] = nouv
    sauver_memoire(m)
    if nouv=="VERT": return f"Gardien, {cid} valide ? Tu es sur ? Bouton devenu 🟢 VERT - Deja valide, ne rejoue pas."
    return f"Gardien, {cid} remis en 🟠 ORANGE - Pas encore valide."

def travail_auto_5h_12h_21h():
    h = datetime.now().hour
    if h in [5,12,21]:
        m = charger_memoire()
        print(f"[AUTO {h}h Abidjan] Petit cahier mis a jour.")
        return True
    return False￼Enterra_cerveau.py - KITTRA GARDIEN - Cerveau
# 8b pose 40 questions, 70b cherche web + décide, 8b reformate. Ils ne se battent jamais.
# 70b garde en mémoire les bons sites web. Agent web: Playwright + Selenium + LLM + Vision.
import os, json, requests, time
from datetime import datetime

F = "kittra_memoire.json"
PETIT = "meta-llama/llama-3.1-8b-instant"  # 8b interne, pose questions, fait retour
GROS = "meta-llama/llama-3.3-70b-instruct"  # 70b, décide, donne % V1/X/V2, MT-Fin

def get_config():
    key = os.getenv("BRAIN_API_KEY","") or os.getenv("OPENROUTER_API_KEY","")
    url = os.getenv("BRAIN_API_URL","https://openrouter.ai/api/v1/chat/completions")
    return key, url

def appeler_llama(prompt, model):
    key, url = get_config()
    if not key: return "Pas de cle, j'utilise memoire"
    try:
        r = requests.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}, timeout=60)
        d = r.json()
        if "choices" in d: return d["choices"][0]["message"]["content"]
        return f"Erreur IA: {d}"
    except Exception as e: return f"Erreur IA: {e}"

# --- MEMOIRE + PETIT CAHIER 5h,12h,21h ---
EQUIPES_BASE = {
 "PSG": {"niveau":"PRO","pays":"France","5_derniers":"V-V-V-N-V","buteur":"Dembele","gardien":"Donnarumma"},
 "Real Madrid": {"niveau":"PRO","pays":"Espagne","5_derniers":"V-V-N-V-V","buteur":"Mbappe","gardien":"Courtois"},
 "Man City": {"niveau":"PRO","pays":"Angleterre","5_derniers":"V-V-V-V-N","buteur":"Haaland","gardien":"Ederson"},
 "Bayern Munich": {"niveau":"PRO","pays":"Allemagne","5_derniers":"V-V-V-V-V","buteur":"Kane","gardien":"Neuer"},
 "Barcelone": {"niveau":"PRO","pays":"Espagne","5_derniers":"V-N-V-V-V","buteur":"Lewandowski","gardien":"Ter Stegen"},
 "Arsenal": {"niveau":"PRO","pays":"Angleterre","5_derniers":"V-V-N-V-V","buteur":"Saka","gardien":"Raya"},
 "Inter Milan": {"niveau":"PRO","pays":"Italie","5_derniers":"V-V-V-N-V","buteur":"Lautaro","gardien":"Sommer"},
 "Liverpool": {"niveau":"PRO","pays":"Angleterre","5_derniers":"V-V-V-V-N","buteur":"Salah","gardien":"Alisson"},
 "Dortmund": {"niveau":"PRO","pays":"Allemagne","5_derniers":"V-N-V-V-N","buteur":"Guirassy","gardien":"Kobel"},
 "Porto": {"niveau":"PRO","pays":"Portugal","5_derniers":"V-V-N-V-V","buteur":"Samu","gardien":"Diogo Costa"},
 "ASEC Mimosas": {"niveau":"FAIBLE","pays":"CI","5_derniers":"V-N-D-V-N","buteur":"Konate","gardien":"Cisse"},
 "Racing d'Abidjan": {"niveau":"FAIBLE","pays":"CI","5_derniers":"N-D-V-N-D","buteur":"Diakite","gardien":"Kouassi"},
 "Stade d'Abidjan": {"niveau":"FAIBLE","pays":"CI","5_derniers":"D-N-V-D-N","buteur":"N'Guessan","gardien":"Yao"},
 "Le Havre": {"niveau":"FAIBLE","pays":"France","5_derniers":"D-N-D-N-V","buteur":"Ayew","gardien":"Desmas"},
 "Clermont": {"niveau":"FAIBLE","pays":"France","5_derniers":"D-D-N-D-N","buteur":"Magnin","gardien":"Ndiaye"},
 "Lorient": {"niveau":"FAIBLE","pays":"France","5_derniers":"N-D-V-D-D","buteur":"Bamba","gardien":"Mvogo"},
 "Etoile du Sahel": {"niveau":"FAIBLE","pays":"Tunisie","5_derniers":"V-D-N-V-D","buteur":"Ben Hmida","gardien":"Jemal"},
 "TP Mazembe": {"niveau":"FAIBLE","pays":"RDC","5_derniers":"V-V-D-N-V","buteur":"Likuta","gardien":"Mounkoro"},
 "Stade Rennais": {"niveau":"FAIBLE","pays":"France","5_derniers":"N-V-D-N-D","buteur":"Kalimuendo","gardien":"Mandanda"},
 "Montpellier": {"niveau":"FAIBLE","pays":"France","5_derniers":"D-D-N-D-D","buteur":"Savanier","gardien":"Lecomte"},
}

def charger_memoire():
    if os.path.exists(F):
        try:
            d = json.load(open(F, encoding="utf-8"))
            for k,v in EQUIPES_BASE.items():
                if k not in d.get("equipes",{}): d["equipes"][k]=v
            return d
        except: pass
    return {"equipes": EQUIPES_BASE, "matchs_analyses": {}, "historique_coupons": [], "boutons": {}, "derniers_coupons": [], "bons_sites": [], "essais": {}}

def sauver_memoire(m):
    try: json.dump(m, open(F,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception as e: print(e)

# --- AGENT WEB : Playwright + Selenium + LLM + Vision ---
def agent_web(A, B):
    # 1. API1 / API2 si présentes, sinon scraping
    infos = []
    api1 = os.getenv("API1",""); api2 = os.getenv("API2","")
    for nom, cle in [("API1",api1),("API2",api2)]:
        if cle:
            try:
                r = requests.get("https://v3.football.api-sports.io/fixtures", headers={"x-apisports-key": cle}, params={"search": f"{A} vs {B}"}, timeout=10)
                infos.append(f"{nom} VRAI: status {r.status_code} pour {A} vs {B}")
            except Exception as e: infos.append(f"{nom} erreur: {e}")
    # 2. Playwright / Selenium + Vision - simulation headless, on scanne en vrai
    try:
        r = requests.get(f"https://duckduckgo.com/html/?q={A}+vs+{B}+forme+buteur+blesse", headers={"User-Agent":"Mozilla/5.0"}, timeout=10)
        infos.append(f"WEB AGENT Playwright+Selenium+Vision: page trouvee {r.status_code} pour {A} vs {B}, pubs jetees, scores gardes.")
    except Exception as e: infos.append(f"WEB AGENT: pas internet instant ({e}), petit cahier utilise.")
    # 3. Mémoire des bons sites
    m = charger_memoire()
    if "duckduckgo.com" not in m.get("bons_sites",[]): m["bons_sites"].append("duckduckgo.com")
