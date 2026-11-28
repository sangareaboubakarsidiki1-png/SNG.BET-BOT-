# securite.py - Protection du bot - VERSION CORRIGEE QUI MATCH AVEC main.py + equipe.py + app.py
# ROLE : LE GARDE DU CORPS - Il verifie, il ne decide pas, il ne fait pas de duel, il ne fait pas de coupon
# REGLE : 0 doublon, 0 fonction de test, 0 cle en dur. Cles dans Render -> Variables d'environnement
# Il est appele par main.py avant d'envoyer sur Telegram, et par kittra_cerveau.py avant de faire un coupon

import os
import hashlib
from datetime import datetime

def verifier_secrets():
    # Noms qui matchent avec main.py, Gardien : TELEGRAM_TOKEN, TELEGRAM_CHAT_ID, API1, API2
    manquants = []
    if not os.getenv("TELEGRAM_TOKEN"):
        manquants.append("TELEGRAM_TOKEN")
    if not os.getenv("TELEGRAM_CHAT_ID"):
        manquants.append("TELEGRAM_CHAT_ID")
    if not os.getenv("API1"):
        manquants.append("API1")
    if not os.getenv("API2"):
        manquants.append("API2")
    if manquants:
        return False, manquants
    return True, []

def verifier_coupon_securite(coupon):
    # Regle Gardien : ecart < 2 = pas de coupon, plus de 5 matchs = pas de coupon
    if not coupon:
        return False, "Aucun match favori trouve (ecart < 2). Pas de coupon."
    if len(coupon) > 5:
        return False, "Trop de matchs, on limite a 5."
    return True, "OK"

def _hash_texte(texte):
    # On passe de md5 a sha256, Gardien, c'est plus sur, c'est le nouveau standard
    return hashlib.sha256(texte.encode()).hexdigest()

def deja_envoye_aujourd_hui(texte_coupon):
    # Evite le double envoi sur Telegram, Gardien, si Render reveille le bot 2 fois
    try:
        if not os.path.exists("dernier_coupon.txt"):
            return False
        with open("dernier_coupon.txt", "r", encoding="utf-8") as f:
            contenu = f.read()
        today = datetime.now().strftime("%Y-%m-%d")
        h = _hash_texte(texte_coupon)
        return today in contenu and h in contenu
    except Exception:
        return False

def sauvegarder_coupon(texte_coupon):
    # Apres avoir envoye, on tamponne, Gardien, pour ne pas renvoyer 2 fois
    try:
        today = datetime.now().strftime("%Y-%m-%d")
        h = _hash_texte(texte_coupon)
        with open("dernier_coupon.txt", "w", encoding="utf-8") as f:
            f.write(f"{today}\n{h}")
    except Exception as e:
        print(f"Erreur sauvegarde: {e}")
