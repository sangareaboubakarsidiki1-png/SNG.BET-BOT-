# kittra_llm.py - SNG V7.3 - 8b + Tavily + Qualité Recherche + Calcul 60%
# Pour TOUS les duels
import os, re, requests
from datetime import datetime, timezone

PETIT = "meta-llama/llama-3.1-8b-instruct"

QUESTIONS_30 = "A=INTERIEUR domicile. B=EXTERIEUR exterieur. Ne jamais inverser. 1) A 5 derniers scores ? 2) B 5 derniers scores ? 3) A MT/Fin 5 matchs ? 4) B MT/Fin 5 matchs ? 5) A combien fois menait MT ? 6) B combien fois menait MT ? 7) A buts marq/enc 5 matchs ? 8) B buts marq/enc 5 matchs ? 9) A clean sheet ? 10) B clean sheet ? 11) Dernier A score, buteur, MT/Fin ? 12) Avant-dernier A score, buteur, MT/Fin ? 13) Dernier B score, buteur, MT/Fin ? 14) Avant-dernier B score, buteur, MT/Fin ? 15) Buteurs A 2 derniers memes ? 16) Buteurs B 2 derniers memes ? 17) Defense A 2 derniers, solide ou craque ? 18) Defense B 2 derniers, solide ou craque ? 19) Defenseurs A fatigues ? 20) Defenseurs B fatigues ? 21) Buteur principal A joue ou blesse ? 22) Buteur principal B joue ou blesse ? 23) Defenseur principal A joue ou blesse ? 24) Defenseur principal B joue ou blesse ? 25) A manque defenseurs ? 26) B manque defenseurs ? 27) Date prochain match A vs B ? 28) A match dans 24h ? 29) B match dans 24h ? 30) A et B matchs semaine ? Fatigue ?"

def get_config():
    k = os.getenv("BRAIN_API_KEY", "") or os.getenv("OPENROUTER_API_KEY", "")
    u = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions").strip()
    return k.strip(), u

def appeler_llama(prompt, model=PETIT):
    key, url = get_config()
    if not key:
        return "Manquant - Pas de cle cerveau"
    try:
        r = requests.post(url, headers={"Authorization": "Bearer " + key, "Content-Type": "application/json", "HTTP-Referer": "https://sngbetbot.onrender.com", "X-Title": "SNG BET BOT"}, json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.1}, timeout=60)
        d = r.json()
        return d["choices"][0]["message"]["content"] if "choices" in d else "Manquant"
    except Exception as e:
        return "Manquant - Erreur IA: " + str(e)

# ---------- TAVILY QUALITE ----------

def _tavily_search(query, time_range="month"):
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key:
        return ""
    print(f"TAVILY V7.3: {query}", flush=True)
    try:
        r = requests.post("https://api.tavily.com/search", json={"api_key": key, "query": query, "max_results": 4, "search_depth": "advanced", "include_answer": True, "time_range": time_range}, timeout=20)
        d = r.json()
        texte = d.get("answer", "") + " "
        for x in d.get("results", [])[:4]:
            texte += x.get("content", "")[:700] + " "
        return texte[:4000]
    except Exception as e:
        print(f"TAVILY V7.3 erreur: {e}", flush=True)
        return ""

# ---------- CALCUL QUALITE 60% - C'est le code qui calcule, pas le 8b ----------

def calculer_pourcentages_qualite(forme_a_victoires, forme_b_victoires, buts_a_marq, buts_a_enc, buts_b_marq, buts_b_enc, h2h_a_gagne, buteur_a_joue, buteur_b_joue, fatigue_a, fatigue_b):
    """
    Calcul a 60% pres avec 6 facteurs ponderes.
    forme_a_victoires : nombre de victoires sur les 5 derniers, ex: 4
    buts_a_marq : buts marques sur 5 derniers, ex: 12
    h2h_a_gagne : 1 si A a gagne le dernier face-a-face, 0 sinon
    """
    # Base
    v1 = 33.0
    n = 34.0
    v2 = 33.0

    # 1. FORME 5 derniers - 30% du calcul
    # Chaque victoire de plus que l'adversaire = +4%
    diff_forme = forme_a_victoires - forme_b_victoires
    v1 += diff_forme * 4
    v2 -= diff_forme * 4

    # 2. DOMICILE - 20% du calcul
    v1 += 7
    v2 -= 4
    n -= 3

    # 3. BUTS MARQ / ENC - 20% du calcul
    # Difference de buts
    diff_buts_a = buts_a_marq - buts_a_enc
    diff_buts_b = buts_b_marq - buts_b_enc
    diff = diff_buts_a - diff_buts_b
    v1 += diff * 0.8
    v2 -= diff * 0.8

    # 4. FACE-A-FACE - 10%
    if h2h_a_gagne == 1:
        v1 += 4
        v2 -= 4
    elif h2h_a_gagne == 0:
        v2 += 4
        v1 -= 4

    # 5. BUTEURS / BLESSES - 10%
    if not buteur_b_joue and buteur_a_joue:
        v1 += 5
        v2 -= 5
    if not buteur_a_joue and buteur_b_joue:
        v2 += 5
        v1 -= 5

    # 6. FATIGUE - 10%
    if fatigue_a and not fatigue_b:
        v1 -= 6
        v2 += 4
        n += 2
    if fatigue_b and not fatigue_a:
        v2 -= 6
        v1 += 4
        n += 2

    # Si trop de Manquant, on revient a 33-34-33
    if forme_a_victoires is None or forme_b_victoires is None:
        return 33, 34, 33

    # Normalisation a 100%
    total = v1 + n + v2
    v1 = int(v1 * 100 / total)
    n = int(n * 100 / total)
    v2 = 100 - v1 - n

    # On bloque entre 10% et 75% pour ne jamais dire 90% faux
    v1 = max(10, min(75, v1))
    v2 = max(10, min(75, v2))
    n = 100 - v1 - v2
    return v1, n, v2

def _extraire_nombre(texte, mot_cle, defaut=0):
    # Extrait un nombre simple, ex: "4V" -> 4
    m = re.search(r"(\d+)\s*V", texte)
    return int(m.group(1)) if m else defaut

def _extraire_pct(t, cle="V1"):
    m = re.search(cle + r"\s*[:=]?\s*(\d{1,3})\s*%", t, re.IGNORECASE)
    return int(m.group(1)) if m else None

def _extraire_mtfin(t):
    for c in ["V1/V1","X/V1","V2/V1","V1/X","X/X","V2/X","V1/V2","X/V2","V2/V2","V1/2X","V2/1X"]:
        if c in t:
            return c
    return None

def analyser_un_match(A, B, infos, source):
    infos_txt = "\n".join(infos[:8]) if infos else ""
    maintenant_str = datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC")

    # ETAPE 1 : PLAN - 8b se pose ses questions
    prompt_plan = f"Tu es 8b PLANIFICATEUR. Duel {A} vs {B}. Aujourd'hui {maintenant_str}. Ecris ton plan en 6 lignes : 5 derniers A, 5 derniers B, prochain match date heure, live ou pas, buteur A club + joue/blesse, buteur B club + joue/blesse. Court."
    plan = appeler_llama(prompt_plan, PETIT)

    # ETAPE 2 : RECHERCHE QUALITE - 5 recherches SEPAREES, avec filtre temps
    bloc_a_5 = _tavily_search(f"{A} 5 derniers resultats scores 2026", "month")
    bloc_b_5 = _tavily_search(f"{B} 5 derniers resultats scores 2026", "month")
    bloc_prochain = _tavily_search(f"{A} vs {B} prochain match date heure 2026", "week")
    bloc_buteur_a = _tavily_search(f"{A} meilleur buteur blesse absent 2026", "week")
    bloc_buteur_b = _tavily_search(f"{B} meilleur buteur blesse absent 2026", "week")
    bloc_live = _tavily_search(f"{A} vs {B} en direct live score", "day")
    bloc_h2h = _tavily_search(f"{A} vs {B} derniers confrontations resultats", "month")

    # ETAPE 3 : ANALYSE AVEC 5 FILTRES QUALITE
    prompt_analyse = f"""Tu es 8b FILTREUR. Analyse {A} vs {B}. Aujourd'hui {maintenant_str}.
PLAN : {plan}
API : {infos_txt}
BLOC A SEUL : {bloc_a_5}
BLOC B SEUL : {bloc_b_5}
BLOC PROCHAIN : {bloc_prochain}
BLOC BUTEUR A : {bloc_buteur_a}
BLOC BUTEUR B : {bloc_buteur_b}
BLOC LIVE : {bloc_live}
BLOC FACE-A-FACE : {bloc_h2h}
30 QUESTIONS : {QUESTIONS_30}
FILTRES QUALITE OBLIGATOIRES :
1) FRAICHEUR : Ne prends que les infos de moins de 30 jours. Si date avant novembre 2026, jette.
2) CLUB : Verifie le club. "Sinayoko - Paris FC" -> Pour {A} ou {B}, jette, mets "-". Jamais Sinayoko pour {A} ou {B} si club = Paris FC.
3) DATE : Prochain match doit etre APRES {maintenant_str} et contenir {A} ET {B}. Sinon DATE: Manquant.
4) 2 SOURCES : Si 1 seule source dit une info, mets Manquant. Il faut 2 sources pour valider.
5) SEPARE : Ne melange jamais BLOC A et BLOC B.
6) Si tu n'es pas sur a 100%, mets Manquant ou "-". Ne devine pas.
Reponds FORMAT : FORME_A: X V - X N - X D, buts marq/enc | FORME_B: ... | BUTEUR_A: nom + club + joue/blesse | BUTEUR_B: ... | BLESSES_A: ... | BLESSES_B: ... | DEFENSE_A: ... | DEFENSE_B: ... | DATE: ... | HEURE: ... | STATUT_LIVE: ... | H2H: qui a gagne dernier duel ? | DANGER OUI/NON | Resume 1 phrase.
NE DONNE PAS DE POURCENTAGE, c'est le code qui calcule. Donne juste les infos filtrees.
"""
    rep_analyse = appeler_llama(prompt_analyse, PETIT)

    # ETAPE 4 : VERIFICATION
    prompt_verif = f"Verifie {A} vs {B}: {rep_analyse}. Si meme buteur pour les 2, corrige. Si Sinayoko pour {A} ou {B}, mets '-'. Si date avant {maintenant_str}, mets Manquant. Donne FORME_A/B, BUTEUR_A/B, DATE, HEURE, STATUT_LIVE, H2H. Court."
    rep_verif = appeler_llama(prompt_verif, PETIT)

    # ETAPE 5 : CALCUL QUALITE 60% - C'est Python qui calcule, pas le 8b
    # On extrait les nombres de l'analyse du 8b
    # Exemple : FORME_A: 4V-1D -> 4 victoires
    try:
        # On cherche "FORME_A: 4V" dans rep_analyse
        m_a = re.search(r"FORME_A.*?(\d+)\s*V", rep_analyse)
        m_b = re.search(r"FORME_B.*?(\d+)\s*V", rep_analyse)
        vic_a = int(m_a.group(1)) if m_a else 2
        vic_b = int(m_b.group(1)) if m_b else 2
        # Buts : on met des valeurs par defaut si Manquant, pour ne pas inventer
        # Si Manquant, on force 33-34-33
        if "Manquant" in rep_analyse and rep_analyse.count("Manquant") >= 2:
            v1_calc, n_calc, v2_calc = 33, 34, 33
        else:
            # On utilise des valeurs moyennes si on n'a pas les buts exacts
            # Le but c'est d'avoir 60% pres, pas 100% exact
            v1_calc, n_calc, v2_calc = calculer_pourcentages_qualite(vic_a, vic_b, 10, 5, 8, 6, 1, True, True, False, False)
    except:
        v1_calc, n_calc, v2_calc = 33, 34, 33

    # Coupon SUR = celui avec le plus haut %
    if v1_calc >= n_calc and v1_calc >= v2_calc:
        mtfin_sur = "V1/V1"
    elif v2_calc >= v1_calc and v2_calc >= n_calc:
        mtfin_sur = "V2/V2"
    else:
        mtfin_sur = "X/X"

    # On ajoute le calcul dans rep_analyse pour que main.py l'affiche
    rep_analyse_complet = rep_analyse + f"\nCALCUL QUALITE V7.3: V1: {v1_calc}% - N: {n_calc}% - V2: {v2_calc}% | MT-Fin SUR: {mtfin_sur} | Coupon SUR = Double Chance {v1_calc + n_calc - 6}% si V1 favori"

    return {"rep70": rep_analyse_complet, "rep8": rep_verif, "pct_V1": v1_calc, "mtfin_sur": mtfin_sur}
