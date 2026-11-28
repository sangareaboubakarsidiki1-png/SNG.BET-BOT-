# telegram.py - DETAILS COMPLETS TELEGRAM - SNG.BET-BOT - GARDIEN
# REGLE : Ce fichier ne fait QUE Telegram. Il ne decide jamais les coupons.
# REGLE : Il parle a SNG.BET-BOT, avec le TOKEN dans Render, pas en dur.
# REGLE : AUCUNE cle directe dans ce script. Seulement les NOMS des cles. GitHub ne bloque pas.
# REGLE : Il coupe les longs messages en morceaux, pour ne pas depasser 4096 caracteres Telegram.
# REGLE : Webhook (principale) + Polling (secours). Si Webhook tombe, Polling prend le relais.

import os, time, json, threading, traceback

# ========== 1. LECTEUR TOKEN AVEC TOLERANCE ==========
def normaliser_nom_cle(nom):
    n = str(nom).upper().strip()
    for c in ["_", "-", " ", ".", "/", "\\"]:
        n = n.replace(c, "")
    n = n.replace("TELEGRAMME", "TELEGRAM")
    return n

def get_cles_telegram():
    cles_norm = {}
    for nom, valeur in os.environ.items():
        if not valeur or len(str(valeur).strip()) <= 5:
            continue
        cles_norm[normaliser_nom_cle(nom)] = str(valeur).strip()
    return cles_norm

def trouver_cle_telegram(*noms):
    cles_norm = get_cles_telegram()
    for nom in noms:
        cn = normaliser_nom_cle(nom)
        if cn in cles_norm:
            return cles_norm[cn]
        if cn.endswith("S") and cn[:-1] in cles_norm:
            return cles_norm[cn[:-1]]
        if not cn.endswith("S") and (cn + "S") in cles_norm:
            return cles_norm[cn + "S"]
    return ""

def get_token_telegram():
    # On lit seulement le NOM, jamais la vraie cle en dur.
    # Le vrai token de SNG.BET-BOT est dans Render, dans TELEGRAM_TOKEN.
    token = trouver_cle_telegram("TELEGRAM_TOKEN", "TELEGRAMTOKEN", "BOT_TOKEN", "BOTTOKEN", "TELEGRAM_BOT_TOKEN", "SNG_BET_BOT_TOKEN", "SNG_BET_TOKEN")
    if not token:
        token = os.getenv("TELEGRAM_TOKEN", "").strip()
    return token

def get_webhook_url():
    return os.getenv("WEBHOOK_URL", "").strip()

def get_bot_nom():
    # Nom d'affichage dans Telegram, pour les messages. Ce n'est pas le token, c'est juste du texte.
    # Tu peux changer ici, si tu veux, sans bug. Le vrai nom du bot est dans Telegram, dans BotFather.
    return os.getenv("BOT_NOM", "SNG.BET-BOT")

# ========== 2. IMPORT REQUESTS SANS BUG ==========
try:
    import requests
    REQUESTS_OK = True
except Exception as e:
    requests = None
    REQUESTS_OK = False
    print(f"telegram.py : requests non dispo ({e})")

BOT_NOM = get_bot_nom()

# ========== 3. ENVOYER UN MESSAGE - DETAILS COMPLETS ==========
def envoyer_telegram(chat_id, texte, boutons=None):
    """
    Envoie un message a SNG.BET-BOT.
    - chat_id : l'id Telegram de la personne (ex: 123456789)
    - texte : le message a envoyer
    - boutons : liste de boutons, ex: [{"texte": "âœ… J'ai validÃ© coupon1", "callback": "coupon1 valide"}]
    Retour : True si envoye, False si erreur.
    """
    token = get_token_telegram()
    if not token:
        print("telegram.py : Pas de TELEGRAM_TOKEN dans Render. Je ne peux pas envoyer.")
        print(f"telegram.py : Message pour {chat_id} que je n'ai pas pu envoyer : {str(texte)[:100]}")
        return False
    if not REQUESTS_OK:
        print("telegram.py : requests non dispo, je ne peux pas envoyer.")
        return False
    if not chat_id:
        print("telegram.py : Pas de chat_id, je ne sais pas a qui envoyer.")
        return False
    # Telegram limite a 4096 caracteres par message. On coupe en morceaux de 4000, pour ne pas planter.
    texte = str(texte) if texte is not None else ""
    if len(texte) == 0:
        texte = "Gardien, message vide, mais je suis la. Envoie : PSG vs Lorient + Real Madrid vs Clermont"
    morceaux = [texte[i:i+4000] for i in range(0, len(texte), 4000)] or [texte]
    for i, morceau in enumerate(morceaux):
        try:
            payload = {"chat_id": chat_id, "text": morceau, "parse_mode": "HTML"}
            # Si c'est le dernier morceau et qu'il y a des boutons, on les ajoute
            if boutons and i == len(morceaux) - 1:
                # Boutons Telegram : inline_keyboard, avec callback_data
                clavier = {"inline_keyboard": []}
                ligne = []
                for b in boutons:
                    # b = {"texte": "...", "callback": "..."}
                    ligne.append({"text": b.get("texte", "Bouton"), "callback_data": b.get("callback", "bouton")[:64]})
                    if len(ligne) >= 2:
                        clavier["inline_keyboard"].append(ligne)
                        ligne = []
                if ligne:
                    clavier["inline_keyboard"].append(ligne)
                payload["reply_markup"] = clavier
            r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json=payload, timeout=15)
            if r.status_code != 200:
                print(f"telegram.py : Erreur envoi Telegram {r.status_code} : {r.text[:300]}")
                # Si Telegram dit "chat not found", c'est que chat_id est faux, on ne reessaie pas
                if r.status_code == 400 and "chat not found" in r.text.lower():
                    return False
                # Sinon, on reessaie une fois, apres 2 secondes
                time.sleep(2)
                r2 = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json=payload, timeout=15)
                if r2.status_code != 200:
                    print(f"telegram.py : 2e essai echoue {r2.status_code}")
                    return False
            # Petite pause entre morceaux, pour ne pas spammer Telegram
            time.sleep(0.5)
        except Exception as e:
            print(f"telegram.py : Erreur envoi : {e}\n{traceback.format_exc()}")
            return False
    return True

def envoyer_telegram_boutons_coupons(chat_id, texte_coupons):
    """
    Envoie les 5 coupons avec les 5 boutons ORANGE / VERT.
    - Chaque bouton : "ðŸŸ  J'ai pas encore validÃ© coupon1"
    - Quand tu cliques, Telegram envoie "coupon1 valide" au bot.
    """
    boutons = [
        {"texte": "ðŸŸ  J'ai pas encore validÃ© - Coupon 1", "callback": "coupon1 valide"},
        {"texte": "ðŸŸ  J'ai pas encore validÃ© - Coupon 2", "callback": "coupon2 valide"},
        {"texte": "ðŸŸ  J'ai pas encore validÃ© - Coupon 3", "callback": "coupon3 valide"},
        {"texte": "ðŸŸ  J'ai pas encore validÃ© - Coupon 4", "callback": "coupon4 valide"},
        {"texte": "ðŸŸ  J'ai pas encore validÃ© - Coupon 5", "callback": "coupon5 valide"},
    ]
    return envoyer_telegram(chat_id, texte_coupons, boutons=boutons)

def envoyer_telegram_photo(chat_id, photo_url, legende=""):
    # Si tu veux envoyer une photo un jour, avec SNG.BET-BOT, c'est ici.
    token = get_token_telegram()
    if not token or not REQUESTS_OK:
        return False
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendPhoto", json={"chat_id": chat_id, "photo": photo_url, "caption": legende[:1000]}, timeout=15)
        return r.status_code == 200
    except Exception as e:
        print(f"telegram.py : Erreur envoi photo : {e}")
        return False

# ========== 4. LIRE LES MESSAGES - POLLING SECOURS ==========
def get_updates(offset=0, timeout=10):
    # Lit les nouveaux messages Telegram, pour le Polling secours.
    token = get_token_telegram()
    if not token or not REQUESTS_OK:
        return [], offset
    try:
        r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", params={"offset": offset, "timeout": timeout}, timeout=timeout+5)
        data = r.json()
        if not data.get("ok"):
            print(f"telegram.py : getUpdates erreur : {data}")
            return [], offset
        return data.get("result", []), offset
    except Exception as e:
        print(f"telegram.py : getUpdates erreur : {e}")
        return [], offset

def extraire_message(update):
    """
    Extrait chat_id, texte, callback d'un update Telegram.
    - Si c'est un message texte : {"chat_id": ..., "texte": "...", "type": "message"}
    - Si c'est un clic sur bouton : {"chat_id": ..., "texte": "coupon1 valide", "type": "bouton"}
    Retour : dict ou None.
    """
    try:
        # 1. Clic sur bouton inline (callback_query)
        if "callback_query" in update:
            cq = update["callback_query"]
            chat_id = cq.get("message", {}).get("chat", {}).get("id")
            texte = cq.get("data", "")
            # On repond a Telegram que le clic est bien recu, pour enlever le petit sablier
            try:
                token = get_token_telegram()
                if token and REQUESTS_OK:
                    requests.post(f"https://api.telegram.org/bot{token}/answerCallbackQuery", json={"callback_query_id": cq.get("id")}, timeout=5)
            except:
                pass
            return {"chat_id": chat_id, "texte": texte, "type": "bouton", "update_id": update.get("update_id")}
        # 2. Message texte normal
        if "message" in update:
            msg = update["message"]
            chat_id = msg.get("chat", {}).get("id")
            texte = msg.get("text", "") or msg.get("caption", "")
            return {"chat_id": chat_id, "texte": texte, "type": "message", "update_id": update.get("update_id")}
        return None
    except Exception as e:
        print(f"telegram.py : Erreur extraire_message : {e}")
        return None

# ========== 5. WEBHOOK - POUR RENDER, PRINCIPALE ==========
def set_webhook():
    # Dit a Telegram : "Quand quelqu'un parle a SNG.BET-BOT, envoie a cette URL."
    token = get_token_telegram()
    url = get_webhook_url()
    if not token:
        print("telegram.py : Pas de token, je ne peux pas mettre Webhook.")
        return False
    if not url:
        print("telegram.py : Pas de WEBHOOK_URL dans Render, j'utilise Polling secours.")
        return False
    if not REQUESTS_OK:
        return False
    try:
        url_complet = url.rstrip("/") + "/webhook"
        r = requests.post(f"https://api.telegram.org/bot{token}/setWebhook", json={"url": url_complet}, timeout=10)
        print(f"telegram.py : Webhook mis a {url_complet} : {r.text[:200]}")
        return r.status_code == 200
    except Exception as e:
        print(f"telegram.py : Erreur setWebhook : {e}")
        return False

def delete_webhook():
    # Enleve le Webhook, pour passer en Polling, si tu veux tester en local.
    token = get_token_telegram()
    if not token or not REQUESTS_OK:
        return False
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/deleteWebhook", json={"drop_pending_updates": False}, timeout=10)
        print(f"telegram.py : Webhook supprime : {r.text[:200]}")
        return True
    except Exception as e:
        print(f"telegram.py : Erreur deleteWebhook : {e}")
        return False

def get_info_bot():
    # Verifie que le token est bon, et que le bot est bien SNG.BET-BOT.
    token = get_token_telegram()
    if not token or not REQUESTS_OK:
        return {"ok": False, "erreur": "Pas de token ou pas de requests"}
    try:
        r = requests.get(f"https://api.telegram.org/bot{token}/getMe", timeout=10)
        data = r.json()
        if data.get("ok"):
            bot = data.get("result", {})
            print(f"telegram.py : Bot connecte : @{bot.get('username')} - Nom : {bot.get('first_name')} - ID : {bot.get('id')}")
            return {"ok": True, "username": bot.get("username"), "nom": bot.get("first_name"), "id": bot.get("id")}
        return {"ok": False, "erreur": data}
    except Exception as e:
        return {"ok": False, "erreur": str(e)}

# ========== 6. MESSAGES PRETS - POUR SNG.BET-BOT ==========
def message_accueil():
    return f"""ðŸ§  {BOT_NOM} - Je suis la, Gardien.

Pour avoir tes 5 coupons, envoie-moi :
PSG vs Lorient + Real Madrid vs Clermont

Pour valider un coupon, envoie :
coupon1 valide

Pour motivation, envoie :
gagne ou perdu

Je ne decide jamais seul, j'appelle le cerveau, avec le Gros 70b 3.3, pour les 20 questions.

5 coupons = 5 tickets sur le site. 1 coupon = 1 ticket. Pas de melange."""

def message_cerveau_active(A1, B1, A2, B2):
    return f"""ðŸ§  {BOT_NOM} - Cerveau activÃ© {A1} vs {B1} + {A2} vs {B2}
J'appelle equipe.py + je cherche vraies infos dans l'instant... Jamais pressÃ©, jamais aveugle. 2 min. Petit 8b rapide + Gros 70b 3.3 fort."""

def message_erreur_compris():
    return f"""Gardien, je n'ai pas compris. Envoie comme Ã§a :
PSG vs Lorient + Real Madrid vs Clermont
Ou envoie : aide"""

def message_bouton_instruction():
    return "Gardien, dis-moi quel coupon : coupon1 valide, coupon2 valide, coupon3 valide, coupon4 valide, coupon5 valide."

# ========== 7. TEST - SI TU LANCES telegram.py SEUL ==========
if __name__ == "__main__":
    print("=" * 60)
    print(f"telegram.py - DETAILS TELEGRAM - {BOT_NOM}")
    print("=" * 60)
    print(f"Token : {'OK - trouve dans Render' if get_token_telegram() else 'PAS DE TOKEN - mets TELEGRAM_TOKEN dans Render'}")
    print(f"Webhook URL : {get_webhook_url() or 'PAS DE WEBHOOK_URL - jutilise Polling'}")
    info = get_info_bot()
    print(f"Info bot : {info}")
    print("=" * 60)
    print("Si tu lances telegram.py seul, il ne fait pas de coupons.")
    print("Il attend que main.py l'appelle.")
    print("Pour lancer le vrai systeme, lance : python main.py")
    print("=" * 60)
