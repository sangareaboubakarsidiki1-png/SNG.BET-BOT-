# securite.py - KITTRA GARDIEN - Garde du corps
# REGLE GARDIEN : Il vérifie les secrets, il vérifie les coupons. Il dit True si c'est bon.
# 0 résultat en dur. Les % viennent du 70b à l'instant T, pas en dur.
import os, re

# Les 5 clés, Gardien, comme tu as dit. Pas 2, 5.
CLES_OBLIGATOIRES = ["TELEGRAM_TOKEN", "TELEGRAM_CHAT_ID", "BRAIN_API_KEY"]
CLES_OPTIONNELLES = ["API1", "API2"]  # Optionnelles, mais si elles manquent, on le dit, Gardien
# BRAIN_API_KEY peut aussi s'appeler OPENROUTER_API_KEY, Gardien
ALIASES = {"BRAIN_API_KEY": "OPENROUTER_API_KEY"}

def verifier_secrets():
    manquants = []
    avertissements = []
    for k in CLES_OBLIGATOIRES:
        v = os.getenv(k, "")
        if not v and k in ALIASES:
            v = os.getenv(ALIASES[k], "")
        if not v:
            manquants.append(k)
    for k in CLES_OPTIONNELLES:
        if not os.getenv(k, ""):
            avertissements.append(k)
    if manquants:
        print(f"⚠️ securite: manquants OBLIGATOIRES {manquants} - Le bot ne peut pas marcher sans ça.")
        return False
    if avertissements:
        print(f"⚠️ securite: {avertissements} manquants - Le bot marche, mais sans vraies infos en direct. Il passe en mode WEB seul.")
    else:
        print("✅ securite: toutes les clés présentes - TELEGRAM + BRAIN + API1 + API2")
    print("✅ securite: secrets OK")
    return True

def verifier_coupon(coupon):
    # 1 coupon = 1 ticket, doit avoir id, contenu, pct, mise
    # Le pct doit venir du 70b à l'instant T, Gardien, pas en dur dans le code. On vérifie juste qu'il est cohérent.
    if not isinstance(coupon, dict):
        return False
    for champ in ["id", "contenu", "pct", "mise"]:
        if champ not in coupon:
            print(f"⚠️ securite: coupon sans {champ} : {coupon}")
            return False
    # Pct doit être un nombre entre 0 et 100, Gardien. Si c'est une chaîne en dur, c'est faux.
    try:
        pct = float(coupon["pct"])
    except:
        print(f"⚠️ securite: pct pas un nombre : {coupon['pct']}")
        return False
    if not (0 <= pct <= 100):
        print(f"⚠️ securite: pct incohérent : {pct}%")
        return False
    # Mise : c'est la règle de gestion, Gardien, pas un résultat. 40/20/20/10/10 = 100%.
    if coupon["mise"] not in ["40%", "20%", "10%"]:
        print(f"⚠️ securite: mise fausse : {coupon['mise']}")
        return False
    # Contenu : doit avoir un MT-Fin, Gardien, pas du texte vide. Ex: V1/V1, X/V1, V2/X...
    if not any(x in str(coupon["contenu"]) for x in ["V1/", "X/", "V2/", "V1/V1", "X/V1", "V2/X", "X/X"]):
        print(f"⚠️ securite: contenu sans MT-Fin : {coupon['contenu']}")
        return False
    return True

def verifier_5_coupons(coupons):
    if len(coupons) != 5:
        print(f"⚠️ securite: pas 5 coupons, on a {len(coupons)}")
        return False
    try:
        total = sum([int(str(c["mise"]).replace("%", "")) for c in coupons])
    except:
        return False
    if total != 100:
        print(f"⚠️ securite: total mises {total}% != 100% - 40+20+20+10+10 = 100%")
        return False
    for c in coupons:
        if not verifier_coupon(c):
            return False
    # Vérifie qu'il y a bien 1 Double Sûr, 2 Simples, 1 Double Opposé, 1 Triple Opposé + C, Gardien
    formes = [c.get("forme", "") for c in coupons]
    if "DOUBLE" not in formes or "DOUBLE OPPOSE" not in formes or "TRIPLE OPPOSE + C" not in formes:
        print(f"⚠️ securite: formes manquantes : {formes}")
        return False
    print("✅ securite: 5 coupons OK - 1 coupon = 1 ticket - Total 100%")
    return True

def nettoyer_texte(t):
    # Enlève clés si jamais elles fuient dans Telegram, Gardien. On cache tout.
    if not isinstance(t, str):
        t = str(t)
    t = re.sub(r"sk-or-[A-Za-z0-9_\-]+", "[CLE CACHEE]", t)
    t = re.sub(r"\d{9,}:AA[A-Za-z0-9_\-]+", "[TOKEN CACHE]", t)
    # API1 / API2 : on cache aussi, Gardien
    for cle in [os.getenv("API1", ""), os.getenv("API2", "")]:
        if cle and len(cle) > 8 and cle in t:
            t = t.replace(cle, "[API CACHEE]")
    # TELEGRAM_CHAT_ID : on cache aussi
    chat = os.getenv("TELEGRAM_CHAT_ID", "")
    if chat and chat in t:
        t = t.replace(chat, "[CHAT CACHE]")
    return t

def verifier_aucun_resultat_en_dur(code_texte):
    # Garde du corps anti-triche, Gardien : il vérifie que le code ne contient pas de résultat en dur
    # Si tu mets "V-V-V-N-V" ou "68%" en dur dans le code, il le dit, Gardien.
    interdits = ["V-V-V-N-V", "V-V-V-V-V", "68%", "70%", "75%"]
    trouves = [x for x in interdits if x in code_texte]
    if trouves:
        print(f"⚠️ securite: résultats en dur trouvés : {trouves} - Il faut les enlever, ils seront faux à l'instant T.")
        return False
    return True
