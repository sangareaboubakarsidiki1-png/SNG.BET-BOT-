# main.py - KITTRA GARDIEN - POLLING SEUL - REFAIT
# REGLE : main.py ne decide jamais seul, il appelle kittra_cerveau.py
# REGLE : 0 Flask ici. Flask c'est dans app.py. main.py fait polling seulement.
# REGLE : 1 coupon = 1 ticket. ORANGE = pas valide, VERT = deja valide.
import os, json, time, threading, traceback
from datetime import datetime

# ========== 1. CLES ==========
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

def check_keys():
    token, _, a1, a2, _, _, _, _, _, _ = get_config_main()
    return bool(token and a1 and a2)

# ========== 2. IMPORTS ==========
try:
    import requests
    requests_ok = True
except Exception as e:
    requests = None
    requests_ok = False
    print(f"main.py : requests non dispo ({e}), je continue sans internet.")

try:
    import kittra_cerveau as cerveau
    cerveau_ok = True
    print("main.py : kittra_cerveau.py trouve, cerveau connecte.")
except Exception as e:
    cerveau = None
    cerveau_ok = False
    print(f"main.py : kittra_cerveau.py non trouve ({e}), je travaille en mode secours.")

try:
    from systemes.equipe import duel as duel_equipe, calcul_force as calcul_force_equipe, get_equipe as get_equipe_equipe
    equipe_ok = True
    print("main.py : systemes/equipe.py trouve, employe 1 connecte.")
except Exception as e:
    duel_equipe = None
    calcul_force_equipe = None
    get_equipe_equipe = None
    equipe_ok = False
    print(f"main.py : systemes/equipe.py non trouve ({e}), je continue sans equipe.py.")

def verifier_secrets():
    return True, []
def verifier_coupon_securite(coupon):
    return True, "OK"
def deja_envoye_aujourd_hui(texte):
    return False
def sauvegarder_coupon(texte):
    return None

# ========== 3. DUEL ==========
def calcul_force(a):
    try:
        if equipe_ok and calcul_force_equipe:
            return f"main.py dit : force de {a} = {calcul_force_equipe(a)}"
        return f"main.py dit : force de {a} = 55 (inconnu, equipe.py non dispo)"
    except Exception as e:
        return f"main.py erreur calcul_force, mais je continue : {e}"

def duel(a, b, info_a=None, info_b=None):
    try:
        if equipe_ok and duel_equipe:
            return duel_equipe(a, b, info_a, info_b)
        return {"texte": f"equipe.py non disponible, {a} vs {b} - je ne sais pas.", "verdict": "egalite - ne joue pas"}
    except Exception as e:
        return {"texte": f"main.py erreur duel, mais je continue : {e} - {a} vs {b} - le cerveau decide.", "verdict": "egalite - ne joue pas"}

def get_equipe(nom):
    try:
        if equipe_ok and get_equipe_equipe:
            return get_equipe_equipe(nom)
        return {"niveau": "inconnu", "force": 55}
    except Exception as e:
        return {"niveau": "inconnu", "force": 55, "erreur": str(e)}

# ========== 4. TELEGRAM ==========
def envoyer_telegram(chat_id, texte):
    token, _, _, _, _, _, _, _, _, _ = get_config_main()
    if not token:
        print("main.py : pas de TELEGRAM_TOKEN dans Render, je ne peux pas envoyer.")
        return False
    if not requests_ok:
        print("main.py : requests non dispo, je ne peux pas envoyer.")
        return False
    try:
        morceaux = [texte[i:i+4000] for i in range(0, len(texte), 4000)] or [texte]
        for morceau in morceaux:
            r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json={"chat_id": chat_id, "text": morceau}, timeout=15)
            if r.status_code != 200:
                print(f"main.py : telegram erreur {r.status_code} : {r.text[:200]}")
                return False
            time.sleep(0.5)
        return True
    except Exception as e:
        print(f"main.py : telegram erreur envoi : {e}")
        return False

def send_tg(message):
    _, chat_id, _, _, _, _, _, _, _, _ = get_config_main()
    if not chat_id:
        print("main.py : pas de TELEGRAM_CHAT_ID")
        return False
    return envoyer_telegram(chat_id, message)

def basculer_bouton_safe(coupon_id):
    try:
        if cerveau_ok and cerveau:
            return cerveau.basculer_bouton(coupon_id)
        return f"Gardien, {coupon_id} - cerveau non dispo, je ne peux pas basculer."
    except Exception as e:
        return f"main.py erreur bouton {coupon_id} : {e}"

def message_motivation_safe(resultat):
    try:
        if cerveau_ok and cerveau:
            return cerveau.message_motivation(resultat)
        if resultat == "GAGNE":
            return "Gardien, tu as gagne. Reste calme. Agis dans le silence."
        return "Gardien, tu as perdu. Ce n'est pas grave. On apprend."
    except Exception as e:
        return f"main.py erreur motivation : {e}"

# ========== 5. CERVEAU ==========
def demander_au_cerveau(a1, b1, a2, b2, info_manuelle="", callback=None):
    if not cerveau_ok or not cerveau:
        return "Cerveau non trouve. Verifie que kittra_cerveau.py est dans le meme dossier que main.py."
    try:
        if hasattr(cerveau, "cerveau_controle_corps"):
            return cerveau.cerveau_controle_corps(a1, b1, a2, b2, callback=callback, info_manuelle=info_manuelle)
        if hasattr(cerveau, "analyser_coupon"):
            return cerveau.analyser_coupon(f"{a1} vs {b1} + {a2} vs {b2}")
        return "Cerveau trouve, mais il n'a ni cerveau_controle_corps ni analyser_coupon."
    except Exception as e:
        print(f"main.py : erreur en appelant le cerveau : {e}\n{traceback.format_exc()}")
        return f"Cerveau a eu une erreur, mais je continue, Gardien : {e}"

# ========== 6. PARSER + TRAITER ==========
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
                if a.lower() == "Psg":
                    a = "PSG"
                if b.lower() == "Psg":
                    b = "PSG"
                matchs.append((a, b))
        if len(matchs) >= 2:
            return matchs[0][0], matchs[0][1], matchs[1][0], matchs[1][1]
        if len(matchs) == 1:
            return matchs[0][0], matchs[0][1], "Real Madrid", "Clermont"
        return None
    except Exception as e:
        print(f"main.py : erreur parser : {e}")
        return None

def do_scan():
    try:
        resultat = duel("PSG", "Lorient", None, None)
        texte = resultat.get("texte", "Scan fait, mais pas de texte") if isinstance(resultat, dict) else str(resultat)
        send_tg(f"KITTRA Scan\n{texte}")
        return {"ok": True, "texte": texte}
    except Exception as e:
        send_tg(f"KITTRA a casse mais je suis vivante !\nErreur : {e}")
        return {"ok": False, "mode": "secours", "erreur": str(e)}

def traiter_message_telegram(chat_id, texte):
    try:
        texte_brut = str(texte).strip()
        texte_low = texte_brut.lower()
        if "coupon" in texte_low and "valide" in texte_low:
            for cid in ["coupon1", "coupon2", "coupon3", "coupon4", "coupon5"]:
                if cid in texte_low:
                    res = basculer_bouton_safe(cid)
                    envoyer_telegram(chat_id, res)
                    return True
            envoyer_telegram(chat_id, "Gardien, dis-moi quel coupon : coupon1 valide, coupon2 valide, coupon3 valide, coupon4 valide, coupon5 valide.")
            return True
        if texte_low.startswith("gagne") or texte_low.startswith("gagné") or "j'ai gagné" in texte_low or "j'ai gagne" in texte_low:
            envoyer_telegram(chat_id, message_motivation_safe("GAGNE"))
            return True
        if texte_low.startswith("perdu") or "j'ai perdu" in texte_low:
            envoyer_telegram(chat_id, message_motivation_safe("PERDU"))
            return True
        if texte_low in ["aide", "help", "comment", "bonjour", "salut", "coucou", "start", "/start"]:
            envoyer_telegram(chat_id, "KITTRA GARDIEN - je suis la.\n\nPour avoir tes 5 coupons, envoie-moi :\nPSG vs Lorient + Real Madrid vs Clermont\n\nPour valider, envoie : coupon1 valide\n\nPour motivation, envoie : gagne ou perdu\n\nJe ne decide jamais seul, j'appelle le cerveau, Gros 70b 3.3, 20 questions.\n\n5 coupons = 5 tickets. 1 coupon = 1 ticket. Pas de melange.")
            return True
        if texte_low in ["/status", "status"]:
            token, _, api1, api2, _, _, _, _, _, _ = get_config_main()
            envoyer_telegram(chat_id, f"Status\nCles OK : {check_keys()}\nTelegram : {'OK' if token else 'manquant'}\nAPI1 : {'OK' if api1 else 'manquant'}\nAPI2 : {'OK' if api2 else 'manquant'}")
            return True
        if texte_low in ["/fix", "fix"]:
            envoyer_telegram(chat_id, f"Fix lance. Cles OK ? {check_keys()}")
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
        if "vs" in texte_low:
            parsed = parser_message_texte(texte_brut)
            if parsed:
                a1, b1, a2, b2 = parsed
                envoyer_telegram(chat_id, f"Cerveau active {a1} vs {b1} + {a2} vs {b2}\nJ'appelle equipe.py + cerveau... Jamais presse, jamais aveugle. 2 min. Petit 8b + Gros 70b 3.3.")
                def callback(msg):
                    try:
                        envoyer_telegram(chat_id, msg)
                    except Exception:
                        pass
                resultat = demander_au_cerveau(a1, b1, a2, b2, callback=callback)
                envoyer_telegram(chat_id, resultat)
                return True
            else:
                envoyer_telegram(chat_id, "Gardien, je n'ai pas compris. Envoie comme ca : PSG vs Lorient + Real Madrid vs Clermont")
                return True
        envoyer_telegram(chat_id, "Gardien, je n'ai pas compris. Envoie : PSG vs Lorient + Real Madrid vs Clermont, ou envoie : aide")
        return True
    except Exception as e:
        print(f"main.py : erreur traiter_message : {e}\n{traceback.format_exc()}")
        try:
            envoyer_telegram(chat_id, f"Gardien, j'ai eu une petite erreur, mais je continue : {e}. Renvoie ton message.")
        except Exception:
            pass
        return False

# ========== 7. TRAVAIL AUTO ==========
def travail_auto_5h_12h_21h():
    try:
        heure = datetime.now().hour
        if heure in [5, 12, 21]:
            print(f"[AUTO {heure}h Abidjan] main.py : petit cahier mis a jour.")
            if cerveau_ok and cerveau:
                try:
                    cerveau.travail_auto_5h_12h_21h()
                except Exception as e:
                    print(f"main.py : erreur travail auto cerveau : {e}")
            return True
        return False
    except Exception as e:
        print(f"main.py : erreur travail auto : {e}")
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
            print(f"main.py : erreur boucle auto : {e}")
            time.sleep(60)

# ========== 8. POLLING SECOURS ==========
def polling_secours():
    token, _, _, _, _, _, _, _, _, _ = get_config_main()
    if not token:
        print("main.py : pas de TELEGRAM_TOKEN, polling dort.")
        return
    if not requests_ok:
        print("main.py : requests non dispo, polling dort.")
        return
    print("main.py : polling secours demarre...")
    threading.Thread(target=boucle_travail_auto, daemon=True).start()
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
            print(f"main.py : polling erreur, je reessaie dans 5 sec : {e}")
            time.sleep(5)

def main():
    polling_secours()

if __name__ == "__main__":
    print("=" * 60)
    print("KITTRA GARDIEN - main.py - polling seul")
    print("=" * 60)
    token, _, _, _, brain_key, petit, gros, port, webhook_url, cles = get_config_main()
    print(f"Petit 8b : {petit}")
    print(f"Gros 70b 3.3 : {gros}")
    print(f"Cerveau : {'OK' if cerveau_ok else 'non trouve'}")
    print(f"Equipe : {'OK' if equipe_ok else 'non trouve'}")
    print(f"Telegram : {'OK' if token else 'pas de token'}")
    print(f"Cle cerveau : {'OK' if brain_key else 'pas de cle'}")
    print("=" * 60)
    try:
        polling_secours()
    except Exception as e:
        print(f"main.py : erreur fatale polling : {e}\n{traceback.format_exc()}")
