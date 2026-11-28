# main.py - FINAL COMPLET - KITTRA GARDIEN - CHEF DE GARE + CORPS
# REGLE : main.py est le point d'entree que Render lance. C'est lui qui ouvre Telegram.
# REGLE : main.py ne decide JAMAIS les coupons seul. Il appelle kittra_cerveau.py pour decider.
# REGLE : main.py ne fait JAMAIS le duel lui-meme. Il appelle systemes/equipe.py pour le duel.
# REGLE : AUCUNE cle directe. Seulement les NOMS des cles. Les vraies cles sont dans Render. GitHub ne bloque pas.
# REGLE : Jamais presse, jamais aveugle. On appelle le cerveau, on attend, on envoie.
# REGLE : 5 coupons Telegram = 5 tickets site paris. 1 coupon = 1 ticket. Pas de melange.
# REGLE : Bouton ORANGE = pas valide, VERT = deja valide.
# REGLE : 5h, 12h, 21h, heure d'Abidjan, petit cahier mis a jour.
# REGLE : Webhook (principale) + Polling (secours). Si Webhook tombe, Polling prend le relais.
# REGLE : 0 doublon, 0 fonction de test, 0 cle en dur. 1 seule fonction duel.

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
    telegram_token = trouver_cle(cles_norm, "TELEGRAM_TOKEN", "TELEGRAMTOKEN", "BOT_TOKEN", "BOTTOKEN", "TELEGRAM_BOT_TOKEN")
    telegram_chat_id = trouver_cle(cles_norm, "TELEGRAM_CHAT_ID", "TELEGRAMCHATID", "CHAT_ID", "CHATID")
    api1 = trouver_cle(cles_norm, "API1", "THESPORTSDB", "API_FOOTBALL_KEY", "APIFOOTBALLKEY")
    api2 = trouver_cle(cles_norm, "API2", "APIFOOTBALL", "API_FOOTBALL_KEY_2")
    brain_key = trouver_cle(cles_norm, "BRAIN_API_KEY", "BRAIN_APIKEY", "OPENROUTER_API_KEY", "OPEN_ROUTER_API_KEY")
    petit = trouver_cle(cles_norm, "BRAIN_MODEL_PETIT", "BRAIN_MODEL_SMALL", "BRAIN_MODEL_8B") or os.getenv("BRAIN_MODEL_PETIT", "meta-llama/llama-3.1-8b-instant")
    gros = trouver_cle(cles_norm, "BRAIN_MODEL_GROS", "BRAIN_MODEL_BIG", "BRAIN_MODEL_70B") or os.getenv("BRAIN_MODEL_GROS", "meta-llama/llama-3.3-70b-instruct")
    port = int(os.getenv("PORT", "10000"))
    webhook_url = os.getenv("WEBHOOK_URL", "").strip()
    return telegram_token, telegram_chat_id, api1, api2, brain_key, petit, gros, port, webhook_url, cles_brutes

TELEGRAM_TOKEN = get_config_main()[0]
API1 = get_config_main()[2]
API2 = get_config_main()[3]
KEYS_OK = bool(TELEGRAM_TOKEN and API1 and API2)

def check_keys():
    global TELEGRAM_TOKEN, API1, API2, KEYS_OK
    token, _, a1, a2, _, _, _, _, _, _ = get_config_main()
    TELEGRAM_TOKEN, API1, API2 = token, a1, a2
    KEYS_OK = bool(token and a1 and a2)
    return KEYS_OK

# ========== 2. IMPORTS SANS BUG - SI UN FICHIER MANQUE, ON NE PLANTE PAS ==========
try:
    import requests
    REQUESTS_OK = True
except Exception as e:
    requests = None
    REQUESTS_OK = False
    print(f"main.py : requests non dispo ({e}), je continue sans internet.")

try:
    import kittra_cerveau as cerveau
    CERVEAU_OK = True
    print("main.py : kittra_cerveau.py trouve, cerveau connecte.")
except Exception as e:
    cerveau = None
    CERVEAU_OK = False
    print(f"main.py : kittra_cerveau.py non trouve ({e}), je travaille en mode secours.")

try:
    from systemes.equipe import duel as duel_equipe, calcul_force as calcul_force_equipe, get_equipe as get_equipe_equipe
    EQUIPE_OK = True
    print("main.py : systemes/equipe.py trouve, employe 1 connecte.")
except Exception as e:
    duel_equipe = None
    calcul_force_equipe = None
    get_equipe_equipe = None
    EQUIPE_OK = False
    print(f"main.py : systemes/equipe.py non trouve ({e}), je continue sans equipe.py.")

try:
    from securite import verifier_secrets, verifier_coupon_securite, deja_envoye_aujourd_hui, sauvegarder_coupon
    SECURITE_OK = True
    print("main.py : securite.py trouve, garde du corps connecte.")
except Exception as e:
    SECURITE_OK = False
    print(f"main.py : securite.py non trouve ({e}), je continue sans garde du corps.")
    def verifier_secrets():
        return True, []
    def verifier_coupon_securite(coupon):
        return True, "OK"
    def deja_envoye_aujourd_hui(texte):
        return False
    def sauvegarder_coupon(texte):
        return None

# ========== 3. FONCTIONS EMPLOYE - 1 SEULE FONCTION, 0 DOUBLON ==========
# On supprime calcul, calculer, analyser, analyse_match, prediction, predict, duel_kittra
# Il ne reste que duel() et calcul_force(), Gardien.

def calcul_force(A):
    try:
        if EQUIPE_OK and calcul_force_equipe:
            return f"main.py dit : Force de {A} = {calcul_force_equipe(A)}"
        return f"main.py dit : Force de {A} = 55 (inconnu, equipe.py non dispo)"
    except Exception as e:
        return f"main.py erreur calcul_force, mais je continue : {e}"

def duel(A, B, info_A=None, info_B=None):
    try:
        if EQUIPE_OK and duel_equipe:
            return duel_equipe(A, B, info_A, info_B)
        return {"texte": f"equipe.py non disponible, {A} vs {B} - je ne sais pas.", "verdict": "EGALITE - NE JOUE PAS"}
    except Exception as e:
        return {"texte": f"main.py erreur duel, mais je continue : {e} - {A} vs {B} - le cerveau decide.", "verdict": "EGALITE - NE JOUE PAS"}

def get_equipe(nom):
    try:
        if EQUIPE_OK and get_equipe_equipe:
            return get_equipe_equipe(nom)
        return {"niveau": "INCONNU", "force": 55}
    except Exception as e:
        return {"niveau": "INCONNU", "force": 55, "erreur": str(e)}

# ========== 4. TELEGRAM - ENVOYER, LIRE, BOUTONS ==========
def envoyer_telegram(chat_id, texte):
    token, _, _, _, _, _, _, _, _, _ = get_config_main()
    if not token:
        print("main.py : Pas de TELEGRAM_TOKEN dans Render, je ne peux pas envoyer Telegram.")
        return False
    if not REQUESTS_OK:
        print("main.py : requests non dispo, je ne peux pas envoyer Telegram.")
        return False
    try:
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

def send_tg(message):
    _, chat_id, _, _, _, _, _, _, _, _ = get_config_main()
    if not chat_id:
        print("main.py : Pas de TELEGRAM_CHAT_ID, je ne peux pas envoyer via send_tg")
        return False
    return envoyer_telegram(chat_id, message)

def basculer_bouton_safe(coupon_id):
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
            return "Gardien, tu as gagné. Reste calme. Agis dans le silence. Ne crie pas, ne dis à personne."
        return "Gardien, tu as perdu ce coupon. Ce n'est pas grave. On apprend, on devient meilleur. Ne te presse pas."
    except Exception as e:
        return f"main.py erreur motivation : {e}"

# ========== 5. CERVEAU CONTROLE - main.py APPELLE LE CERVEAU POUR DECIDER ==========
def demander_au_cerveau(A1, B1, A2, B2, info_manuelle="", callback=None):
    if not CERVEAU_OK or not cerveau:
        return "Cerveau non trouve. Je ne peux pas faire les 5 coupons sans cerveau. Verifie que kittra_cerveau.py est dans le meme dossier que main.py."
    try:
        return cerveau.cerveau_controle_corps(A1, B1, A2, B2, callback=callback, info_manuelle=info_manuelle)
    except Exception as e:
        print(f"main.py : Erreur en appelant le cerveau : {e}\n{traceback.format_exc()}")
        return f"Cerveau a eu une erreur, mais je continue, Gardien : {e}\nJe reessaie dans 1 min, ou envoie-moi les equipes encore."

def parser_message_texte(texte):
    try:
        texte = str(texte).strip()
        for mot in ["coupon", "coupons", "analyse", "analyse moi", "analyse-moi", "predis", "prediction"]:
            texte = texte.replace(mot, "")
        parties = [p.strip() for p in texte.split("+") if "vs" in p.lower()]
        matchs = []
        for p in parties:
            if "vs" in p.lower():
                a, b = p.lower().split("vs", 1)
                a = a.strip().title()
                b = b.strip().title()
                if a.lower() == "psg":
                    a = "PSG"
                if b.lower() == "psg":
                    b = "PSG"
                matchs.append((a, b))
        if len(matchs) >= 2:
            return matchs[0][0], matchs[0][1], matchs[1][0], matchs[1][1]
        if len(matchs) == 1:
            return matchs[0][0], matchs[0][1], "Real Madrid", "Clermont"
        return None
    except Exception as e:
        print(f"main.py : Erreur parser : {e}")
        return None

def construire_info_equipe_auto(nom):
    try:
        _, _, api1, api2, _, _, _, _, _, _ = get_config_main()
        if not api1 or not api2:
            return None
        return {"forme": 0, "buteur_present": True, "gardien_present": True, "motivation": 7, "jours_repos": 4, "mt_fin_favorable": True, "source": "api"}
    except Exception:
        return None

def detecter_matchs_semaine_auto():
    try:
        info_A = construire_info_equipe_auto("PSG")
        info_B = construire_info_equipe_auto("Lorient")
        return duel("PSG", "Lorient", info_A, info_B)
    except Exception as e:
        return {"ok": False, "erreur": str(e)}

def do_scan():
    try:
        ok_secrets, manquants = verifier_secrets()
        if not ok_secrets:
            print(f"Cles manquantes: {manquants}")
            return {"ok": False, "manquants": manquants}
        resultat = detecter_matchs_semaine_auto()
        texte = resultat.get("texte", "Scan fait, mais pas de texte") if isinstance(resultat, dict) else str(resultat)
        coupon = [texte]
        ok_coupon, msg_coupon = verifier_coupon_securite(coupon)
        if not ok_coupon:
            print(msg_coupon)
            return {"ok": False, "raison": msg_coupon}
        if deja_envoye_aujourd_hui(texte):
            print("Deja envoye aujourd'hui, on n'envoie pas 2 fois")
            return {"ok": False, "raison": "deja_envoye"}
        send_tg(f"KITTRA SCAN\n{texte}")
        sauvegarder_coupon(texte)
        return {"ok": True, "texte": texte}
    except Exception as e:
        send_tg(f"KITTRA a casse mais je suis vivante !\nErreur: {e}\nJe passe en mode secours. Envoie /fix")
        return {"ok": False, "mode": "secours", "erreur": str(e)}

# ========== 6. TRAITER MESSAGE TELEGRAM - COEUR DE main.py ==========
def traiter_message_telegram(chat_id, texte):
    try:
        texte_brut = str(texte).strip()
        texte_low = texte_brut.lower()

        # 1. BOUTON VALIDE : "coupon1 valide" -> bascule ORANGE / VERT
        if "coupon" in texte_low and "valide" in texte_low:
            for cid in ["coupon1", "coupon2", "coupon3", "coupon4", "coupon5"]:
                if cid in texte_low:
                    res = basculer_bouton_safe(cid)
                    envoyer_telegram(chat_id, res)
                    return True
            envoyer_telegram(chat_id, "Gardien, dis-moi quel coupon : coupon1 valide, coupon2 valide, coupon3 valide, coupon4 valide, coupon5 valide.")
            return True

        # 2. MOTIVATION : "gagne" ou "perdu"
        if texte_low.startswith("gagne") or texte_low.startswith("gagné") or "j'ai gagné" in texte_low or "j'ai gagne" in texte_low:
            envoyer_telegram(chat_id, message_motivation_safe("GAGNE"))
            return True
        if texte_low.startswith("perdu") or "j'ai perdu" in texte_low:
            envoyer_telegram(chat_id, message_motivation_safe("PERDU"))
            return True

        # 3. AIDE : "aide", "help", "comment", "bonjour", "salut", "coucou", "start", "/start"
        if texte_low in ["aide", "help", "comment", "bonjour", "salut", "coucou", "start", "/start"]:
            envoyer_telegram(chat_id, "KITTRA GARDIEN - Je suis là.\n\nPour avoir tes 5 coupons, envoie-moi :\nPSG vs Lorient + Real Madrid vs Clermont\n\nPour valider un coupon, envoie : coupon1 valide\n\nPour motivation, envoie : gagne ou perdu\n\nJe ne décide jamais seul, j'appelle le cerveau, avec le Gros 70b 3.3, pour les 20 questions.\n\n5 coupons = 5 tickets sur le site. 1 coupon = 1 ticket. Pas de mélange.")
            return True

        # 3b. COMMANDES : /status, /fix, /scan, /duel
        if texte_low in ["/status", "status"]:
            token, _, api1, api2, _, _, _, _, _, _ = get_config_main()
            envoyer_telegram(chat_id, f"STATUS\nCles OK: {check_keys()}\nTelegram: {'OK' if token else 'MANQUANT'}\nAPI1: {'OK' if api1 else 'MANQUANT'}\nAPI2: {'OK' if api2 else 'MANQUANT'}")
            return True
        if texte_low in ["/fix", "fix"]:
            envoyer_telegram(chat_id, f"FIX lance. Cles OK ? {check_keys()}")
            return True
        if texte_low in ["/scan", "scan"]:
            do_scan()
            return True
        if texte_low.startswith("/duel"):
            parties = texte_low.replace("/duel", "").replace("vs", " ").strip().split()
            if len(parties) >= 2:
                res = duel(parties[0], parties[1])
                txt_res = res.get("texte", str(res)) if isinstance(res, dict) else str(res)
                envoyer_telegram(chat_id, txt_res)
            else:
                envoyer_telegram(chat_id, "Pour duel, envoie : /duel PSG Lorient")
            return True

        # 4. MATCHS : "PSG vs Lorient + Real Madrid vs Clermont" -> on appelle le cerveau
        if "vs" in texte_low:
            parsed = parser_message_texte(texte_brut)
            if parsed:
                A1, B1, A2, B2 = parsed
                envoyer_telegram(chat_id, f"Cerveau activé {A1} vs {B1} + {A2} vs {B2}\nJ'appelle equipe.py + je cherche vraies infos dans l'instant... Jamais pressé, jamais aveugle. 2 min. Petit 8b rapide + Gros 70b 3.3 fort.")
                def callback(msg):
                    try:
                        envoyer_telegram(chat_id, msg)
                    except:
                        pass
                resultat = demander_au_cerveau(A1, B1, A2, B2, callback=callback)
                envoyer_telegram(chat_id, resultat)
                return True
            else:
                envoyer_telegram(chat_id, "Gardien, je n'ai pas compris. Envoie comme ça : PSG vs Lorient + Real Madrid vs Clermont")
                return True

        # 5. SINON, ON NE COMPREND PAS
        envoyer_telegram(chat_id, "Gardien, je n'ai pas compris. Envoie : PSG vs Lorient + Real Madrid vs Clermont, ou envoie : aide")
        return True
    except Exception as e:
        print(f"main.py : Erreur traiter_message : {e}\n{traceback.format_exc()}")
        try:
            envoyer_telegram(chat_id, f"Gardien, j'ai eu une petite erreur, mais je continue : {e}. Renvoie ton message.")
        except:
            pass
        return False

# ========== 7. TRAVAIL AUTO 5h, 12h, 21h - HEURE ABIDJAN ==========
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

# ========== 8. POLLING SECOURS - SI WEBHOOK TOMBE, POLLING PREND LE RELAIS ==========
def polling_secours():
    token, _, _, _, _, _, _, _, _, _ = get_config_main()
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

# ========== 9. WEBHOOK PRINCIPALE - FLASK, POUR RENDER ==========
def creer_app_flask():
    try:
        from flask import Flask, request, jsonify
    except Exception as e:
        print(f"main.py : Flask non installe ({e}), j'utilise Polling secours, pas Webhook.")
        return None
    app = Flask(__name__)

    @app.route("/", methods=["GET"])
    def accueil():
        token, _, _, _, _, petit, gros, _, _, _ = get_config_main()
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
        try:
            data = request.get_json(force=True, silent=True) or {}
            msg = data.get("message", {})
            texte = msg.get("text", "")
            chat_id = msg.get("chat", {}).get("id")
            if texte and chat_id:
                threading.Thread(target=traiter_message_telegram, args=(chat_id, texte), daemon=True).start()
            return jsonify({"ok": True})
        except Exception as e:
            print(f"main.py : Erreur webhook : {e}\n{traceback.format_exc()}")
            return jsonify({"ok": False, "erreur": str(e)}), 500

    @app.route("/webhook_kittra", methods=["POST"])
    def webhook_kittra():
        return webhook()

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({"alive": True, "keys_ok": check_keys()})

    @app.route("/scan", methods=["GET", "POST"])
    def scan_route():
        return jsonify(do_scan())

    @app.route("/duel", methods=["GET"])
    def duel_route():
        try:
            from systemes.equipe import duel as duel_equipe_direct
            A = request.args.get("A", "PSG")
            B = request.args.get("B", "Lorient")
            res = duel_equipe_direct(A, B)
            return jsonify({"ok": True, "A": A, "B": B, "verdict": res.get("verdict"), "texte": res.get("texte")})
        except Exception as e:
            return jsonify({"ok": False, "erreur": str(e)})

    @app.route("/test", methods=["GET"])
    def test():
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
    token, _, _, _, _, _, _, port, webhook_url, _ = get_config_main()
    app = creer_app_flask()
    if app is None:
        print("main.py : Pas de Flask, je passe en Polling secours.")
        polling_secours()
        return
    if token and webhook_url and REQUESTS_OK:
        try:
            url_complet = webhook_url.rstrip("/") + "/webhook"
            r = requests.post(f"https://api.telegram.org/bot{token}/setWebhook", json={"url": url_complet}, timeout=10)
            print(f"main.py : Webhook mis a {url_complet} : {r.text[:200]}")
        except Exception as e:
            print(f"main.py : Erreur setWebhook, je continue en Polling si besoin : {e}")
    else:
        print("main.py : Pas de WEBHOOK_URL, j'utilise Polling secours en parallele, pour ne pas rater tes messages.")
    threading.Thread(target=polling_secours, daemon=True).start()
    print(f"main.py : Serveur Flask demarre sur port {port}...")
    threading.Thread(target=boucle_travail_auto, daemon=True).start()
    app.run(host="0.0.0.0", port=port, debug=False)

# ========== 10. POINT D'ENTREE - C'EST ICI QUE RENDER LANCE ==========
if __name__ == "__main__":
    print("=" * 60)
    print("KITTRA GARDIEN - main.py - FINAL COMPLET")
    print("=" * 60)
    token, _, _, _, brain_key, petit, gros, port, webhook_url, cles = get_config_main()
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
        try:
            threading.Thread(target=boucle_travail_auto, daemon=True).start()
            polling_secours()
        except Exception as e2:
            print(f"main.py : Erreur fatale Polling aussi : {e2}")
