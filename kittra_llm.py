# kittra_llm.py - SNG V8.2 - 8b + Tavily + Calcul STRICT + Saison en cours + 8 questions + FORME = RESULTATS + 2 SOURCES + AUTONOME + FIX equipes
# FIX V8.2 : return doit contenir "equipes": [A, B], sinon main.py plante avec Erreur: 'equipes'
import os, re, requests
from datetime import datetime, timezone

try:
    from kittra_apprentissage import enregistrer_prediction, ajouter_erreur_club, charger_memoire
    APPRENTISSAGE_OK = True
except:
    APPRENTISSAGE_OK = False

PETIT = "meta-llama/llama-3.1-8b-instruct"
SAISON_EN_COURS = "2026-2027"
DEBUT_SAISON = "Aout 2026"
PERIODE_COUPONS = "Aout 2026 a Decembre 2026"

QUESTIONS_8 = "A=INTERIEUR domicile. B=EXTERIEUR exterieur. Ne jamais inverser. 1) A FORME = RESULTATS 5 derniers saison en cours, format 4V-1D, JAMAIS formation 4-3-3 ou 4-2-3-1 ? 2) B FORME = RESULTATS 5 derniers saison en cours, format 4V-1D, JAMAIS formation 4-3-3 ou 4-2-3-1 ? 3) Buteur principal A joue ou blesse saison en cours, club = A seulement ? 4) Buteur principal B joue ou blesse saison en cours, club = B seulement ? 5) Blesses A saison en cours, club = A seulement ? 6) Blesses B saison en cours, club = B seulement ? 7) Date + Heure prochain match A vs B saison en cours ? 8) H2H saison en cours ?"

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
    print(f"TAVILY V8.2: {query} | saison {SAISON_EN_COURS}", flush=True)
    try:
        r = requests.post("https://api.tavily.com/search", json={"api_key": key, "query": query, "max_results": 5, "search_depth": "advanced", "include_answer": True, "time_range": time_range}, timeout=20)
        d = r.json()
        texte = d.get("answer", "") + " "
        for x in d.get("results", [])[:5]:
            texte += x.get("content", "")[:700] + " "
        return texte[:5000]
    except Exception as e:
        print(f"TAVILY V8.2 erreur: {e}", flush=True)
        return ""

def calculer_pourcentages_qualite(forme_a_victoires, forme_b_victoires, buts_a_marq, buts_a_enc, buts_b_marq, buts_b_enc, h2h_a_gagne, buteur_a_joue, buteur_b_joue, fatigue_a, fatigue_b):
    poids_domicile = 7
    try:
        if APPRENTISSAGE_OK:
            mem = charger_memoire()
            poids_domicile = mem["stats"]["poids_actuels"].get("domicile", 7)
    except:
        poids_domicile = 7
    v1 = 33.0
    n = 34.0
    v2 = 33.0
    diff_forme = forme_a_victoires - forme_b_victoires
    v1 += diff_forme * 4
    v2 -= diff_forme * 4
    v1 += poids_domicile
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
    erreurs_passees = ""
    try:
        if APPRENTISSAGE_OK:
            mem = charger_memoire()
            erreurs_passees = ", ".join(mem["stats"].get("erreurs_club", [])[:5])
    except:
        erreurs_passees = ""

    prompt_plan = f"Tu es 8b PLANIFICATEUR. Duel {A} vs {B}. Aujourd'hui {maintenant_str}. Saison {SAISON_EN_COURS}. Erreurs passees a ne plus refaire : {erreurs_passees}. Plan en 3 lignes : FORME A = RESULTATS format 4V-1D, FORME B = RESULTATS format 4V-1D, buteurs saison en cours. JAMAIS formation 4-3-3. Court."
    plan = appeler_llama(prompt_plan, PETIT)

    bloc_a_5 = _tavily_search(f"{A} 5 derniers resultats scores saison {SAISON_EN_COURS} championnat en cours", "month")
    bloc_b_5 = _tavily_search(f"{B} 5 derniers resultats scores saison {SAISON_EN_COURS} championnat en cours", "month")
    bloc_prochain = _tavily_search(f"{A} vs {B} prochain match date heure saison {SAISON_EN_COURS}", "week")
    bloc_buteur_a = _tavily_search(f"{A} meilleur buteur effectif actuel saison {SAISON_EN_COURS}", "week")
    bloc_buteur_b = _tavily_search(f"{B} meilleur buteur effectif actuel saison {SAISON_EN_COURS}", "week")
    bloc_h2h = _tavily_search(f"{A} vs {B} derniers confrontations saison {SAISON_EN_COURS}", "month")

    prompt_analyse = f"""Tu es 8b FILTREUR. Analyse {A} vs {B}. Aujourd'hui {maintenant_str}. Saison {SAISON_EN_COURS}.
PLAN : {plan}
API (Source 1) : {infos_txt}
TAVILY (Source 2) BLOC A : {bloc_a_5}
BLOC B : {bloc_b_5}
BLOC PROCHAIN : {bloc_prochain}
BLOC BUTEUR A : {bloc_buteur_a}
BLOC BUTEUR B : {bloc_buteur_b}
BLOC H2H : {bloc_h2h}
ERREURS PASSEES A NE PLUS REFAIRE : {erreurs_passees}
8 QUESTIONS : {QUESTIONS_8}

REGLES V8.2 - BIEN CORRIGE + ANTI-PIEGE BOOKMAKER :
1) HISTOIRE = CONNAISSANCE : Tu connais l'histoire, mais pour les COUPONS tu ne prends QUE saison {SAISON_EN_COURS}, periode {PERIODE_COUPONS}.
2) 2 SOURCES D'ACCORD, SINON "-" : Si API (Source 1) et TAVILY (Source 2) disent la meme chose, ex : les 2 disent "Mbappe joue", tu GARDES. Si API dit "Mbappe joue" et TAVILY dit "Mbappe blesse", tu mets "-", tu ne choisis pas au hasard, tu ne paries pas sur une rumeur.
3) COTES NE SONT PAS PROBABILITES : Tu ne calcules JAMAIS avec les cotes des bookmakers, elles ont une marge. C'est Python qui calcule avec la FORME, pas avec les cotes.
4) FORME = RESULTATS, PAS FORMATION : FORME_A et FORME_B au format "4V-1D". JAMAIS "4-2-3-1", JAMAIS "4-3-3". Si tu mets une formation, c'est FAUX.
5) 5 DERNIERS = 5 DERNIERS DE LA SAISON EN COURS, championnat en cours seulement. Si avant {DEBUT_SAISON}, tu JETTES.
6) PAS DE SCORE INVENTE : Jamais de score "1-0 vs Lyon" si pas dans les blocs. Tu mets juste "4V-1D".
7) BUTEURS + ABSENTS = CLUB STRICT : Buteur {A} doit etre effectif {A}. Buteur {B} doit etre effectif {B}. Absent {A} doit etre effectif {A}. Absent {B} doit etre effectif {B}. Ex : Konate = Liverpool, JAMAIS Real Madrid. Sinayoko = Paris FC, JAMAIS Marseille. Sanchez / Payet ont quitte Marseille, Atal / Moffi ont quitte Nice, tu JETTES. Si tu n'es pas sur du club, tu mets "-".
8) COHERENCE : Si BUTEUR_A joue, pas dans BLESSES_A.
9) DATE STRICT : Prochain match APRES {maintenant_str} et contient {A} ET {B} et saison {SAISON_EN_COURS}. Sinon Manquant. STATUT_LIVE : "En direct" seulement si bloc dit "live" avec date d'aujourd'hui, sinon "Pas en direct".
10) MANQUANT HONNETE : Si pas d'info actuelle, "-".
11) SEPARE : Ne melange jamais BLOC A et BLOC B.

Reponds en 8 lignes SEULEMENT, sans repeter, sans formation :
FORME_A: ... | FORME_B: ... | BUTEUR_A: ... | BUTEUR_B: ... | BLESSES_A: ... | BLESSES_B: ... | DATE: ... | HEURE: ... | H2H: ...
"""
    rep_analyse = appeler_llama(prompt_analyse, PETIT)
    rep_verif = ""

    try:
        if re.search(r"FORME_A\s*:\s*4-\d-\d", rep_analyse):
            rep_analyse = re.sub(r"FORME_A\s*:\s*4-\d-\d-\d", "FORME_A: -", rep_analyse)
            rep_analyse = re.sub(r"FORME_A\s*:\s*4-\d-\d", "FORME_A: -", rep_analyse)
        if re.search(r"FORME_B\s*:\s*4-\d-\d", rep_analyse):
            rep_analyse = re.sub(r"FORME_B\s*:\s*4-\d-\d-\d", "FORME_B: -", rep_analyse)
            rep_analyse = re.sub(r"FORME_B\s*:\s*4-\d-\d", "FORME_B: -", rep_analyse)
        if "Konat" in rep_analyse and ("Real" in A or "Real" in B):
            rep_analyse = rep_analyse.replace("Ibrahima Konaté", "-").replace("Konaté", "-").replace("Konate", "-")
            if APPRENTISSAGE_OK:
                ajouter_erreur_club("Konate", "Real Madrid", "Liverpool")
    except Exception:
        pass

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

    try:
        if APPRENTISSAGE_OK:
            b_a = "Gouiri" if "Gouiri" in rep_analyse else ("Mbappe" if "Mbapp" in rep_analyse else "-")
            b_b = "Wahi" if "Wahi" in rep_analyse else ("Raphinha" if "Raphinha" in rep_analyse else "-")
            enregistrer_prediction(A, B, maintenant_str[:11], v1_calc, n_calc, v2_calc, f"{vic_a}V", f"{vic_b}V", b_a, b_b, "-", "-")
    except:
        pass

    rep_analyse_complet = rep_analyse + f"\nCALCUL STRICT V8.2: V1: {v1_calc}% - N: {n_calc}% - V2: {v2_calc}% | MT-Fin SUR: {mtfin_sur} | Saison {SAISON_EN_COURS} | FORME = RESULTATS, pas FORMATION | 2 SOURCES, sinon - | AUTONOME"

    # FIX V8.2 : Il faut TOUTES ces cles, sinon main.py dit Erreur: 'equipes'
    return {
        "rep70": rep_analyse_complet,
        "rep8": rep_verif,
        "pct_V1": v1_calc,
        "pct_N": n_calc,
        "pct_V2": v2_calc,
        "pct_strict": (v1_calc, n_calc, v2_calc),
        "mtfin_sur": mtfin_sur,
        "vic_a": vic_a,
        "vic_b": vic_b,
        "equipes": [A, B],
        "A": A,
        "B": B,
        "equipe_a": A,
        "equipe_b": B,
        "equipe_A": A,
        "equipe_B": B,
        "match": f"{A} vs {B}",
        "forme_a": f"{vic_a}V",
        "forme_b": f"{vic_b}V"
                                                                }
