# kittra_llm.py - SNG V7.6 - 8b + Tavily + Calcul STRICT + 1 Info Vraie > 10 Fausses + Coherence Buteur / Absent
# Pour TOUS les duels : Foot, Basket, Asec, etc.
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

# ---------- TAVILY V7.6 - Tout en WEEK ----------

def _tavily_search(query, time_range="week"):
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key:
        return ""
    print(f"TAVILY V7.6: {query}", flush=True)
    try:
        r = requests.post("https://api.tavily.com/search", json={"api_key": key, "query": query, "max_results": 4, "search_depth": "advanced", "include_answer": True, "time_range": time_range}, timeout=20)
        d = r.json()
        texte = d.get("answer", "") + " "
        for x in d.get("results", [])[:4]:
            texte += x.get("content", "")[:700] + " "
        return texte[:4000]
    except Exception as e:
        print(f"TAVILY V7.6 erreur: {e}", flush=True)
        return ""

# ---------- CALCUL STRICT V7.6 - C'est Python qui calcule, jamais le 8b ----------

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
    # CORRIGE V7.6 : infos peut etre str (depuis kittra_api) ou list, on ne coupe plus en lettres
    if isinstance(infos, str):
        infos_txt = infos[:4000]
    elif isinstance(infos, list):
        infos_txt = "\n".join([str(x) for x in infos[:8]])
    else:
        infos_txt = str(infos)[:4000]

    maintenant_str = datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC")

    # ETAPE 1 : PLAN
    prompt_plan = f"Tu es 8b PLANIFICATEUR. Duel {A} vs {B}. Aujourd'hui {maintenant_str}. Ecris ton plan en 6 lignes : 5 derniers A, 5 derniers B, prochain match date heure, live ou pas, buteur A club + joue/blesse, buteur B club + joue/blesse. Court."
    plan = appeler_llama(prompt_plan, PETIT)

    # ETAPE 2 : RECHERCHE SEPAREE - V7.6 Tout en WEEK, pour ne plus prendre les joueurs 2022
    bloc_a_5 = _tavily_search(f"{A} 5 derniers resultats scores 2026", "week")
    bloc_b_5 = _tavily_search(f"{B} 5 derniers resultats scores 2026", "week")
    bloc_prochain = _tavily_search(f"{A} vs {B} prochain match date heure 2026", "week")
    bloc_buteur_a = _tavily_search(f"{A} meilleur buteur effectif actuel 2026", "week")
    bloc_buteur_b = _tavily_search(f"{B} meilleur buteur effectif actuel 2026", "week")
    bloc_live = _tavily_search(f"{A} vs {B} en direct live score", "day")
    bloc_h2h = _tavily_search(f"{A} vs {B} derniers confrontations resultats", "week")

    # ETAPE 3 : ANALYSE V7.6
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
REGLES V7.6 - 1 INFO VRAIE VAUT MIEUX QUE 10 FAUSSES :
1) CALCUL STRICT : Tu ne donnes PAS de pourcentage, c'est le code Python qui calcule. Tu donnes juste les infos.
2) 1 SOURCE VRAIE SUFFIT : Si 1 source dit "Gouiri - Marseille - 9 buts" et aucune autre ne dit le contraire, tu GARDES Gouiri. Tu mets "-" seulement si les sources se contredisent.
3) CLUB STRICT : "Sinayoko - Paris FC" -> Pour {A} ou {B}, tu JETTES, tu mets "-". Jamais Sinayoko pour {A} ou {B} si club = Paris FC. C'est le seul filtre dur.
4) JOUEUR ACTUEL 2026 : Si un joueur a quitte le club avant 2026 (ex: Sanchez a quitte Marseille, Payet a quitte Marseille, Atal a quitte Nice, Moffi a quitte Nice), tu JETTES, tu mets "-". Tu ne mets que l'effectif actuel 2026. Cette regle s'applique AUSSI aux ABSENTS, pas seulement aux buteurs.
5) COHERENCE BUTEUR / ABSENT : Un joueur ne peut pas etre a la fois BUTEUR qui JOUE et ABSENT. Si BUTEUR_A = Gouiri - joue, alors BLESSES_A ne doit PAS contenir Gouiri. Si BUTEUR_B joue, alors BLESSES_B ne doit PAS contenir ce buteur. Tu enleves le buteur de la liste des absents.
6) DATE STRICT : Prochain match doit etre APRES {maintenant_str} et contenir {A} ET {B}. Sinon DATE: Manquant.
7) MANQUANT HONNETE : Si tu n'as AUCUNE info vraie, tu mets "-". Tu n'inventes JAMAIS 10 infos pour remplir. Mieux vaut 1 "-" que 1 mensonge.
8) FORME : Tu dois donner la forme meme si tu n'as que 2-3 matchs. Ex : "2V-1D" c'est mieux que "-". Format forme : "4V-1D", pas "4V-0D-1D".
9) SEPARE : Ne melange jamais BLOC A et BLOC B.
Reponds FORMAT : FORME_A: ... | FORME_B: ... | BUTEUR_A: nom + club + joue/blesse | BUTEUR_B: ... | BLESSES_A: ... | BLESSES_B: ... | DEFENSE_A: ... | DEFENSE_B: ... | DATE: ... | HEURE: ... | STATUT_LIVE: ... | H2H: ... | DANGER OUI/NON | Resume 1 phrase.
"""
    rep_analyse = appeler_llama(prompt_analyse, PETIT)

    # ETAPE 4 : VERIFICATION V7.6 - Coherence + Effectif 2026 pour absents aussi
    prompt_verif = f"Verifie {A} vs {B}: {rep_analyse}. REGLE COHERENCE V7.6 : Si BUTEUR_A = Gouiri joue, alors BLESSES_A ne doit PAS contenir Gouiri, tu l'enleves. Si BUTEUR_B joue, tu l'enleves de BLESSES_B. Un joueur ne peut pas jouer ET etre absent. REGLE EFFECTIF 2026 POUR ABSENTS AUSSI : Si BLESSES_A ou BLESSES_B contient Sanchez / Payet / Atal / Moffi / Claude-Maurice qui ont quitte le club avant 2026, tu JETTES, tu mets '-'. Si meme buteur pour les 2, corrige. Si Sinayoko pour {A} ou {B}, mets '-'. Si date avant {maintenant_str}, mets Manquant. Donne FORME_A/B, BUTEUR_A/B, BLESSES_A/B, DATE, HEURE, STATUT_LIVE, H2H. Court."
    rep_verif = appeler_llama(prompt_verif, PETIT)

    # V7.6 : Correction automatique en Python, au cas ou le 8b oublie encore
    # Si le buteur est dans les absents, on l'enleve en Python, on ne laisse pas le 8b se contredire
    try:
        m_buteur_a = re.search(r"BUTEUR_A\s*:\s*([A-Za-zÀ-ÿ\- ]+)", rep_analyse)
        m_buteur_b = re.search(r"BUTEUR_B\s*:\s*([A-Za-zÀ-ÿ\- ]+)", rep_analyse)
        if m_buteur_a:
            nom_a = m_buteur_a.group(1).strip().split("(")[0].strip().split("-")[0].strip()
            # Si le nom du buteur A apparait dans BLESSES_A, on le retire
            if nom_a and len(nom_a) > 3:
                rep_analyse = re.sub(r"BLESSES_A\s*:\s*([^\|]+)", lambda m: "BLESSES_A: " + ", ".join([x for x in m.group(1).split(",") if nom_a.lower() not in x.lower()]) if nom_a.lower() in m.group(1).lower() else m.group(0), rep_analyse, flags=re.IGNORECASE)
        if m_buteur_b:
            nom_b = m_buteur_b.group(1).strip().split("(")[0].strip().split("-")[0].strip()
            if nom_b and len(nom_b) > 3:
                rep_analyse = re.sub(r"BLESSES_B\s*:\s*([^\|]+)", lambda m: "BLESSES_B: " + ", ".join([x for x in m.group(1).split(",") if nom_b.lower() not in x.lower()]) if nom_b.lower() in m.group(1).lower() else m.group(0), rep_analyse, flags=re.IGNORECASE)
        # V7.6 : Si absents contiennent des vieux joueurs, on les enleve en Python aussi
        for vieux in ["Atal", "Moffi", "Claude-Maurice", "Sanchez", "Payet"]:
            rep_analyse = re.sub(r"BLESSES_A\s*:\s*([^\|]+)", lambda m: "BLESSES_A: " + ", ".join([x for x in m.group(1).split(",") if vieux.lower() not in x.lower()]) if vieux.lower() in m.group(1).lower() else m.group(0), rep_analyse, flags=re.IGNORECASE)
            rep_analyse = re.sub(r"BLESSES_B\s*:\s*([^\|]+)", lambda m: "BLESSES_B: " + ", ".join([x for x in m.group(1).split(",") if vieux.lower() not in x.lower()]) if vieux.lower() in m.group(1).lower() else m.group(0), rep_analyse, flags=re.IGNORECASE)
    except Exception:
        pass

    # ETAPE 5 : CALCUL STRICT PYTHON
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

    rep_analyse_complet = rep_analyse + f"\nCALCUL STRICT V7.6: V1: {v1_calc}% - N: {n_calc}% - V2: {v2_calc}% | MT-Fin SUR: {mtfin_sur}"

    return {"rep70": rep_analyse_complet, "rep8": rep_verif, "pct_V1": v1_calc, "pct_N": n_calc, "pct_V2": v2_calc, "pct_strict": (v1_calc, n_calc, v2_calc), "mtfin_sur": mtfin_sur, "vic_a": vic_a, "vic_b": vic_b}
