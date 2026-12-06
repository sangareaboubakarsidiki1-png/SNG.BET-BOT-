# kittra_llm.py - SNG V6.4 - Llama 70b + 8b
import os, re, requests

PETIT = "meta-llama/llama-3.1-8b-instruct"
GROS = "meta-llama/llama-3.3-70b-instruct"

QUESTIONS_30 = "A=INTERIEUR domicile. B=EXTERIEUR exterieur. Ne jamais inverser. 1) A 5 derniers scores ? 2) B 5 derniers scores ? 3) A MT/Fin 5 matchs ? 4) B MT/Fin 5 matchs ? 5) A combien fois menait MT ? 6) B combien fois menait MT ? 7) A buts marq/enc 5 matchs ? 8) B buts marq/enc 5 matchs ? 9) A clean sheet ? 10) B clean sheet ? 11) Dernier A score, buteur, MT/Fin ? 12) Avant-dernier A score, buteur, MT/Fin ? 13) Dernier B score, buteur, MT/Fin ? 14) Avant-dernier B score, buteur, MT/Fin ? 15) Buteurs A 2 derniers memes ? 16) Buteurs B 2 derniers memes ? 17) Defense A 2 derniers, solide ou craque ? 18) Defense B 2 derniers, solide ou craque ? 19) Defenseurs A fatigues ? 20) Defenseurs B fatigues ? 21) Buteur principal A joue ou blesse ? 22) Buteur principal B joue ou blesse ? 23) Defenseur principal A joue ou blesse ? 24) Defenseur principal B joue ou blesse ? 25) A manque defenseurs ? 26) B manque defenseurs ? 27) Date prochain match A vs B ? 28) A match dans 24h ? 29) B match dans 24h ? 30) A et B matchs semaine ? Fatigue ?"

def get_config():
    k = os.getenv("BRAIN_API_KEY", "") or os.getenv("OPENROUTER_API_KEY", "")
    u = os.getenv("BRAIN_API_URL", "https://openrouter.ai/api/v1/chat/completions").strip()
    return k.strip(), u

def appeler_llama(prompt, model):
    key, url = get_config()
    if not key:
        return "Manquant - Pas de cle cerveau"
    try:
        r = requests.post(url, headers={"Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "HTTP-Referer": "https://sngbetbot.onrender.com",
            "X-Title": "SNG BET BOT"},
            json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.1}, timeout=60)
        d = r.json()
        return d["choices"][0]["message"]["content"] if "choices" in d else "Manquant"
    except Exception as e:
        return "Manquant - Erreur IA: " + str(e)

def _extraire_pct(t, cle="V1"):
    m = re.search(cle + r"\s*[:=]?\s*(\d{1,3})\s*%", t, re.IGNORECASE)
    return int(m.group(1)) if m else None

def _extraire_mtfin(t):
    for c in ["V1/V1","X/V1","V2/V1","V1/X","X/X","V2/X","V1/V2","X/V2","V2/V2","V1/2X","V2/1X"]:
        if c in t:
            return c
    return None

def analyser_un_match(A, B, infos, source):
    infos_txt = "\n".join(infos[:8])
    prompt70 = f"Tu es 70b. Analyse UNIQUE {A} (INTERIEUR) vs {B} (EXTERIEUR). Source: {source}. Infos VRAIES: {infos_txt}. 30 QUESTIONS: {QUESTIONS_30}. REGLES: 1) Ne jamais inverser A/B. 2) Ne jamais inventer. Si tu ne sais pas, ecris Manquant. 3) Ne dis jamais Je vais verifier. 4) Si 2+ Manquant -> V1 33% - N 34% - V2 33%, SUR=X, Mise petite. 5) Si joue dans 24h + semaine chargee -> baisse confiance. Reponds FORMAT: FORME_A: ... | FORME_B: ... | MT/FIN_A: ... | MT/FIN_B: ... | BLESSES_A: ... | BLESSES_B: ... | BUTEUR_A: ... | BUTEUR_B: ... | DEFENSE_A: ... | DEFENSE_B: ... | DATE: ... | V1: X% - N: X% - V2: X% | MT-Fin SUR: ... | MT-Fin OPPOSE: ... | DANGER OUI/NON | Mise | Resume 1 phrase."
    rep70 = appeler_llama(prompt70, GROS)
    prompt8 = f"Tu es 8b. Verifie 70b pour {A} vs {B}: {rep70}. Si 70b a invente, inverse A/B, ou info sans source, corrige et mets Manquant. Si total % != 100%, corrige pour 100%. Si 2+ Manquant, force V1 33% - N 34% - V2 33% et SUR=X. Donne: FORME_A/B, BLESSES_A/B, V1-N-V2, MT-Fin SUR, MT-Fin OPPOSE, DANGER, Mise. Court."
    rep8 = appeler_llama(prompt8, PETIT)
    pct = _extraire_pct(rep70, "V1") or _extraire_pct(rep8, "V1") or 40
    mtfin = _extraire_mtfin(rep70) or _extraire_mtfin(rep8) or "X/X"
    return {"rep70": rep70, "rep8": rep8, "pct_V1": pct, "mtfin_sur": mtfin}
