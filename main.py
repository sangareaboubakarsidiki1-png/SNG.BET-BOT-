# main.py - FINAL COMPLET - KITTRA GARDIEN - CHEF DE GARE + CORPS
# REGLE : main.py est le point d'entree que Render lance. C'est lui qui ouvre Telegram.
# REGLE : main.py ne decide JAMAIS les coupons seul. Il appelle kittra_cerveau.py pour decider.
# REGLE : AUCUNE cle directe dans ce script. Seulement les NOMS des cles. Les vraies cles sont dans Render. GitHub ne bloque pas.
# REGLE : Jamais presse, jamais aveugle. On appelle le cerveau, on attend, on envoie.
# REGLE : 5 coupons Telegram = 5 tickets site paris. 1 coupon = 1 ticket. Pas de melange.
# REGLE : Bouton ORANGE = pas valide, VERT = deja valide.
# REGLE : 5h, 12h, 21h, heure d'Abidjan, petit cahier mis a jour.
# REGLE : Webhook (principale) + Polling (secours). Si Webhook tombe, Polling prend le relais.

import os, json, time, threading, traceback
from datetime import datetime

# ========== 1. LECTEUR AVEC TOLERANCE - MEME QUE LE CERVEAU, POUR NE PAS PLANTER ==========
def normaliser_nom_cle(nom):
    n = str(nom).upper().strip()
    for c in ["_", "-", " ", ".", "/", "\\"]:
        n = n.replace(c, "")
    n = n.replace("ILAMA", "LLAMA")
    n = n.replace("TELEGRAMME", "TELEGRAM")
    n = n.replace("OPENROUTE", "OPENROUTER")
    return n

def get_cles():
    cles_brutes = {}
    cles_norm = {}
    for nom, valeur in os.environ.items():
        if not valeur or len(str(valeur).strip()) <= 5:
            continue
        cles_brutes[nom] = str(valeur).strip()
        cles_norm[normaliser_nom_cle(nom)] = str(valeur).strip()
    return cles_brutes, cles_norm

def trouver_cle(cles_norm, *noms):
    for nom in noms:
        cn = normaliser_nom_cle(nom)
        if cn in cles_norm:
            return cles_norm[cn]
        if cn.endswith("S") and cn[:-1] in cles_norm:
            return cles_norm[cn[:-1]]
        if not cn.endswith("S") and (cn + "S") in cles_norm:
            return cles_norm[cn + "S"]
    return ""

def get_config_main():
    cles_brutes, cles_norm = get_cles()
    # On lit seulement les NOMS, jamais les vraies cles en dur
    telegram_token = trouver_cle(cles_norm, "TELEGRAM_TOKEN", "TELEGRAMTOKEN", "BOT_TOKEN", "BOTTOKEN", "TELEGRAM_BOT_TOKEN")
    brain_key = trouver_cle(cles_norm, "BRAIN_API_KEY", "BRAIN_APIKEY", "OPENROUTER_API_KEY", "OPEN_ROUTER_API_KEY")
    petit = trouver_cle(cles_norm, "BRAIN_MODEL_PETIT", "BRAIN_MODEL_SMALL", "BRAIN_MODEL_8B") or os.getenv("BRAIN_MODEL_PETIT", "meta-llama/llama-3.1-8b-instant")
    gros = trouver_cle(cles_norm, "BRAIN_MODEL_GROS", "BRAIN_MODEL_BIG", "BRAIN_MODEL_70B") or os.getenv("BRAIN_MODEL_GROS", "meta-llama/llama-3.3-70b-instruct")
    port = int(os.getenv("PORT", "10000"))
    webhook_url = os.getenv("WEBHOOK_URL", "").strip()
    return telegram_token, brain_key, petit, gros, port, webhook_url, cles_brutes

# ========== 2. IMPORTS SANS BUG - SI UN FICHIER MANQUE, ON NE PLANTE PAS ==========
try:
    import requests
    REQUESTS_OK = True
except Exception as e:
    requests = None
    REQUESTS_OK = False
    print(f"main.py : requests non dispo ({e}), je continue sans internet.")

# On importe le cerveau, le patron. Si le cerveau n'est pas la, on dit, on ne plante pas.
try:
    import kittra_cerveau as cerveau
    CERVEAU_OK = True
    print("main.py : kittra_cerveau.py trouve, cerveau connecte.")
except Exception as e:
    cerveau = None
    CERVEAU_OK = False
    print(f"main.py : kittra_cerveau.py non trouve ({e}), je travaille en mode secours.")

try:
    import equipe as equipe_mod
    EQUIPE_OK = True
    print("main.py : equipe.py trouve, employe 1 connecte.")
except Exception as e:
    equipe_mod = None
    EQUIPE_OK = False
    print(f"main.py : equipe.py non trouve ({e}), je continue sans equipe.py.")

# ========== 3. FONCTIONS EMPLOYE - POUR QUE LE CERVEAU PUISSE APPELER main.py SANS BUG ==========
# Le cerveau appelle main.py avec ces noms. On les garde tous, pour ne pas planter.
def calcul_force(A, B=None):
    try:
        if B is not None:
            return calcul(A, B)
        if EQUIPE_OK and equipe_mod:
            return f"main.py dit : Force de {A} = {equipe_mod.calcul_force(A)}"
        return f"main.py dit : Force de {A} = 55 (inconnu, equipe.py non dispo)"
    except Exception as e:
        return f"main.py erreur calcul_force, mais je continue : {e}"

def calcul(A, B):
    try:
        if EQUIPE_OK and equipe_mod:
            res_equipe = equipe_mod.duel_kittra(A, B)
        else:
            res_equipe = f"equipe.py non disponible, {A} vs {B} - je ne sais pas."
        return f"main.py dit : J'ai recu {A} vs {B}. equipe.py dit : {res_equipe} | Mon petit calcul : je ne decide pas, le cerveau decide. Mise : je propose MOYENNE, le cerveau decide avec 20 questions."
    except Exception as e:
        return f"main.py erreur, mais je continue, sans bug : {e} - {A} vs {B} - le cerveau decide."

def calculer(A, B):
    return calcul(A, B)

def analyser(A, B):
    return calcul(A, B)

def analyse_match(A, B):
    return calcul(A, B)

def prediction(A, B):
    return calcul(A, B)

def predict(A, B):
    return calcul(A, B)

def duel_kittra(A, B):
    return calcul(A, B)

def get_equipe(nom):
    try:
        if EQUIPE_OK and equipe_mod:
            return equipe_mod.get_equipe(nom)
        return {"niveau": "INCONNU", "force": 55}
    except Exception as e:
        return {"niveau": "INCONNU", "force": 55, "erreur": str(e)}

# ========== 4. TELEGRAM - ENVOYER, LIRE, BOUTONS ==========
def envoyer_telegram(chat_id, texte):
    token, _, _, _, _, _, _ = get_config_main()
    if not token:
        print("main.py : Pas de TELEGRAM_TOKEN dans Render, je ne peux pas envoyer Telegram.")
        return False
    if not REQUESTS_OK:
        print("main.py : requests non dispo, je ne peux pas envoyer Telegram.")
        return False
    try:
        # Telegram limite a 4096 caracteres. On coupe en morceaux, pour ne pas planter.
        morceaux = [texte[i:i+4000] for i in range(0, len(texte), 4000)] or [texte]
        for morceau in morceaux:
            r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json={"chat_id": chat_id, "text": morceau}, timeout=15)
            if r.status_code != 200:
                print(f"main.py : Telegram erreur {r.status_code} : {r.text[:200]}")
                return False
            time.sleep(0.5)
        return True
    except Exception as e:
        print(f"main.py : Telegram erreur envoi : {e}")
        return False

def basculer_bouton_safe(coupon_id):
    # On demande au cerveau de basculer, si le cerveau est la. Sinon, on fait simple.
    try:
        if CERVEAU_OK and cerveau:
            return cerveau.basculer_bouton(coupon_id)
        return f"Gardien, {coupon_id} - cerveau non dispo, je ne peux pas basculer, mais j'ai note."
    except Exception as e:
        return f"main.py erreur bouton {coupon_id} : {e}"

def message_motivation_safe(resultat):
    try:
        if CERVEAU_OK and cerveau:
            return cerveau.message_motivation(resultat)
        if resultat == "GAGNE":
            return "Gardien, tu as gagnÃ©. Reste calme. Agis dans le silence. Ne crie pas, ne dis Ã  personne."
        return "Gardien, tu as perdu ce coupon. Ce n'est pas grave. On apprend, on devient meilleur. Ne te presse pas."
    except Exception as e:
        return f"main.py erreur motivation : {e}"

# ========== 5. CERVEAU CONTROLE - main.py APPELLE LE CERVEAU POUR DECIDER ==========
def demander_au_cerveau(A1, B1, A2, B2, info_manuelle="", callback=None):
    # C'est ici que main.py appelle le cerveau. Jamais l'inverse pour les coupons.
    if not CERVEAU_OK or not cerveau:
        return "ðŸ§  Cerveau non trouve. Je ne peux pas faire les 5 coupons sans cerveau. Verifie que kittra_cerveau.py est dans le meme dossier que main.py."
    try:
        # On appelle la fonction principale du cerveau, avec 2 matchs + Match C
        return cerveau.cerveau_controle_corps(A1, B1, A2, B2, callback=callback, info_manuelle=info_manuelle)
    except Exception as e:
        print(f"main.py : Erreur en appelant le cerveau : {e}\n{traceback.format_exc()}")
        return f"ðŸ§  Cerveau a eu une erreur, mais je continue, Gardien : {e}\nJe reessaie dans 1 min, ou envoie-moi les equipes encore."

def parser_message_texte(texte):
    # Ex: "PSG vs Lorient + Real Madrid vs Clermont" -> ("PSG", "Lorient", "Real Madrid", "Clermont")
    # Ex: "PSG vs Lorient" -> ("PSG", "Lorient", "Real Madrid", "Clermont") par defaut pour B
    try:
        texte = str(texte).strip()
        # On enleve les mots inutiles
        for mot in ["coupon", "coupons", "analyse", "analyse moi", "analyse-moi", "predis", "prediction"]:
            texte = texte.replace(mot, "")
        # On separe par "+"
        parties = [p.strip() for p in texte.split("+") if "vs" in p.lower()]
        matchs = []
        for p in parties:
            if "vs" in p.lower():
                a, b = p.lower().split("vs", 1)
                # On remet les majuscules proprement : psg -> PSG, real madrid -> Real Madrid
                a = a.strip().title()
                b = b.strip().title()
                # Correction : Psg -> PSG
                if a.lower() == "psg":
                    a = "PSG"
                if b.lower() == "psg":
                    b = "PSG"
                matchs.append((a, b))
        if len(matchs) >= 2:
            return matchs[0][0], matchs[0][1], matchs[1][0], matchs[1][1]
        if len(matchs) == 1:
            # Si tu donnes 1 seul match, on met le 2e par defaut, pour faire les 5 coupons
            return matchs[0][0], matchs[0][1], "Real Madrid", "Clermont"
        return None
    except Exception as e:
        print(f"main.py : Erreur parser : {e}")
        return None

def traiter_message_telegram(chat_id, texte):
    # C'est le coeur de main.py : il lit ton message Telegram, il decide quoi faire
    try:
        texte_brut = str(texte).strip()
        texte_low = texte_brut.lower()

        # 1. BOUTON VALIDE : "coupon1 valide" -> bascule ORANGE / VERT
        if "coupon" in texte_low and "valide" in texte_low:
            for cid in ["coupon1", "coupon2", "coupon3", "coupon4", "coupon5"]:
                if cid in texte_low:
                    res = basculer_bouton_safe(cid)
                    envoyer_telegram(chat_id, res)
                    return
            envoyer_telegram(chat_id, "Gardien, dis-moi quel coupon : coupon1 valide, coupon2 valide, coupon3 valide, coupon4 valide, coupon5 valide.")
            return

        # 2. MOTIVATION : "gagne" ou "perdu"
        if texte_low.startswith("gagne") or texte_low == "gagnÃ©" or "j'ai gagnÃ©" in texte_low:
            envoyer_telegram(chat_id, message_motivation_safe("GAGNE"))
            return
        if texte_low.startswith("perdu") or "j'ai perdu" in texte_low:
            envoyer_telegram(chat_id, message_motivation_safe("PERDU"))
            return

        # 3. AIDE : "aide", "help", "comment"
        if texte_low in ["aide", "help", "comment", "bonjour", "salut", "coucou", "start", "/start"]:
            envoyer_telegram(chat_id, "ðŸ§  KITTRA GARDIEN - Je suis la.\n\nPour avoir tes 5 coupons, envoie-moi :\nPSG vs Lorient + Real Madrid vs Clermont\n\nPour valider un coupon, envoie : coupon1 valide\n\nPour motivation, envoie : gagne ou perdu\n\nJe ne decide jamais seul, j'appelle le cerveau, avec le Gros 70b 3.3, pour les 20 questions.\n\n5 coupons = 5 tickets sur le site. 1 coupon = 1 ticket. Pas de melange.")
            return

        # 4. MATCHS : "PSG vs Lorient + Real Madrid vs Clermont" -> on appelle le cerveau
        if "vs" in texte_low:
            parsed = parser_message_texte(texte_brut)
            if parsed:
                A1, B1, A2, B2 = parsed
                envoyer_telegram(chat_id, f"ðŸ§  Cerveau activÃ© {A1} vs {B1} + {A2} vs {B2}\nJ'appelle equipe.py + je cherche vraies infos dans l'instant... Jamais pressÃ©, jamais aveugle. 2 min. Petit 8b rapide + Gros 70b 3.3 fort.")
                # On appelle le cerveau, avec un callback pour te tenir au courant
                def callback(msg):
                    try:
                        envoyer_telegram(chat_id, msg)
                    except:
                        pass
                resultat = demander_au_cerveau(A1, B1, A2, B2, callback=callback)
                envoyer_telegram(chat_id, resultat)
                return
            else:
                envoyer_telegram(chat_id, "Gardien, je n'ai pas compris. Envoie comme Ã§a : PSG vs Lorient + Real Madrid vs Clermont")
                return

        # 5. SINON, ON NE COMPREND PAS
        envoyer_telegram(chat_id, "Gardien, je n'ai pas compris. Envoie : PSG vs Lorient + Real Madrid vs Clermont, ou envoie : aide")
        return
    except Exception as e:
        print(f"main.py : Erreur traiter_message : {e}\n{traceback.format_exc()}")
        try:
            envoyer_telegram(chat_id, f"Gardien, j'ai eu une petite erreur, mais je continue : {e}. Renvoie ton message.")
        except:
            pass

# ========== 6. TRAVAIL AUTO 5h, 12h, 21h - HEURE ABIDJAN ==========
def travail_auto_5h_12h_21h():
    try:
        heure = datetime.now().hour
        if heure in [5, 12, 21]:
            print(f"[AUTO {heure}h Abidjan] main.py : Petit cahier mis a jour.")
            if CERVEAU_OK and cerveau:
                try:
                    cerveau.travail_auto_5h_12h_21h()
                except Exception as e:
                    print(f"main.py : Erreur travail auto cerveau : {e}")
            return True
        return False
    except Exception as e:
        print(f"main.py : Erreur travail auto : {e}")
        return False

def boucle_travail_auto():
    # Boucle en fond, qui verifie l'heure toutes les 60 secondes, pour 5h, 12h, 21h
    deja_fait_heure = -1
    while True:
        try:
            heure = datetime.now().hour
            if heure in [5, 12, 21] and heure != deja_fait_heure:
                travail_auto_5h_12h_21h()
                deja_fait_heure = heure
            time.sleep(60)
        except Exception as e:
            print(f"main.py : Erreur boucle auto : {e}")
            time.sleep(60)

# ========== 7. POLLING SECOURS - SI WEBHOOK TOMBE, POLLING PREND LE RELAIS ==========
def polling_secours():
    token, _, _, _, _, _, _ = get_config_main()
    if not token:
        print("main.py : Pas de TELEGRAM_TOKEN, polling dort.")
        return
    if not REQUESTS_OK:
        print("main.py : requests non dispo, polling dort.")
        return
    print("main.py : Polling secours demarre...")
    offset = 0
    while True:
        try:
            r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", params={"offset": offset, "timeout": 10}, timeout=20)
            data = r.json()
            for upd in data.get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message", {})
                texte = msg.get("text", "")
                chat_id = msg.get("chat", {}).get("id")
                if texte and chat_id:
                    print(f"main.py : Message recu de {chat_id} : {texte}")
                    traiter_message_telegram(chat_id, texte)
        except Exception as e:
            print(f"main.py : Polling erreur, je reessaie dans 5 sec : {e}")
        time.sleep(5)

# ========== 8. WEBHOOK PRINCIPALE - FLASK, POUR RENDER ==========
def creer_app_flask():
    # Flask, pour le Webhook, pour Render. Si Flask n'est pas installe, on retourne None, on utilise Polling.
    try:
        from flask import Flask, request, jsonify
    except Exception as e:
        print(f"main.py : Flask non installe ({e}), j'utilise Polling secours, pas Webhook.")
        return None
    app = Flask(__name__)

    @app.route("/", methods=["GET"])
    def accueil():
        # Page d'accueil pour Render, pour verifier que le serveur est en vie
        token, _, petit, gros, _, _, _ = get_config_main()
        return jsonify({
            "status": "KITTRA GARDIEN en vie",
            "cerveau": "OK" if CERVEAU_OK else "NON TROUVE",
            "equipe": "OK" if EQUIPE_OK else "NON TROUVE",
            "petit_8b": petit,
            "gros_70b_3_3": gros,
            "telegram": "OK" if token else "PAS DE TOKEN",
            "heure_abidjan": datetime.now().strftime("%H:%M"),
            "message": "Envoie tes matchs dans Telegram : PSG vs Lorient + Real Madrid vs Clermont"
        })

    @app.route("/webhook", methods=["POST"])
    def webhook():
        # Telegram envoie ici les messages, quand tu as mis WEBHOOK_URL
        try:
            data = request.get_json(force=True, silent=True) or {}
            msg = data.get("message", {})
            texte = msg.get("text", "")
            chat_id = msg.get("chat", {}).get("id")
            if texte and chat_id:
                # On traite dans un thread, pour repondre vite a Telegram, ne pas bloquer
                threading.Thread(target=traiter_message_telegram, args=(chat_id, texte), daemon=True).start()
            return jsonify({"ok": True})
        except Exception as e:
            print(f"main.py : Erreur webhook : {e}\n{traceback.format_exc()}")
            return jsonify({"ok": False, "erreur": str(e)}), 500

    @app.route("/webhook_kittra", methods=["POST"])
    def webhook_kittra():
        # Alias, pour compatibilite avec l'ancien cerveau, si tu as deja mis cette URL dans Telegram
        return webhook()

    @app.route("/test", methods=["GET"])
    def test():
        # Test rapide : /test?equipe_A1=PSG&equipe_B1=Lorient&equipe_A2=Real Madrid&equipe_B2=Clermont
        try:
            A1 = request.args.get("equipe_A1", "PSG")
            B1 = request.args.get("equipe_B1", "Lorient")
            A2 = request.args.get("equipe_A2", "Real Madrid")
            B2 = request.args.get("equipe_B2", "Clermont")
            resultat = demander_au_cerveau(A1, B1, A2, B2)
            return jsonify({"ok": True, "resultat": resultat})
        except Exception as e:
            return jsonify({"ok": False, "erreur": str(e)}), 500

    return app

def demarrer_webhook():
    token, _, _, _, port, webhook_url, _ = get_config_main()
    app = creer_app_flask()
    if app is None:
        print("main.py : Pas de Flask, je passe en Polling secours.")
        polling_secours()
        return
    # Si tu as mis WEBHOOK_URL dans Render, on essaie de le dire a Telegram
    if token and webhook_url and REQUESTS_OK:
        try:
            url_complet = webhook_url.rstrip("/") + "/webhook"
            r = requests.post(f"https://api.telegram.org/bot{token}/setWebhook", json={"url": url_complet}, timeout=10)
            print(f"main.py : Webhook mis a {url_complet} : {r.text[:200]}")
        except Exception as e:
            print(f"main.py : Erreur setWebhook, je continue en Polling si besoin : {e}")
    else:
        print("main.py : Pas de WEBHOOK_URL, j'utilise Polling secours en parallele, pour ne pas rater tes messages.")
        # On lance Polling en fond, en meme temps que Flask, pour ne pas rater
        threading.Thread(target=polling_secours, daemon=True).start()
    print(f"main.py : Serveur Flask demarre sur port {port}...")
    # On lance le travail auto 5h, 12h, 21h en fond
    threading.Thread(target=boucle_travail_auto, daemon=True).start()
    app.run(host="0.0.0.0", port=port, debug=False)

# ========== 9. POINT D'ENTREE - C'EST ICI QUE RENDER LANCE ==========
if __name__ == "__main__":
    print("=" * 60)
    print("KITTRA GARDIEN - main.py - FINAL COMPLET")
    print("=" * 60)
    token, brain_key, petit, gros, port, webhook_url, cles = get_config_main()
    print(f"PETIT 8b rapide : {petit}")
    print(f"GROS 70b 3.3 fort : {gros}")
    print(f"Cerveau : {'OK' if CERVEAU_OK else 'NON TROUVE'}")
    print(f"Equipe : {'OK' if EQUIPE_OK else 'NON TROUVE'}")
    print(f"Telegram : {'OK' if token else 'PAS DE TOKEN - mets TELEGRAM_TOKEN dans Render'}")
    print(f"Cle cerveau : {'OK' if brain_key else 'PAS DE CLE - mets BRAIN_API_KEY dans Render'}")
    print(f"Port : {port}")
    print(f"Webhook URL : {webhook_url if webhook_url else 'PAS DE WEBHOOK_URL - jutilise Polling secours'}")
    print(f"Cles trouvees dans Render : {list(cles.keys())}")
    print("=" * 60)
    print("Je demarre le serveur. J'attends tes messages dans Telegram.")
    print("Envoie : PSG vs Lorient + Real Madrid vs Clermont")
    print("=" * 60)
    try:
        demarrer_webhook()
    except Exception as e:
        print(f"main.py : Erreur fatale demarrage Webhook, je passe en Polling secours : {e}\n{traceback.format_exc()}")
        # Secours ultime : Polling seul, pour ne jamais mourir
        try:
            threading.Thread(target=boucle_travail_auto, daemon=True).start()
            polling_secours()
        except Exception as e2:
            print(f"main.py : Erreur fatale Polling aussi : {e2}")
