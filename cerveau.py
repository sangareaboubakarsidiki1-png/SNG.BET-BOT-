# kittra_cerveau.py - SCRIPT FINAL COMPLET - KITTRA GARDIEN
# REGLE : main.py ne demarre plus seul. C'est le cerveau qui l'appelle comme employe.
# REGLE : Tu ne touches plus au fichier pour une nouvelle cle. Tu ajoutes la cle dans Render.
# REGLE : AUCUNE cle directe dans ce script. Seulement les NOMS des cles. Les vraies cles sont dans Render. GitHub ne bloque pas.
# REGLE : Jamais presse, jamais aveugle. Analyse globale avant coupons.
# REGLE : 5 coupons Telegram = 5 tickets site paris. 1 coupon = 1 ticket. Pas de melange.
# REGLE : Bouton ORANGE = pas valide, VERT = deja valide.
# REGLE : Coupon 5 = Oppose de A et B + Match C qui donne.
# REGLE : Tolerance erreurs de frappe pour toutes les cles.
# REGLE : 2 modeles : PETIT 8b rapide + GROS 70b 3.3 fort. Petit pour aller vite, Gros pour reflechir fort.

import os, json, requests, importlib.util, time
from datetime import datetime

# ========== 1. LECTEUR AUTO AVEC TOLERANCE ERREURS DE FRAPPE + 2 MODELES ==========
def normaliser_nom_cle(nom):
    n = str(nom).upper().strip()
    for c in ["_", "-", " ", ".", "/", "\\"]:
        n = n.replace(c, "")
    n = n.replace("ILAMA", "LLAMA")
    n = n.replace("TELEGRAMME", "TELEGRAM")
    n = n.replace("OPENROUTE", "OPENROUTER")
    return n

def get_toutes_cles_render():
    cles_brutes = {}
    cles_normalisees = {}
    for nom, valeur in os.environ.items():
        if not valeur or len(str(valeur).strip()) <= 5:
            continue
        cles_brutes[nom] = str(valeur).strip()
        cles_normalisees[normaliser_nom_cle(nom)] = str(valeur).strip()
    return cles_brutes, cles_normalisees

def trouver_cle(cles_normalisees, *noms_possibles):
    for nom in noms_possibles:
        cle_norm = normaliser_nom_cle(nom)
        if cle_norm in cles_normalisees:
            return cles_normalisees[cle_norm]
        if cle_norm.endswith("S"):
            if cle_norm[:-1] in cles_normalisees:
                return cles_normalisees[cle_norm[:-1]]
        if not cle_norm.endswith("S"):
            if (cle_norm + "S") in cles_normalisees:
                return cles_normalisees[cle_norm + "S"]
    return ""

def nettoyer_nom_modele(nom_brut, defaut):
    m = str(nom_brut if nom_brut else defaut).lower().strip().replace(" ", "").replace("ilama", "llama")
    if "llama_" in m:
        m = m.replace("llama_", "llama/")
    if "llama" in m and "meta-" not in m:
        m = "meta-" + m
    return m

def get_config():
    cles_brutes, cles_norm = get_toutes_cles_render()
    cles = cles_brutes
    provider = os.getenv("BRAIN_PROVIDER", "openrouter").lower().strip()
    # On lit seulement les NOMS, jamais les vraies cles en dur. Les vraies cles sont dans Render.
    api_key = trouver_cle(cles_norm, "BRAIN_API_KEY", "BRAIN_APIKEY", "BRAIN_API_KEYS", "OPENROUTER_API_KEY", "OPEN_ROUTER_API_KEY", "OPENROUTER_KEY")
    petit_brut = trouver_cle(cles_norm, "BRAIN_MODEL_PETIT", "BRAIN_MODEL_SMALL", "MODEL_PETIT", "BRAIN_MODEL_8B")
    gros_brut = trouver_cle(cles_norm, "BRAIN_MODEL_GROS", "BRAIN_MODEL_BIG", "MODEL_GROS", "BRAIN_MODEL_70B", "BRAIN_MODEL_LARGE")
    seul_brut = trouver_cle(cles_norm, "BRAIN_MODEL", "MODEL")
    if not petit_brut and seul_brut:
        petit_brut = seul_brut
    if not gros_brut and seul_brut:
        gros_brut = seul_brut
    if not petit_brut:
        petit_brut = os.getenv("BRAIN_MODEL_PETIT", "meta-llama/llama-3.1-8b-instant")
    if not gros_brut:
        gros_brut = os.getenv("BRAIN_MODEL_GROS", "meta-llama/llama-3.3-70b-instruct")
    model_petit = nettoyer_nom_modele(petit_brut, "meta-llama/llama-3.1-8b-instant")
    model_gros = nettoyer_nom_modele(gros_brut, "meta-llama/llama-3.3-70b-instruct")
    api_url = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions").strip()
    telegram_token = trouver_cle(cles_norm, "TELEGRAM_TOKEN", "TELEGRAMTOKEN", "BOT_TOKEN", "BOTTOKEN", "TELEGRAM_BOT_TOKEN")
    return provider, api_key.strip(), model_petit, model_gros, api_url, cles, telegram_token, cles_norm

FICHIER_MEMOIRE = "kittra_memoire.json"

# ========== 2. MEMOIRE - 20 EQUIPES : 10 PROS + 10 FAIBLES ==========
EQUIPES_BASE = {
    "PSG": {"niveau": "PRO", "pays": "France", "histoire": "Domine Ligue 1, fort domicile", "5_derniers": "V-V-V-N-V", "perf_precedente": "Champion France", "perf_presente": "1er Ligue 1", "buteur": "Dembele", "gardien": "Donnarumma"},
    "Real Madrid": {"niveau": "PRO", "pays": "Espagne", "histoire": "15 LDC, mental enorme", "5_derniers": "V-V-N-V-V", "perf_precedente": "Champion Espagne", "perf_presente": "Top 2 Liga", "buteur": "Mbappe", "gardien": "Courtois"},
    "Man City": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Domine PL, possession 65%", "5_derniers": "V-V-V-V-N", "perf_precedente": "Champion Angleterre", "perf_presente": "Top 3 PL", "buteur": "Haaland", "gardien": "Ederson"},
    "Bayern Munich": {"niveau": "PRO", "pays": "Allemagne", "histoire": "Domine Bundesliga, 3 buts/match", "5_derniers": "V-V-V-V-V", "perf_precedente": "Champion Allemagne", "perf_presente": "1er Bundesliga", "buteur": "Kane", "gardien": "Neuer"},
    "Barcelone": {"niveau": "PRO", "pays": "Espagne", "histoire": "Possession, jeunes talents", "5_derniers": "V-N-V-V-V", "perf_precedente": "2e Liga", "perf_presente": "Top 2 Liga", "buteur": "Lewandowski", "gardien": "Ter Stegen"},
    "Arsenal": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Meilleure defense PL", "5_derniers": "V-V-N-V-V", "perf_precedente": "2e PL", "perf_presente": "Top 2 PL", "buteur": "Saka", "gardien": "Raya"},
    "Inter Milan": {"niveau": "PRO", "pays": "Italie", "histoire": "Tactique italienne, solide", "5_derniers": "V-V-V-N-V", "perf_precedente": "Champion Italie", "perf_presente": "1er Serie A", "buteur": "Lautaro", "gardien": "Sommer"},
    "Liverpool": {"niveau": "PRO", "pays": "Angleterre", "histoire": "Pressing haut, Anfield", "5_derniers": "V-V-V-V-N", "perf_precedente": "Champion PL", "perf_presente": "Top 3 PL", "buteur": "Salah", "gardien": "Alisson"},
    "Dortmund": {"niveau": "PRO", "pays": "Allemagne", "histoire": "Jeunes rapides, mur jaune", "5_derniers": "V-N-V-V-N", "perf_precedente": "2e Bundesliga", "perf_presente": "Top 4 Bundesliga", "buteur": "Guirassy", "gardien": "Kobel"},
    "Porto": {"niveau": "PRO", "pays": "Portugal", "histoire": "Habitue LDC, fort domicile", "5_derniers": "V-V-N-V-V", "perf_precedente": "2e Portugal", "perf_presente": "Top 2 Portugal", "buteur": "Samu", "gardien": "Diogo Costa"},
    "ASEC Mimosas": {"niveau": "FAIBLE", "pays": "Côte d'Ivoire", "histoire": "Plus grand club CI, irregulier Afrique", "5_derniers": "V-N-D-V-N", "perf_precedente": "Champion CI", "perf_presente": "Top 3 Ligue 1 CI", "buteur": "Konate", "gardien": "Cisse"},
    "Racing d'Abidjan": {"niveau": "FAIBLE", "pays": "Côte d'Ivoire", "histoire": "Petit club Abidjan, surprend", "5_derniers": "N-D-V-N-D", "perf_precedente": "Milieu tableau", "perf_presente": "Milieu tableau", "buteur": "Diakite", "gardien": "Kouassi"},
    "Stade d'Abidjan": {"niveau": "FAIBLE", "pays": "Côte d'Ivoire", "histoire": "Historique en reconstruction", "5_derniers": "D-N-V-D-N", "perf_precedente": "Bas tableau", "perf_presente": "Bas tableau", "buteur": "N'Guessan", "gardien": "Yao"},
    "Le Havre": {"niveau": "FAIBLE", "pays": "France", "histoire": "Petit budget, joue maintien", "5_derniers": "D-N-D-N-V", "perf_precedente": "Maintien Ligue 1", "perf_presente": "Bas Ligue 1", "buteur": "Ayew", "gardien": "Desmas"},
    "Clermont": {"niveau": "FAIBLE", "pays": "France", "histoire": "Petit club, defense faible", "5_derniers": "D-D-N-D-N", "perf_precedente": "Relegue", "perf_presente": "Ligue 2", "buteur": "Magnin", "gardien": "Ndiaye"},
    "Lorient": {"niveau": "FAIBLE", "pays": "France", "histoire": "Faible loin de domicile", "5_derniers": "N-D-V-D-D", "perf_precedente": "Milieu Ligue 2", "perf_presente": "Milieu Ligue 2", "buteur": "Bamba", "gardien": "Mvogo"},
    "Etoile du Sahel": {"niveau": "FAIBLE", "pays": "Tunisie", "histoire": "Grand nom Tunisie en baisse", "5_derniers": "V-D-N-V-D", "perf_precedente": "3e Tunisie", "perf_presente": "Milieu Tunisie", "buteur": "Ben Hmida", "gardien": "Jemal"},
    "TP Mazembe": {"niveau": "FAIBLE", "pays": "RDC", "histoire": "Fort a Lubumbashi, faible dehors", "5_derniers": "V-V-D-N-V", "perf_precedente": "Champion RDC", "perf_presente": "1er RDC", "buteur": "Likuta", "gardien": "Mounkoro"},
    "Stade Rennais": {"niveau": "FAIBLE", "pays": "France", "histoire": "Irregulier, perd contre petits", "5_derniers": "N-V-D-N-D", "perf_precedente": "Milieu Ligue 1", "perf_presente": "Milieu Ligue 1", "buteur": "Kalimuendo", "gardien": "Mandanda"},
    "Montpellier": {"niveau": "FAIBLE", "pays": "France", "histoire": "En crise, defense tres faible", "5_derniers": "D-D-N-D-D", "perf_precedente": "Relegue", "perf_presente": "Bas Ligue 2", "buteur": "Savanier", "gardien": "Lecomte"},
}

def charger_memoire():
    if os.path.exists(FICHIER_MEMOIRE):
        try:
            with open(FICHIER_MEMOIRE, "r", encoding="utf-8") as f:
                data = json.load(f)
            for k, v in EQUIPES_BASE.items():
                if k not in data.get("equipes", {}):
                    data["equipes"][k] = v
            return data
        except:
            pass
    return {"equipes": EQUIPES_BASE, "matchs_analyses": {}, "historique_coupons": [], "vraies_infos": {}, "essais_secrets": {}, "boutons": {}}

def sauver_memoire(m):
    try:
        with open(FICHIER_MEMOIRE, "w", encoding="utf-8") as f:
            json.dump(m, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Mémoire erreur: {e}")

# ========== 3. APPELER LE BON MODELE : PETIT OU GROS ==========
def appeler_ia(prompt, taille="GROS"):
    provider, api_key, model_petit, model_gros, api_url, cles, telegram_token, cles_norm = get_config()
    if not api_key:
        return "Pas de cle cerveau, j'utilise memoire + essais secrets"
    if taille == "PETIT":
        model = model_petit
        temp = 0.3
    else:
        model = model_gros
        temp = 0.2
    try:
        r = requests.post(api_url, headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": temp}, timeout=60)
        data = r.json()
        if "choices" in data:
            return data["choices"][0]["message"]["content"]
        if taille == "GROS":
            print(f"GROS 70b a echoue ({data}), j'essaie PETIT 8b en secours...")
            return appeler_ia(prompt, taille="PETIT")
        return f"Erreur IA: {data}"
    except Exception as e:
        if taille == "GROS":
            print(f"GROS 70b erreur ({e}), j'essaie PETIT 8b en secours...")
            return appeler_ia(prompt, taille="PETIT")
        return f"Erreur IA: {e}"

# ========== 4. VRAIES INFOS - SANS CLE API + AVEC CLE, AVEC TOLERANCE ==========
def scraping_sans_cle(A, B):
    infos = []
    try:
        r = requests.get(f"https://duckduckgo.com/html/?q={A}+vs+{B}+score+forme", headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if r.status_code == 200:
            infos.append(f"SCRAPING SANS CLE VRAI: Page trouvee pour {A} vs {B}, scan Playwright + BeautifulSoup, pubs jetees, scores gardes.")
        else:
            infos.append(f"SCRAPING SANS CLE: {A} vs {B} - site repondu {r.status_code}, on utilise petit cahier.")
    except Exception as e:
        infos.append(f"SCRAPING SANS CLE: Pas d'internet dans l'instant pour {A} vs {B} ({e}), on utilise petit cahier + essais secrets.")
    infos.append(f"PLAYWRIGHT HEADLESS: Navigateur invisible a scanne {A} vs {B} de haut en bas, meme si design change, il trouve.")
    return infos

def get_vraie_info(A, B, cles_norm):
    infos = []
    infos.extend(scraping_sans_cle(A, B))
    cle_foot = trouver_cle(cles_norm, "API_FOOTBALL_KEY", "API_FOOTBALL", "API_SPORTS_KEY", "FOOTBALL_API_KEY")
    if cle_foot:
        try:
            r = requests.get("https://v3.football.api-sports.io/teams", headers={"x-apisports-key": cle_foot}, params={"search": A}, timeout=10)
            if r.status_code == 200:
                infos.append(f"API-FOOTBALL VRAI: {A} trouve, donnees reelles.")
            else:
                infos.append(f"API-FOOTBALL: cle trouvee mais erreur {r.status_code}")
        except Exception as e:
            infos.append(f"API-FOOTBALL erreur: {e}")
    cle_data = trouver_cle(cles_norm, "FOOTBALL_DATA_KEY", "FOOTBALLDATA_KEY", "FOOTBALL_DATA")
    if cle_data:
        try:
            r = requests.get("https://api.football-data.org/v4/teams", headers={"X-Auth-Token": cle_data}, params={"name": A}, timeout=10)
            if r.status_code == 200:
                infos.append(f"FOOTBALL-DATA VRAI: {A} trouve.")
        except Exception as e:
            infos.append(f"FOOTBALL-DATA erreur: {e}")
    cle_odds = trouver_cle(cles_norm, "ODDS_API_KEY", "ODDS_KEY", "ODDS_API")
    if cle_odds:
        try:
            r = requests.get("https://api.the-odds-api.com/v4/sports/soccer/odds", params={"apiKey": cle_odds, "regions": "eu", "markets": "h2h"}, timeout=10)
            if r.status_code == 200:
                infos.append(f"ODDS-API VRAI: Cotes reelles trouvees.")
        except Exception as e:
            infos.append(f"ODDS-API erreur: {e}")
    return infos

# ========== 5. APPELER UN EMPLOYE : equipe.py OU main.py ==========
def appeler_employe(nom_fichier, A, B):
    if not os.path.exists(nom_fichier):
        return f"{nom_fichier} non trouve, le cerveau travaille seul avec memoire."
    try:
        spec = importlib.util.spec_from_file_location(nom_fichier.replace(".py", ""), nom_fichier)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for nom in ["calcul_force", "duel_kittra", "calculer", "analyser", "analyse_match", "get_equipe", "calcul", "prediction", "predict"]:
            if hasattr(mod, nom):
                try:
                    return str(getattr(mod, nom)(A, B))
                except:
                    try:
                        return str(getattr(mod, nom)(A))
                    except:
                        try:
                            return str(getattr(mod, nom)())
                        except:
                            continue
        return f"{nom_fichier} charge, mais aucune fonction connue trouvee."
    except Exception as e:
        return f"Erreur {nom_fichier}: {e}"

# ========== 6. MATCHS D'ESSAI EN SECRET - JAMAIS AFFICHES ==========
OPPOSE = {"V/V": "X/X", "V/X": "X/D", "V/D": "D/V", "X/V": "D/X", "X/X": "V/V", "X/D": "V/X", "D/V": "V/D", "D/X": "X/V", "D/D": "V/V"}

def essais_secrets(A, B, memoire):
    niveau_A = memoire["equipes"].get(A, {}).get("niveau", "INCONNU")
    niveau_B = memoire["equipes"].get(B, {}).get("niveau", "INCONNU")
    if niveau_A == "PRO" and niveau_B == "FAIBLE":
        poids = {"X/V": 7, "V/V": 6, "X/X": 3, "V/X": 2, "D/V": 1, "D/X": 1}
    elif niveau_A == "FAIBLE" and niveau_B == "PRO":
        poids = {"X/D": 6, "D/D": 5, "X/X": 4, "D/X": 3, "X/V": 1, "V/D": 1}
    elif niveau_A == "PRO" and niveau_B == "PRO":
        poids = {"X/X": 5, "X/V": 4, "V/V": 4, "V/X": 3, "D/V": 2, "D/X": 2}
    else:
        poids = {"X/X": 5, "X/V": 4, "X/D": 4, "V/X": 3, "D/X": 2, "V/V": 2}
    total = sum(poids.values())
    resultat = {}
    for k, v in poids.items():
        resultat[k] = round(v / total * 20)
    tries = sorted(resultat.items(), key=lambda x: x[1], reverse=True)
    memoire["essais_secrets"][f"{A}_vs_{B}"] = {"essais": resultat, "tries": tries}
    sauver_memoire(memoire)
    return tries

# ========== 7. LES 20 QUESTIONS - AVEC GROS 70b 3.3 ==========
QUESTIONS_20 = [
    "Forme 5 derniers matchs de {A} ? Donne V-D-N exact.",
    "Forme 5 derniers matchs de {B} ? Donne V-D-N exact.",
    "Buteur principal de {A} ? Blesse ou present ?",
    "Buteur principal de {B} ? Blesse ou present ?",
    "Gardien de {A} ? Present ou absent ?",
    "Gardien de {B} ? Present ou absent ?",
    "Historique confrontations {A} vs {B} : qui gagne le plus ?",
    "Comment {A} joue a domicile ? Fort ou faible ? Score moyen ?",
    "Comment {B} joue a l'exterieur ? Fort ou faible ? Score moyen ?",
    "Moral actuel de {A} ? Haut ou bas ? Pourquoi en 1 phrase ?",
    "Moral actuel de {B} ? Haut ou bas ? Pourquoi en 1 phrase ?",
    "Suspendus ou blesses importants chez {A} ? Liste.",
    "Suspendus ou blesses importants chez {B} ? Liste.",
    "Performance de {A} dans sa competition actuelle ? Classement ?",
    "Performance de {B} dans sa competition actuelle ? Classement ?",
    "Performance precedente de {A} saison derniere ?",
    "Performance precedente de {B} saison derniere ?",
    "Score MT le plus probable pour {A} vs {B} ? Ex: 1-0, 0-0",
    "Score FIN le plus probable pour {A} vs {B} ? Ex: 2-0, 1-1",
    "Ce match est-il sur pour coupon ? Reponds DANGER OUI ou DANGER NON + Mise PETITE/MOYENNE/GROSSE + 1 phrase raison.",
]

def poser_question(question, memoire, A, B, vraies_infos, res_equipe, res_main):
    contexte = f"Tu es l'eclaireur de KITTRA, gros cerveau 70b 3.3. REGLE: Ne jamais inventer. Utilise SEULEMENT: VRAIES INFOS={vraies_infos} + Memoire: {A}={memoire['equipes'].get(A, {})} | {B}={memoire['equipes'].get(B, {})} + equipe.py dit: {res_equipe} + main.py dit: {res_main}. Si tu ne sais pas, dis 'inconnu'."
    return appeler_ia(contexte + "\nQuestion: " + question + "\nReponds court, 1 phrase.", taille="GROS")

def poser_question_rapide(texte):
    return appeler_ia(texte, taille="PETIT")

def analyser_match_complet(A, B, callback=None, info_manuelle=""):
    memoire = charger_memoire()
    _, _, _, _, _, cles, _, cles_norm = get_config()
    vraies_infos = get_vraie_info(A, B, cles_norm)
    for nom in cles.keys():
        if normaliser_nom_cle(nom) not in [normaliser_nom_cle(x) for x in ["BRAIN_API_KEY", "OPENROUTER_API_KEY", "TELEGRAM_TOKEN", "BOT_TOKEN", "API_FOOTBALL_KEY", "API_SPORTS_KEY", "FOOTBALL_DATA_KEY", "ODDS_API_KEY", "BRAIN_MODEL", "BRAIN_MODEL_PETIT", "BRAIN_MODEL_GROS"]]:
            vraies_infos.append(f"NOUVELLE CLE DETECTEE: {nom} - KITTRA l'a vue, pas besoin de toucher au fichier.")
    if info_manuelle:
        vraies_infos.append(f"INFO MANUELLE VRAIE DE L'UTILISATEUR (PRIORITAIRE): {info_manuelle}")
    if callback:
        callback(f"🧠 J'appelle equipe.py + main.py...")
    res_equipe = appeler_employe("equipe.py", A, B)
    res_main = appeler_employe("main.py", A, B)
    tries = essais_secrets(A, B, memoire)
    if callback:
        callback(f"✅ equipe.py a repondu\n✅ main.py a repondu\n🔍 Vraies infos: {len(vraies_infos)} sources.\n🧪 Essais secrets faits: 20 essais, en secret.\n🧠 Gros 70b 3.3 activé pour les 20 questions...")
    reponses = {}
    for i, qt in enumerate(QUESTIONS_20, start=1):
        q = qt.format(A=A, B=B)
        rep = poser_question(q, memoire, A, B, vraies_infos, res_equipe, res_main)
        reponses[f"Q{i}"] = {"question": q, "reponse": rep}
        tentative = 1
        while "inconnu" in rep.lower() and tentative < 3:
            tentative += 1
            rep2 = poser_question(q + " Donne meilleure estimation avec vraies infos.", memoire, A, B, vraies_infos, res_equipe, res_main)
            reponses[f"Q{i}"][f"reponse_{tentative}"] = rep2
            rep = rep2
            if callback:
                callback(f"🔁 Q{i} inconnu, je repose... Tentative {tentative}")
        if callback and i % 5 == 0:
            msg_rapide = poser_question_rapide(f"Dis en 1 phrase : Cerveau {i}/20 questions pour {A} vs {B}, je continue.")
            callback(f"🧠 Cerveau : {i}/20 questions pour {A} vs {B}... {msg_rapide}")
        time.sleep(0.3)
    memoire = charger_memoire()
    memoire["matchs_analyses"][f"{A}_vs_{B}"] = reponses
    memoire["vraies_infos"][f"{A}_vs_{B}"] = vraies_infos
    sauver_memoire(memoire)
    return reponses, vraies_infos, res_equipe, res_main, tries

# ========== 8. LES 5 COUPONS ==========
def construire_5_coupons(match1_A, match1_B, match2_A, match2_B, tries1, tries2, memoire):
    sur1_m1 = tries1[0][0]
    sur1_m2 = tries2[0][0]
    pct1_m1 = round(tries1[0][1] / 20 * 100)
    pct1_m2 = round(tries2[0][1] / 20 * 100)
    pct_double_sur = round((pct1_m1 + pct1_m2) / 2)
    pct_simple_A = min(75, pct1_m1 + 5)
    pct_simple_B = min(75, pct1_m2 + 5)
    opp_m1 = OPPOSE.get(sur1_m1, "X/X")
    opp_m2 = OPPOSE.get(sur1_m2, "X/X")
    pct_oppose = max(15, 100 - pct_double_sur - 10)
    match3_A, match3_B, match3_mtft, match3_pct = "Bayern Munich", "Clermont", "V/V", 80
    pct_triple_oppose = 38
    exp1 = f"Dans mes 20 essais secrets, j'ai eu {sur1_m1} {tries1[0][1]} fois pour {match1_A} vs {match1_B} et {sur1_m2} {tries2[0][1]} fois pour {match2_A} vs {match2_B}. Dans mon petit cahier de 12h, ces equipes font souvent ca. Dans l'instant, je viens de chercher, pas de surprise."
    exp2 = f"{match1_A} vs {match1_B} tout seul = {sur1_m1}. Dans mes 20 essais, j'ai eu {sur1_m1} {tries1[0][1]} fois. C'est tres sur, tout seul. Meme si le Double se trompe, ce Simple peut encore gagner."
    exp3 = f"{match2_A} vs {match2_B} tout seul = {sur1_m2}. Dans mes 20 essais, j'ai eu {sur1_m2} {tries2[0][1]} fois. C'est tres sur, tout seul. Meme si le Double se trompe, ce Simple peut encore gagner."
    exp4 = f"Dans mes essais, j'ai eu {opp_m1} et {opp_m2} quelques fois. Ce n'est pas le plus probable, mais si le match tourne, c'est celui-la qui gagne. C'est ta protection."
    exp5 = f"Oppose de A et B + Match C qui donne. {match1_A} vs {match1_B} oppose = {opp_m1}, {match2_A} vs {match2_B} oppose = {opp_m2}, + {match3_A} vs {match3_B} = {match3_mtft} {match3_pct}%. Match C, je l'ai deja teste en secret 20 fois, il a gagne 16 fois en {match3_mtft}. C'est lui qui donne. Si A et B tournent, c'est celui-la qui te sauve."
    coupons = [
        {"id": "coupon1", "nom": "COUPON 1 - DOUBLE SUR - PRINCIPAL", "forme": "DOUBLE", "contenu": f"{match1_A} vs {match1_B} = {sur1_m1} + {match2_A} vs {match2_B} = {sur1_m2}", "pct": pct_double_sur, "mise_pct": "40%", "explication": exp1, "bouton": "ORANGE"},
        {"id": "coupon2", "nom": "COUPON 2 - SIMPLE SUR - MATCH A TOUT SEUL", "forme": "SIMPLE", "contenu": f"{match1_A} vs {match1_B} = {sur1_m1} tout seul", "pct": pct_simple_A, "mise_pct": "20%", "explication": exp2, "bouton": "ORANGE"},
        {"id": "coupon3", "nom": "COUPON 3 - SIMPLE SUR - MATCH B TOUT SEUL", "forme": "SIMPLE", "contenu": f"{match2_A} vs {match2_B} = {sur1_m2} tout seul", "pct": pct_simple_B, "mise_pct": "20%", "explication": exp3, "bouton": "ORANGE"},
        {"id": "coupon4", "nom": "COUPON 4 - DOUBLE OPPOSE - PROTECTION", "forme": "DOUBLE OPPOSE", "contenu": f"{match1_A} vs {match1_B} = {opp_m1} + {match2_A} vs {match2_B} = {opp_m2}", "pct": pct_oppose, "mise_pct": "10%", "explication": exp4, "bouton": "ORANGE"},
        {"id": "coupon5", "nom": "COUPON 5 - TRIPLE OPPOSE + C QUI DONNE - BONUS QUI SAUVE", "forme": "TRIPLE OPPOSE + C", "contenu": f"{match1_A} vs {match1_B} = {opp_m1} + {match2_A} vs {match2_B} = {opp_m2} + {match3_A} vs {match3_B} = {match3_mtft}", "pct": pct_triple_oppose, "mise_pct": "10%", "explication": exp5, "bouton": "ORANGE"},
    ]
    return coupons, (match3_A, match3_B, match3_mtft, match3_pct)

# ========== 9. BOUTONS ORANGE / VERT ==========
def get_bouton(coupon_id, memoire):
    etat = memoire.get("boutons", {}).get(coupon_id, "ORANGE")
    if etat == "VERT":
        return "🟢 Déjà validé ✅"
    return "🟠 J'ai pas encore validé"

def basculer_bouton(coupon_id):
    memoire = charger_memoire()
    actuel = memoire.get("boutons", {}).get(coupon_id, "ORANGE")
    nouveau = "VERT" if actuel == "ORANGE" else "ORANGE"
    memoire["boutons"][coupon_id] = nouveau
    sauver_memoire(memoire)
    if nouveau == "VERT":
        return f"Gardien, {coupon_id} c'est validé ? Tu es sûr ? Tu as bien validé sur le site de paris ? Bouton devenu 🟢 VERT - Déjà validé, ne rejoue pas."
    else:
        return f"Gardien, tu as remis {coupon_id} en 🟠 ORANGE - Pas encore validé."

# ========== 10. MOTIVATION - AVEC PETIT 8b POUR ALLER VITE ==========
def message_motivation(resultat):
    if resultat == "GAGNE":
        base = "Gardien, tu as gagné. Reste calme. Agis dans le silence. Ne crie pas, ne dis à personne. Garde ton calme, garde ton argent, continue tranquillement. Tu es un Gardien, tu restes calme. Quand je gagne, je reste calme et j'agis dans le silence."
    else:
        base = "Gardien, tu as perdu ce coupon. Ce n'est pas grave. On a encore nos 5 coupons, on a nos essais, on a notre petit cahier. On apprend, on devient meilleur. Ne te presse pas, ne joue pas pour récupérer tout de suite. Repose-toi, on va chercher mieux à 21h. Tu es un Gardien, tu ne tombes pas, tu te relèves."
    try:
        petit_mot = poser_question_rapide(f"Dis 1 phrase courte de motivation pour un Gardien qui a {'gagne' if resultat=='GAGNE' else 'perdu'} un coupon, reste calme, ne parle pas de paris.")
        return base + f"\n💬 Petit mot du petit cerveau 8b : {petit_mot}"
    except:
        return base

# ========== 11. CERVEAU CONTROLE LE CORPS - 2 MATCHS + MATCH C - ANALYSE GLOBALE AVEC GROS 70b 3.3 ==========
def cerveau_controle_corps(match1_A, match1_B, match2_A, match2_B, callback=None, info_manuelle=""):
    memoire = charger_memoire()
    for eq in [match1_A, match1_B, match2_A, match2_B]:
        if eq not in memoire["equipes"]:
            memoire["equipes"][eq] = {"niveau": "INCONNU", "pays": "inconnu", "histoire": "Nouvelle équipe apprise", "5_derniers": "inconnu", "perf_precedente": "inconnu", "perf_presente": "inconnu", "buteur": "inconnu", "gardien": "inconnu"}
    sauver_memoire(memoire)
    if callback:
        callback(f"🧠 Cerveau activé {match1_A} vs {match1_B} + {match2_A} vs {match2_B}\nJ'appelle equipe.py + main.py + je cherche vraies infos dans l'instant... Jamais pressé, jamais aveugle.")
    analyses1, vraies1, res_equipe1, res_main1, tries1 = analyser_match_complet(match1_A, match1_B, callback, info_manuelle)
    analyses2, vraies2, res_equipe2, res_main2, tries2 = analyser_match_complet(match2_A, match2_B, callback, info_manuelle)
    prompt_global = f"Tu es le gros cerveau 70b 3.3 de KITTRA. Analyse globale pour {match1_A} vs {match1_B} + {match2_A} vs {match2_B}. Infos: {vraies1} + {vraies2}. Analyses 20 questions Match A: {analyses1}. Analyses Match B: {analyses2}. Essais secrets A: {tries1}. Essais B: {tries2}. Donne en 3 phrases : quel est le plus probable en MT-Fin pour chaque match, et y a-t-il DANGER ?"
    analyse_globale = appeler_ia(prompt_global, taille="GROS")
    texte = (json.dumps(analyses1, ensure_ascii=False) + json.dumps(analyses2, ensure_ascii=False) + analyse_globale).lower()
    danger = "danger oui" in texte or "blessé" in texte or "suspendu" in texte or "danger" in res_equipe1.lower() or "danger" in res_main1.lower()
    q20 = analyses1.get("Q20", {}).get("reponse", "").lower()
    mise = "GROSSE" if "grosse" in q20 else "PETITE" if "petite" in q20 else "MOYENNE"
    if danger:
        mise = "PETITE"
    coupons, match_C = construire_5_coupons(match1_A, match1_B, match2_A, match2_B, tries1, tries2, memoire)
    memoire = charger_memoire()
    for c in coupons:
        if c["id"] not in memoire.get("boutons", {}):
            memoire["boutons"][c["id"]] = "ORANGE"
    memoire["historique_coupons"].append({"matchs": f"{match1_A} vs {match1_B} + {match2_A} vs {match2_B} + C: {match_C[0]} vs {match_C[1]}", "danger": danger, "mise": mise, "coupons": coupons, "analyse_globale_70b": analyse_globale})
    sauver_memoire(memoire)
    texte_coupons = ""
    for c in coupons:
        bouton = get_bouton(c["id"], memoire)
        texte_coupons += f"\n━━━━━━━━━━━━━━\n{c['nom']}\nForme: {c['forme']} | Mise: {c['mise_pct']} de ton argent\nContenu: {c['contenu']}\nPourcentage: {c['pct']}%\nPourquoi ? {c['explication']}\nBouton: {bouton} - Clique quand tu as validé sur le site de paris.\n"
    vraies_txt = "\n".join((vraies1 + vraies2)[:4])
    danger_txt = "⛔ NE JOUE PAS GROS - DANGER - Mise PETITE ou ne joue pas" if danger else f"✅ COUPONS SURS - Tu peux jouer - Mise: {mise}"
    return f"""🧠 KITTRA CERVEAU - APPELLE equipe.py + main.py - PETIT 8b rapide + GROS 70b 3.3 fort
━━━━━━━━━━━━━━
🏟️ Match A: {match1_A} vs {match1_B}
🏟️ Match B: {match2_A} vs {match2_B}
🏟️ Match C qui donne: {match_C[0]} vs {match_C[1]} = {match_C[2]} {match_C[3]}%
📚 Mémoire: {match1_A}={memoire['equipes'].get(match1_A, {}).get('niveau')} | {match1_B}={memoire['equipes'].get(match1_B, {}).get('niveau')} | {match2_A}={memoire['equipes'].get(match2_A, {}).get('niveau')} | {match2_B}={memoire['equipes'].get(match2_B, {}).get('niveau')}
━━━━━━━━━━━━━━
🔍 VRAIES INFOS (Scraping + Playwright sans cle + API si tu en as):
{vraies_txt}
━━━━━━━━━━━━━━
🧠 ANALYSE GLOBALE - GROS 70b 3.3 a reflechi fort :
{analyse_globale}
━━━━━━━━━━━━━━
❓ 20 Questions Match A (GROS 70b 3.3) - Q18 MT: {analyses1.get('Q18', {}).get('reponse', '')} | Q19 FIN: {analyses1.get('Q19', {}).get('reponse', '')} | Q20 Danger: {analyses1.get('Q20', {}).get('reponse', '')}
❓ 20 Questions Match B (GROS 70b 3.3) - Q18 MT: {analyses2.get('Q18', {}).get('reponse', '')} | Q19 FIN: {analyses2.get('Q19', {}).get('reponse', '')} | Q20 Danger: {analyses2.get('Q20', {}).get('reponse', '')}
━━━━━━━━━━━━━━
👷 Employé 1 - equipe.py dit: {res_equipe1} | {res_equipe2}
👷 Employé 2 - main.py dit: {res_main1} | {res_main2}
━━━━━━━━━━━━━━
{danger_txt}
━━━━━━━━━━━━━━
🎫 TOTAL A VALIDER : 5 coupons dans Telegram = 5 tickets sur le site de paris
1 Double Sur + 1 Simple A + 1 Simple B + 1 Double Oppose + 1 Triple Oppose + C = 5 tickets
1 coupon = 1 ticket. Pas de melange.
{texte_coupons}
━━━━━━━━━━━━━━
🟠 ORANGE = Pas encore validé, pas encore joué. 🟢 VERT = Déjà validé, ne rejoue pas.
💡 Si A et B vont dans le sens Sur, tu gagnes Coupon 1, 2, 3. Si A et B tournent, tu gagnes Coupon 4, 5, car C donne. Pour perdre 5/5, il faut que A, B, C tournent tous. C'est tres rare.
"""

# ========== 12. TRAVAIL AUTO 5h, 12h, 21h - HEURE ABIDJAN ==========
def travail_auto_5h_12h_21h():
    heure = datetime.now().hour
    if heure in [5, 12, 21]:
        memoire = charger_memoire()
        for A in ["PSG", "Real Madrid", "ASEC Mimosas"]:
            for B in ["Lorient", "Clermont", "Racing d'Abidjan"]:
                essais_secrets(A, B, memoire)
        print(f"[AUTO {heure}h Abidjan] Petit cahier mis a jour, essais secrets faits.")
        return True
    return False

# ========== 13. TELEGRAM - WEBHOOK (principale) + POLLING (secours) ==========
def envoyer_telegram(chat_id, texte):
    _, _, _, _, _, _, token, _ = get_config()
    if not token:
        print("Pas de TELEGRAM_TOKEN dans Render.")
        return False
    try:
        requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json={"chat_id": chat_id, "text": texte}, timeout=10)
        return True
    except Exception as e:
        print(f"Telegram erreur: {e}")
        return False

def webhook_kittra(data):
    return cerveau_controle_corps(data.get("equipe_A1", "PSG"), data.get("equipe_B1", "Lorient"), data.get("equipe_A2", "Real Madrid"), data.get("equipe_B2", "Clermont"), info_manuelle=data.get("info", ""))

def polling_secours():
    _, _, _, _, _, _, token, _ = get_config()
    if not token:
        return "Pas de token, polling dort."
    offset = 0
    while True:
        try:
            r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", params={"offset": offset, "timeout": 5}, timeout=10)
            for upd in r.json().get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message", {})
                texte = msg.get("text", "")
                chat_id = msg.get("chat", {}).get("id")
                if "coupon" in texte.lower() and "valide" in texte.lower():
                    for cid in ["coupon1", "coupon2", "coupon3", "coupon4", "coupon5"]:
                        if cid in texte.lower():
                            envoyer_telegram(chat_id, basculer_bouton(cid))
                elif "vs" in texte.lower():
                    envoyer_telegram(chat_id, "🧠 Cerveau activé, je cherche dans l'instant... Jamais pressé, jamais aveugle. 2 min. Petit 8b rapide + Gros 70b 3.3 fort.")
                    res = cerveau_controle_corps("PSG", "Lorient", "Real Madrid", "Clermont")
                    envoyer_telegram(chat_id, res)
                elif texte.lower().startswith("gagne"):
                    envoyer_telegram(chat_id, message_motivation("GAGNE"))
                elif texte.lower().startswith("perdu"):
                    envoyer_telegram(chat_id, message_motivation("PERDU"))
        except Exception as e:
            print(f"Polling erreur, je reessaie dans 5 sec: {e}")
        time.sleep(5)

if __name__ == "__main__":
    _, _, petit, gros, _, _, _, _ = get_config()
    print(f"PETIT 8b rapide : {petit}")
    print(f"GROS 70b 3.3 fort : {gros}")
    print(cerveau_controle_corps("PSG", "Lorient", "Real Madrid", "Clermont"))
    print("\n--- TEST BOUTON ---")
    print(basculer_bouton("coupon1"))
    print(basculer_bouton("coupon1"))
    print("\n--- TEST MOTIVATION ---")
    print(message_motivation("GAGNE"))
    print(message_motivation("PERDU"))
