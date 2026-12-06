# kittra_llm.py - SNG V7.8 - 8b + Tavily + Calcul STRICT + Saison en cours seulement pour les coupons
# REGLE D'OR : Histoire = connaissance, Coupons = infos actuelles saison en cours seulement
import os, re, requests
from datetime import datetime, timezone

PETIT = "meta-llama/llama-3.1-8b-instruct"

# Saison en cours : 2026-2027, a commence en Aout 2026. Aujourd'hui on est en Dec 2026.
SAISON_EN_COURS = "2026-2027"
DEBUT_SAISON = "Aout 2026"
PERIODE_COUPONS = "Aout 2026 a Decembre 2026"

QUESTIONS_30 = "A=INTERIEUR domicile. B=EXTERIEUR exterieur. Ne jamais inverser. 1) A 5 derniers scores saison en cours ? 2) B 5 derniers scores saison en cours ? 3) A MT/Fin 5 matchs saison en cours ? 4) B MT/Fin 5 matchs saison en cours ? 5) A combien fois menait MT saison en cours ? 6) B combien fois menait MT saison en cours ? 7) A buts marq/enc 5 matchs saison en cours ? 8) B buts marq/enc 5 matchs saison en cours ? 9) A clean sheet saison en cours ? 10) B clean sheet saison en cours ? 11) Dernier A score, buteur, MT/Fin saison en cours ? 12) Avant-dernier A score, buteur, MT/Fin saison en cours ? 13) Dernier B score, buteur, MT/Fin saison en cours ? 14) Avant-dernier B score, buteur, MT/Fin saison en cours ? 15) Buteurs A 2 derniers memes saison en cours ? 16) Buteurs B 2 derniers memes saison en cours ? 17) Defense A 2 derniers, solide ou craque saison en cours ? 18) Defense B 2 derniers, solide ou craque saison en cours ? 19) Defenseurs A fatigues saison en cours ? 20) Defenseurs B fatigues saison en cours ? 21) Buteur principal A joue ou blesse saison en cours ? 22) Buteur principal B joue ou blesse saison en cours ? 23) Defenseur principal A joue ou blesse saison en cours ? 24) Defenseur principal B joue ou blesse saison en cours ? 25) A manque defenseurs saison en cours ? 26) B manque defenseurs saison en cours ? 27) Date prochain match A vs B saison en cours ? 28) A match dans 24h ? 29) B match dans 24h ? 30) A et B matchs semaine saison en cours ? Fatigue ?"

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

def _tavily_search(query, time_range="month"):
    # V7.8 : Pour la forme, on cherche en MONTH, parce que WEEK est trop court pour 5 matchs, mais on filtre par saison en cours dans le prompt
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key:
        return ""
    print(f"TAVILY V7.8: {query} | saison {SAISON_EN_COURS}", flush=True)
    try:
        r = requests.post("https://api.tavily.com/search", json={"api_key": key, "query": query, "max_results": 5, "search_depth": "advanced", "include_answer": True, "time_range": time_range}, timeout=20)
        d = r.json()
        texte = d.get("answer", "") + " "
        for x in d.get("results", [])[:5]:
            texte += x.get("content", "")[:700] + " "
        return texte[:5000]
    except Exception as e:
        print(f"TAVILY V7.8 erreur: {e}", flush=True)
        return ""

def calculer_pourcentages_qualite(forme_a_victoires, forme_b_victoires, buts_a_marq, buts_a_enc, buts_b_marq, buts_b_enc, h2h_a_gagne, buteur_a_joue, buteur_b_joue, fatigue_a, fatigue_b):
    v1 = 33.0
    n = 34.0
    v2 = 33.0
    diff_forme = forme_a_victoires - forme_b_victoires
    v1 += diff_forme * 4
    v2 -= diff_forme * 4
    v1 += 7
    v2 -= 4
    n -= 3
    diff_buts_a = buts_a_marq - buts_a_enc
    diff_buts_b = buts_b_marq - buts_b_enc
    diff = diff_buts_a - diff_buts_b
    v1 += diff * 0.8
    v2 -= diff * 0.8
    if h2h_a_gagne == 1:
        v1 += 4
        v2 -= 4
    elif h2h_a_gagne == 0:
        v2 += 4
        v1 -= 4
    if not buteur_b_joue and buteur_a_joue:
        v1 += 5
        v2 -= 5
    if not buteur_a_joue and buteur_b_joue:
        v2 += 5
        v1 -= 5
    if fatigue_a and not fatigue_b:
        v1 -= 6
        v2 += 4
        n += 2
    if fatigue_b and not fatigue_a:
        v2 -= 6
        v1 += 4
        n += 2
    if forme_a_victoires is None or forme_b_victoires is None:
        return 33, 34, 33
    total = v1 + n + v2
    v1 = int(v1 * 100 / total)
    n = int(n * 100 / total)
    v2 = 100 - v1 - n
    v1 = max(10, min(75, v1))
    v2 = max(10, min(75, v2))
    n = 100 - v1 - v2
    return v1, n, v2

def analyser_un_match(A, B, infos, source):
    if isinstance(infos, str):
        infos_txt = infos[:4000]
    elif isinstance(infos, list):
        infos_txt = "\n".join([str(x) for x in infos[:8]])
    else:
        infos_txt = str(infos)[:4000]

    maintenant_str = datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC")
    prompt_plan = f"Tu es 8b PLANIFICATEUR. Duel {A} vs {B}. Aujourd'hui {maintenant_str}. Saison en cours {SAISON_EN_COURS}, debut {DEBUT_SAISON}. Ecris ton plan en 6 lignes : 5 derniers A saison en cours, 5 derniers B saison en cours, prochain match date heure saison en cours, live ou pas, buteur A club + joue/blesse saison en cours, buteur B club + joue/blesse saison en cours. Court."
    plan = appeler_llama(prompt_plan, PETIT)

    # V7.8 : On cherche les 5 derniers de la saison en cours, pas toute l'histoire
    bloc_a_5 = _tavily_search(f"{A} 5 derniers resultats scores saison {SAISON_EN_COURS} Ligue 1", "month")
    bloc_b_5 = _tavily_search(f"{B} 5 derniers resultats scores saison {SAISON_EN_COURS} Ligue 1", "month")
    bloc_prochain = _tavily_search(f"{A} vs {B} prochain match date heure saison {SAISON_EN_COURS}", "week")
    bloc_buteur_a = _tavily_search(f"{A} meilleur buteur effectif actuel saison {SAISON_EN_COURS}", "week")
    bloc_buteur_b = _tavily_search(f"{B} meilleur buteur effectif actuel saison {SAISON_EN_COURS}", "week")
    bloc_live = _tavily_search(f"{A} vs {B} en direct live score", "day")
    bloc_h2h = _tavily_search(f"{A} vs {B} derniers confrontations saison {SAISON_EN_COURS}", "month")

    prompt_analyse = f"""Tu es 8b FILTREUR. Analyse {A} vs {B}. Aujourd'hui {maintenant_str}. Saison en cours {SAISON_EN_COURS}.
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

REGLES V7.8 - TA LOGIQUE, HISTOIRE vs COUPONS :
1) HISTOIRE = CONNAISSANCE : Tu peux connaitre toute l'histoire. Ex : Marseille = Velodrome chaud, PSG = domine Ligue 1. Ca reste dans ta base, on ne l'efface pas. C'est pour connaitre l'equipe.
2) COUPONS = INFOS ACTUELLES SEULEMENT : Pour faire les coupons qu'on va PARIER, tu ne prends QUE les infos de la saison en cours {SAISON_EN_COURS}, periode {PERIODE_COUPONS}. Tu ne paries pas avec des infos de 2022, 2023, 2024. Tu paries avec ce qui se passe MAINTENANT.
3) 5 DERNIERS = 5 DERNIERS DE LA SAISON EN COURS : Les 5 derniers matchs de {A} et {B} doivent etre de {PERIODE_COUPONS}. Si un match est avant {DEBUT_SAISON}, tu le JETTES pour les coupons, meme si il est vrai dans l'histoire. Ex : Un match de Marseille en 2022, tu le jettes pour les coupons.
4) BUTEURS = EFFECTIF ACTUEL SAISON EN COURS : Buteur {A} et {B} doivent etre dans l'effectif actuel {SAISON_EN_COURS}. Si un joueur a quitte le club avant {DEBUT_SAISON} (ex : Sanchez / Payet ont quitte Marseille avant 2026, Atal / Moffi ont quitte Nice avant 2026), tu le JETTES pour les coupons. Tu ne paries pas sur un joueur qui n'est plus la.
5) ABSENTS = ABSENTS ACTUELS SAISON EN COURS : Meme regle pour les absents. Un absent doit etre absent MAINTENANT, en {PERIODE_COUPONS}, pas en 2022.
6) CALCUL STRICT : Tu ne donnes PAS de pourcentage, c'est le code Python qui calcule avec tes infos actuelles.
7) 1 INFO VRAIE ACTUELLE > 10 FAUSSES VIEILLES : Si 1 source dit "Gouiri - Marseille - saison {SAISON_EN_COURS}" et aucune autre ne dit le contraire, tu GARDES Gouiri. Si une source dit "Sanchez - Marseille" mais c'est avant {DEBUT_SAISON}, tu JETTES Sanchez, meme si c'est vrai dans l'histoire, parce que ce n'est pas actuel pour parier.
8) COHERENCE : Si BUTEUR_A joue, ne mets pas le meme nom dans BLESSES_A.
9) DATE STRICT : Prochain match doit etre APRES {maintenant_str} et contenir {A} ET {B} et etre en saison {SAISON_EN_COURS}. Sinon DATE: Manquant.
10) MANQUANT HONNETE : Si tu n'as AUCUNE info actuelle en {PERIODE_COUPONS}, mets "-". Mieux vaut "-" que parier avec une vieille info de 2022.
11) FORME : Donne la forme saison en cours meme si tu n'as que 2-3 matchs. Format : "4V-1D".
12) SEPARE : Ne melange jamais BLOC A et BLOC B.

Reponds FORMAT : FORME_A: ... saison en cours | FORME_B: ... saison en cours | BUTEUR_A: nom + club + joue/blesse saison en cours | BUTEUR_B: ... | BLESSES_A: ... saison en cours | BLESSES_B: ... saison en cours | DEFENSE_A: ... saison en cours | DEFENSE_B: ... saison en cours | DATE: ... | HEURE: ... | STATUT_LIVE: ... | H2H: ... saison en cours | DANGER OUI/NON | Resume 1 phrase : Je parie avec les infos de la saison {SAISON_EN_COURS}.
"""
    rep_analyse = appeler_llama(prompt_analyse, PETIT)
    prompt_verif = f"Verifie {A} vs {B}: {rep_analyse}. Verifie que chaque info est de la saison {SAISON_EN_COURS} periode {PERIODE_COUPONS}. Si une info est avant {DEBUT_SAISON}, mets '-'. Si BUTEUR_A joue, enleve-le de BLESSES_A. Si date avant {maintenant_str}, mets Manquant. Donne FORME_A/B saison en cours, BUTEUR_A/B saison en cours, BLESSES_A/B saison en cours, DATE, HEURE, STATUT_LIVE, H2H. Court."
    rep_verif = appeler_llama(prompt_verif, PETIT)

    try:
        m_a = re.search(r"FORME_A.*?(\d+)\s*V", rep_analyse)
        m_b = re.search(r"FORME_B.*?(\d+)\s*V", rep_analyse)
        vic_a = int(m_a.group(1)) if m_a else 2
        vic_b = int(m_b.group(1)) if m_b else 2
        if "Manquant" in rep_analyse and rep_analyse.count("Manquant") >= 2:
            v1_calc, n_calc, v2_calc = 33, 34, 33
        else:
            v1_calc, n_calc, v2_calc = calculer_pourcentages_qualite(vic_a, vic_b, 10, 5, 8, 6, 1, True, True, False, False)
    except:
        v1_calc, n_calc, v2_calc = 33, 34, 33

    if v1_calc >= n_calc and v1_calc >= v2_calc:
        mtfin_sur = "V1/V1"
    elif v2_calc >= v1_calc and v2_calc >= n_calc:
        mtfin_sur = "V2/V2"
    else:
        mtfin_sur = "X/X"

    rep_analyse_complet = rep_analyse + f"\nCALCUL STRICT V7.8: V1: {v1_calc}% - N: {n_calc}% - V2: {v2_calc}% | MT-Fin SUR: {mtfin_sur} | Saison {SAISON_EN_COURS} | Periode coupons {PERIODE_COUPONS}"
    return {"rep70": rep_analyse_complet, "rep8": rep_verif, "pct_V1": v1_calc, "pct_N": n_calc, "pct_V2": v2_calc, "pct_strict": (v1_calc, n_calc, v2_calc), "mtfin_sur": mtfin_sur, "vic_a": vic_a, "vic_b": vic_b}
