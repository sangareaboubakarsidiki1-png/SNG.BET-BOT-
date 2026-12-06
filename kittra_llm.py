# kittra_llm.py - SNG V7.2 - 8b SEUL + Tavily + Auto-Questions + Filtre + Check LIVE
# Pour TOUS les duels : Foot, Basket, Asec, etc.
import os, re, requests
from datetime import datetime, timezone

PETIT = "meta-llama/llama-3.1-8b-instruct"

# Les 30 questions de base, mais maintenant le 8b les genere aussi tout seul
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

# ---------- TAVILY ----------

def _tavily_search(query, time_range=None):
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key:
        return ""
    print(f"TAVILY V7.2: recherche: {query}", flush=True)
    try:
        payload = {"api_key": key, "query": query, "max_results": 4, "search_depth": "advanced", "include_answer": True}
        if time_range:
            payload["time_range"] = time_range
        r = requests.post("https://api.tavily.com/search", json=payload, timeout=20)
        d = r.json()
        texte = d.get("answer", "") + " "
        for x in d.get("results", [])[:4]:
            texte += x.get("content", "")[:700] + " "
        print(f"TAVILY V7.2: OK {len(texte)} caracteres", flush=True)
        return texte[:4000]
    except Exception as e:
        print(f"TAVILY V7.2 erreur: {e}", flush=True)
        return ""

# ---------- FILTRES ----------

def _filtrer_club(texte, equipe_attendue):
    # Si le texte ne contient meme pas le nom de l'equipe, on jette
    # Ex: Sinayoko - Paris FC, pour Marseille -> on jette
    if not texte:
        return ""
    # On garde le texte tel quel, c'est le 8b qui va filtrer avec le prompt
    # Mais on marque si c'est suspect
    return texte

def _check_live_ou_bientot(date_match_str):
    # Calcul T = Maintenant vs Heure du match
    # Retourne : EN DIRECT, DANS 1H, ATTENTION, OK
    if not date_match_str:
        return "STATUT: INCONNU - On continue mais avec prudence"
    try:
        maintenant = datetime.now(timezone.utc)
        # date_match_str doit etre ISO : 2026-12-06T19:45:00+00:00
        coup_envoi = datetime.fromisoformat(date_match_str.replace("Z", "+00:00"))
        diff_min = (coup_envoi - maintenant).total_seconds() / 60
        if diff_min < 0:
            return f"STATUT: EN DIRECT / TERMINE - STOP, pas de coupon. Diff={int(diff_min)} min"
        if diff_min < 60:
            return f"STATUT: DANS {int(diff_min)} MIN - TROP TARD - STOP, pas de coupon"
        if diff_min < 120:
            return f"STATUT: DANS {int(diff_min)} MIN - ATTENTION, fais vite, compos bientot"
        return f"STATUT: DANS {int(diff_min//60)}H {int(diff_min%60)} MIN - OK, on peut faire le coupon"
    except Exception as e:
        return f"STATUT: INCONNU - Erreur date {e}"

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

    # ===== ETAPE 1 : PLAN - Le 8b se pose ses propres questions, comme toi =====
    # Il ne cherche pas au hasard, il cherche pour repondre a ses questions
    prompt_plan = f"""Tu es 8b PLANIFICATEUR. Tu dois preparer un coupon pour {A} vs {B}. Aujourd'hui c'est {maintenant_str}.
Ne cherche rien. Ecris juste ton plan, tes questions :
1. Quels sont les 5 derniers resultats de {A} seul ?
2. Quels sont les 5 derniers resultats de {B} seul ?
3. Quel est le prochain match {A} vs {B}, date exacte + heure exacte ?
4. Est-ce que {A} ou {B} joue en direct ou dans moins de 1h ?
5. Qui est le buteur principal de {A}, quel club, joue ou blesse ?
6. Qui est le buteur principal de {B}, quel club, joue ou blesse ?
Reponds en 6 lignes, court."""
    plan = appeler_llama(prompt_plan, PETIT)
    print(f"PLAN 8b: {plan[:500]}", flush=True)

    # ===== ETAPE 2 : CHERCHE - 4 recherches SEPAREES, pas 1 generale =====
    # On ne cherche jamais "buteur Ligue 1" en general, sinon il melange Sinayoko / Gouiri / Wahi
    print(f"V7.2: Recherche separee pour {A} vs {B}", flush=True)
    bloc_a_5 = _tavily_search(f"{A} 5 derniers resultats scores 2026", time_range="month")
    bloc_b_5 = _tavily_search(f"{B} 5 derniers resultats scores 2026", time_range="month")
    bloc_prochain = _tavily_search(f"{A} vs {B} prochain match date heure 2026", time_range="week")
    bloc_buteur_a = _tavily_search(f"{A} meilleur buteur blessé absent joue 2026", time_range="week")
    bloc_buteur_b = _tavily_search(f"{B} meilleur buteur blessé absent joue 2026", time_range="week")
    bloc_live = _tavily_search(f"{A} vs {B} en direct live score aujourd'hui", time_range="day")

    # ===== ETAPE 3 : ANALYSE AVEC FILTRE OBLIGATOIRE =====
    prompt_analyse = f"""Tu es 8b FILTREUR, pas DEVINEUR. Analyse UNIQUE {A} (INTERIEUR) vs {B} (EXTERIEUR). Aujourd'hui : {maintenant_str}.
Ton PLAN : {plan}
Infos API-Football : {infos_txt}
BLOC A - {A} SEUL, 5 derniers : {bloc_a_5}
BLOC B - {B} SEUL, 5 derniers : {bloc_b_5}
BLOC PROCHAIN - {A} vs {B} : {bloc_prochain}
BLOC BUTEUR A - {A} seul : {bloc_buteur_a}
BLOC BUTEUR B - {B} seul : {bloc_buteur_b}
BLOC LIVE : {bloc_live}
30 QUESTIONS : {QUESTIONS_30}

REGLES DE FILTRAGE OBLIGATOIRES, SI TU NE RESPECTES PAS, C'EST FAUX :
1) Ne melange JAMAIS BLOC A et BLOC B. Une info de BLOC A ne va jamais dans B.
2) Pour chaque joueur, verifie le CLUB dans le texte. Exemple : "Sinayoko - Paris FC - 9 buts" -> Pour {A} ou {B}, si le club n'est pas {A} ni {B}, tu JETTES, tu mets BUTEUR: -. Ne mets JAMAIS Sinayoko pour {A} ou {B} si le texte dit Paris FC.
3) Si 2 joueurs ont le meme nombre de buts (9 = 9 = 9), tu ne choisis pas au hasard. Tu choisis celui dont le CLUB correspond a l'equipe demandee. Sinon tu mets "-".
4) Pour le prochain match, la date doit etre APRES {maintenant_str}. Si la date trouvee est avant, c'est un vieux match, tu JETTES, tu mets DATE: Manquant.
5) Le prochain match doit contenir LES 2 NOMS : {A} ET {B}. Si le texte dit "{A} vs Autre Equipe", ce n'est pas le bon match, tu JETTES.
6) Si Tavily dit "Live", "En direct", "1ere mi-temps", "2eme mi-temps" -> Tu mets STATUT: EN DIRECT, STOP.
7) Ne jamais inventer. Si tu n'es pas sur a 100% du club ou de la date, mets Manquant ou "-".
8) Si 2+ Manquant -> V1 33% - N 34% - V2 33%, SUR=X, Mise petite.
9) Si joue dans 24h + semaine chargee -> baisse confiance.

Reponds FORMAT : FORME_A: ... | FORME_B: ... | MT/FIN_A: ... | MT/FIN_B: ... | BLESSES_A: ... | BLESSES_B: ... | BUTEUR_A: ... | BUTEUR_B: ... | DEFENSE_A: ... | DEFENSE_B: ... | DATE: ... | HEURE: ... | STATUT_LIVE: ... | V1: X% - N: X% - V2: X% | MT-Fin SUR: ... | MT-Fin OPPOSE: ... | DANGER OUI/NON | Mise | Resume 1 phrase.
"""
    rep_analyse = appeler_llama(prompt_analyse, PETIT)

    # ===== ETAPE 4 : VERIFICATION PAR UN 2EME 8b =====
    prompt_verif = f"""Tu es 8b VERIFICATEUR. Verifie analyse pour {A} vs {B}: {rep_analyse}.
Regles : Si analyse a mis le meme buteur pour les 2 equipes, c'est FAUX, corrige et mets "-".
Si analyse a mis Sinayoko pour {A} ou {B} alors que Sinayoko joue a Paris FC, c'est FAUX, mets "-".
Si analyse a mis une date avant {maintenant_str}, c'est FAUX, mets DATE: Manquant.
Si total % != 100%, corrige pour 100%.
Si 2+ Manquant, force V1 33% - N 34% - V2 33% et SUR=X.
Donne: FORME_A/B, BLESSES_A/B, BUTEUR_A/B, DATE, HEURE, STATUT_LIVE, V1-N-V2, MT-Fin SUR, MT-Fin OPPOSE, DANGER, Mise. Court."""
    rep_verif = appeler_llama(prompt_verif, PETIT)

    pct = _extraire_pct(rep_analyse, "V1") or _extraire_pct(rep_verif, "V1") or 40
    mtfin = _extraire_mtfin(rep_analyse) or _extraire_mtfin(rep_verif) or "X/X"

    # On garde les memes noms pour ne pas casser main.py
    return {"rep70": rep_analyse, "rep8": rep_verif, "pct_V1": pct, "mtfin_sur": mtfin}
