# main.py - KITTRA GARDIEN - Polling seul, sans Flask
# Ecoute getUpdates toutes les 2 sec, envoie sendMessage, gère InlineKeyboard + callback
# Commandes : /start, gagne, perdu, coupon1 valide, /status, /scan, /duel, PSG vs Lorient
import os, time, requests
from kittra_cerveau import cerveau_controle_corps, charger_memoire, basculer_bouton
from securite import verifier_secrets
from systemes.equipe import duel

TOKEN = os.getenv("TELEGRAM_TOKEN", "") or os.getenv("BOT_TOKEN", "")
BASE = f"https://api.telegram.org/bot{TOKEN}"
PHRASE_BOUTON = "Le bouton 🟠 ORANGE signifie que tu n'as pas encore joué et que tu peux jouer, tandis que le bouton 🟢 VERT signifie que tu as déjà joué et que tu ne dois pas rejouer."

def envoyer(chat_id, texte, boutons=None):
    payload = {"chat_id": chat_id, "text": texte[:4000]}
    if boutons:
        payload["reply_markup"] = {"inline_keyboard": boutons}
    try:
        requests.post(f"{BASE}/sendMessage", json=payload, timeout=15)
        return True
    except Exception as e:
        print(e); return False

def boutons_coupons(coupons, memoire):
    lignes = []
    for c in coupons:
        etat = memoire.get("boutons", {}).get(c["id"], "ORANGE")
        emoji = "🟢" if etat == "VERT" else "🟠"
        txt = f"{emoji} {c['nom'][:24]} - {'Deja valide ✅' if etat=='VERT' else 'Jai valide'}"
        lignes.append([{"text": txt, "callback_data": f"valide_{c['id']}"}])
    return lignes

def lancer_bot():
    print("KITTRA GARDIEN polling lancé...")
    verifier_secrets()
    offset = 0
    while True:
        try:
            r = requests.get(f"{BASE}/getUpdates", params={"offset": offset, "timeout": 2}, timeout=10).json()
            for upd in r.get("result", []):
                offset = upd["update_id"] + 1
                # --- CALLBACK BOUTON CLIQUÉ ---
                if "callback_query" in upd:
                    cb = upd["callback_query"]
                    cid = cb["data"].replace("valide_", "")
                    chat_id = cb["message"]["chat"]["id"]
                    msg_id = cb["message"]["message_id"]
                    memoire = charger_memoire()
                    deja = memoire.get("boutons", {}).get(cid, "ORANGE")
                    if deja == "VERT":
                        requests.post(f"{BASE}/answerCallbackQuery", json={"callback_query_id": cb["id"], "text": "Deja valide, ne rejoue pas!", "show_alert": True})
                        continue
                    msg = basculer_bouton(cid)  # ORANGE -> VERT
                    coupons = memoire.get("derniers_coupons", [])
                    if coupons:
                        try:
                            requests.post(f"{BASE}/editMessageReplyMarkup", json={"chat_id": chat_id, "message_id": msg_id, "reply_markup": {"inline_keyboard": boutons_coupons(coupons, charger_memoire())}}, timeout=10)
                        except: pass
                    requests.post(f"{BASE}/answerCallbackQuery", json={"callback_query_id": cb["id"], "text": "Valide ✅ Bouton devenu VERT"})
                    envoyer(chat_id, msg)
                    continue
                msg = upd.get("message", {})
                chat_id = msg.get("chat", {}).get("id")
                texte = msg.get("text", "").strip()
                if not texte or not chat_id: continue
                low = texte.lower()
                if low in ["/start", "bonjour", "salut"]:
                    envoyer(chat_id, "🧠 KITTRA GARDIEN\nJ'appelle le cerveau.\nEnvoie: PSG vs Lorient\nOu: /scan pour auto\nOu: /status\n" + PHRASE_BOUTON)
                elif low == "/status":
                    m = charger_memoire()
                    envoyer(chat_id, f"📊 Memoire: {len(m.get('equipes',{}))} equipes, {len(m.get('historique_coupons',[]))} coupons.\nBoutons: {m.get('boutons',{})}\n{PHRASE_BOUTON}")
                elif low.startswith("/duel"):
                    try:
                        p = texte.replace("/duel","").split("vs")
                        envoyer(chat_id, duel(p[0].strip(), p[1].strip()))
                    except: envoyer(chat_id, "Ecris: /duel PSG vs Lorient")
                elif low.startswith("coupon") and "valide" in low:
                    cid = low.split()[0]
                    envoyer(chat_id, basculer_bouton(cid))
                elif low == "gagne":
                    envoyer(chat_id, "Gardien, tu as gagne. Reste calme. Agis dans le silence. Ne dis a personne.")
                elif low == "perdu":
                    envoyer(chat_id, "Gardien, ce n'est pas grave. On apprend. On attend 21h. Ne joue pas pour recuperer.")
                elif low == "/scan" or "vs" in low:
                    envoyer(chat_id, "🧠 Cerveau active... Jamais presse, jamais aveugle. 2 min.")
                    if low == "/scan":
                        res, coupons = cerveau_controle_corps("PSG", "Lorient", "Real Madrid", "Clermont")
                    else:
                        try:
                            p = texte.replace("/analyse","").split("vs")
                            A = p[0].strip().title(); B = p[1].strip().title()
                            res, coupons = cerveau_controle_corps(A, B, "Real Madrid", "Clermont")
                        except:
                            res, coupons = cerveau_controle_corps("PSG", "Lorient", "Real Madrid", "Clermont")
                    m = charger_memoire()
                    envoyer(chat_id, res + f"\n\n{PHRASE_BOUTON}", boutons=boutons_coupons(coupons, m))
                else:
                    envoyer(chat_id, "Envoie: PSG vs Lorient")
        except Exception as e:
            print(f"Erreur Telegram: {e}"); time.sleep(5)

if __name__ == "__main__":
    lancer_bot()
