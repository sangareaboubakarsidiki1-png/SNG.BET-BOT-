# securite.py - KITTRA GARDIEN - Securite simple
# Role: nettoyer les messages, anti-spam, anti-injection. 0 cle en dur.
import os, re, time

DERNIER = {}
DELAI = 5

def nettoyer_texte(txt):
    if not txt:
        return ""
    txt = txt.strip()
    txt = re.sub(r"[^A-Za-z0-9 \-\.\/vsVS]", " ", txt)
    txt = re.sub(r"\s+", " ", txt)
    if len(txt) > 100:
        txt = txt[:100]
    return txt

def peut_jouer(user_id):
    now = time.time()
    last = DERNIER.get(user_id, 0)
    if now - last < DELAI:
        return False
    DERNIER[user_id] = now
    return True

def verifier_env():
    manquants = []
    for cle in ["TELEGRAM_TOKEN", "TAVILY_API_KEY", "BRAIN_API_KEY"]:
        val = os.getenv(cle, "").strip()
        if not val:
            manquants.append(cle)
    return manquants

def masquer_cle(cle):
    if not cle:
        return "VIDE"
    if len(cle) < 8:
        return "****"
    return cle[:4] + "****" + cle[-4:]

def est_admin(user_id):
    admin = os.getenv("ADMIN_ID", "").strip()
    if not admin:
        return True
    return str(user_id) == admin

def nettoyer_nom_equipe(nom):
    if not nom:
        return ""
    nom = nom.strip()
    nom = re.sub(r"[^A-Za-z0-9 \-\.]", "", nom)
    if len(nom) > 40:
        nom = nom[:40]
    return nom￼Enter
