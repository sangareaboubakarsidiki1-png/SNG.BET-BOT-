# securite.py - KITTRA GARDIEN - Garde du corps
# Vérifie secrets, vérifie coupons. Dit True si c'est bon.
import os, re

def verifier_secrets():
    manquants = []
    for k in ["TELEGRAM_TOKEN", "BRAIN_API_KEY"]:
        v = os.getenv(k,"") or os.getenv("OPENROUTER_API_KEY" if k=="BRAIN_API_KEY" else k,"")
        if not v: manquants.append(k)
    if manquants:
        print(f"⚠️ securite: manquants {manquants}")
        return False
    print("✅ securite: secrets OK")
    return True

def verifier_coupon(coupon):
    # 1 coupon = 1 ticket, doit avoir id, contenu, pct, mise
    if not isinstance(coupon, dict): return False
    for champ in ["id","contenu","pct","mise"]:
        if champ not in coupon: return False
    if not (0 <= coupon["pct"] <= 100): return False
    if coupon["mise"] not in ["40%","20%","10%"]: return False
    return True

def verifier_5_coupons(coupons):
    if len(coupons) != 5: return False
    total = sum([int(c["mise"].replace("%","")) for c in coupons])
    if total != 100: return False  # 40+20+20+10+10 = 100%
    for c in coupons:
        if not verifier_coupon(c): return False
    return True

def nettoyer_texte(t):
    # Enlève clés si jamais elles fuient dans Telegram
    t = re.sub(r"sk-or-[A-Za-z0-9_-]+", "[CLE CACHEE]", t)
    t = re.sub(r"\d{9,}:AA[A-Za-z0-9_-]+", "[TOKEN CACHE]", t)
    return t
