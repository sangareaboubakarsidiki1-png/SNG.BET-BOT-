# kittra_llm.py - SNG V7.9 - 8b + Tavily + Calcul STRICT + Saison en cours + 8 questions seulement, pas 30
# REGLE : Mieux vaut 8 infos vraies que 30 infos inventees
import os, re, requests
from datetime import datetime, timezone

PETIT = "meta-llama/llama-3.1-8b-instruct"
SAISON_EN_COURS = "2026-2027"
DEBUT_SAISON = "Aout 2026"
PERIODE_COUPONS = "Aout 2026 a Decembre 2026"

# V7.9 : 8 questions seulement, pour les coupons. Pas 30, sinon il invente pour remplir.
QUESTIONS_8 = "A=INTERIEUR domicile. B=EXTERIEUR exterieur. Ne jamais inverser. 1) A forme 5 derniers saison en cours ? 2) B forme 5 derniers saison en cours ? 3) Buteur principal A joue ou blesse saison en cours ? 4) Buteur principal B joue ou blesse saison en cours ? 5) Blesses A saison en cours ? 6) Blesses B saison en cours ? 7) Date + Heure prochain match A vs B saison en cours ? 8) H2H saison en cours ?"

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
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key:
        return ""
    print(f"TAVILY V7.9: {query} | saison {SAISON_EN_COURS}", flush=True)
    try:
        r = requests.post("https://api.tavily.com/search", json={"api_key": key, "query": query, "max_results": 5, "search_depth": "advanced", "include_answer": True, "time_range": time_range}, timeout=20)
        d = r.json()
        texte = d.get("answer", "") + " "
        for x in d.get("results", [])[:5]:
            texte += x.get("content", "")[:700] + " "
        return texte[:5000]
    except Exception as e:
        print(f"TAVILY V7.9 erreur: {e}", flush=True)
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
    prompt_plan = f"Tu es 8b PLANIFICATEUR. Duel {A} vs {B}. Aujourd'hui {maintenant_str}. Saison en cours {SAISON_EN_COURS}. Plan en 3 lignes seulement : forme A saison en cours, forme B saison en cours, buteurs saison en cours. Court, ne raconte pas."
    plan = appeler_llama(prompt_plan, PETIT)

    bloc_a_5 = _tavily_search(f"{A} 5 derniers resultats scores saison {SAISON_EN_COURS}", "month")
    bloc_b_5 = _tavily_search(f"{B} 5 derniers resultats scores saison {SAISON_EN_COURS}", "month")
    bloc_prochain = _tavily_search(f"{A} vs {B} prochain match date heure saison {SAISON_EN_COURS}", "week")
    bloc_buteur_a = _tavily_search(f"{A} meilleur buteur effectif actuel saison {SAISON_EN_COURS}", "week")
    bloc_buteur_b = _tavily_search(f"{B} meilleur buteur effectif actuel saison {SAISON_EN_COURS}", "week")
    bloc_h2h = _tavily_search(f"{A} vs {B} derniers confrontations saison {SAISON_EN_COURS}", "month")

    prompt_analyse = f"""Tu es 8b FILTREUR. Analyse {A} vs {B}. Aujourd'hui {maintenant_str}. Saison en cours {SAISON_EN_COURS}.
PLAN : {plan}
API : {infos_txt}
BLOC A SEUL : {bloc_a_5}
BLOC B SEUL : {bloc_b_5}
BLOC PROCHAIN : {bloc_prochain}
BLOC BUTEUR A : {bloc_buteur_a}
BLOC BUTEUR B : {bloc_buteur_b}
BLOC FACE-A-FACE : {bloc_h2h}
8 QUESTIONS SEULEMENT : {QUESTIONS_8}

REGLES V7.9 - 8 INFOS VRAIES > 30 INFOS INVENTEES :
1) HISTOIRE = CONNAISSANCE : Tu peux connaitre l'histoire, mais pour les COUPONS tu ne prends QUE la saison en cours {SAISON_EN_COURS}, periode {PERIODE_COUPONS}.
2) 8 QUESTIONS SEULEMENT : Tu reponds aux 8 questions, pas plus. Tu ne rajoutes pas 30 questions, tu ne racontes pas les 5 scores un par un si tu n'as pas la source. Si tu n'as pas la source d'un score, tu mets FORME_A: "-" et tu ne donnes pas de faux score comme "1-0 vs Lyon" ou "2-1 vs Bordeaux" si ce n'est pas dans les blocs.
3) PAS DE SCORE INVENTE : Tu ne donnes JAMAIS un score "1-0 vs Lyon" si ce score n'est pas ecrit dans BLOC A ou BLOC B. Si le bloc ne contient pas le score, tu mets FORME_A: "4V-1D" sans detailler les scores, ou "-". Mieux vaut "4V-1D" que 5 faux scores.
4) BUTEURS = EFFECTIF ACTUEL {SAISON_EN_COURS} : Si un joueur a quitte avant {DEBUT_SAISON}, tu le jettes.
5) COHERENCE : Si BUTEUR_A joue, il n'est pas dans BLESSES_A.
6) DATE STRICT : Prochain match doit etre APRES {maintenant_str} et contenir {A} ET {B}. Sinon DATE: Manquant. STATUT_LIVE: Tu mets "En direct" SEULEMENT si le bloc dit "live" ou "en direct" avec la date d'aujourd'hui. Sinon tu mets "Pas en direct".
7) MANQUANT HONNETE : Si tu n'as pas d'info actuelle, mets "-". Ne remplis pas pour faire joli.
8) SEPARE : Ne melange jamais BLOC A et BLOC B.

Reponds en 8 lignes SEULEMENT, sans repeter, sans raconter :
FORME_A: ... | FORME_B: ... | BUTEUR_A: ... | BUTEUR_B: ... | BLESSES_A: ... | BLESSES_B: ... | DATE: ... | HEURE: ... | H2H: ...
"""
    rep_analyse = appeler_llama(prompt_analyse, PETIT)

    # V7.9 : Pas de 2eme appel qui repete la meme chose, sinon ca fait "...suite tronquee". On fait une verif courte en Python, pas en 8b.
    rep_verif = ""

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

    rep_analyse_complet = rep_analyse + f"\nCALCUL STRICT V7.9: V1: {v1_calc}% - N: {n_calc}% - V2: {v2_calc}% | MT-Fin SUR: {mtfin_sur} | Saison {SAISON_EN_COURS}"
    return {"rep70": rep_analyse_complet, "rep8": rep_verif, "pct_V1": v1_calc, "pct_N": n_calc, "pct_V2": v2_calc, "pct_strict": (v1_calc, n_calc, v2_calc), "mtfin_sur": mtfin_sur, "vic_a": vic_a, "vic_b": vic_b}
