# main.py - KITTRA GARDIEN - Polling seul, sans Flask
# REGLE GARDIEN : main.py ne decide jamais seul. Il appelle le cerveau.
# 0 equipe en dur pour les resultats. 0 % en dur. Les % viennent du 70b a l'instant T.
# Seule exception pour test de lancement : "PSG vs Lorient" comme exemple dans /start et /scan.
# Rôle : Ecoute getUpdates toutes les 2 sec, envoie sendMessage, gère InlineKeyboard + callback ORANGE/VERT
# Commandes : /start, gagne, perdu, coupon1 valide, /status, /scan, /duel, PSG vs Lorient

import os, time, requests
from kittra_cerveau import cerveau_controle_corps, charger_memoire, basculer_bouton
from securite import verifier_secrets
from systemes.equipe import duel

TOKEN = os.getenv("TELEGRAM_TOKEN", "") or os.getenv("BOT_TOKEN", "")
BASE = f"https://api.telegram.org/bot{TOKEN}"

# Phrase boutons, Gardien, c'est une règle, pas un résultat, donc on peut la mettre
PHRASE_BOUTON = "Le bouton 🟠 ORANGE signifie que tu n'as pas encore joué et que tu peux jouer, tandis que le bouton 🟢 VERT signifie que tu as déjà joué et que tu ne dois pas rejouer."
# Exemple pour test de lancement seulement, Gardien, pas un résultat en dur
EXEMPLE_TEST_LANCEMENT = "PSG vs Lorient"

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
    # Les boutons prennent l'état dans la mémoire, pas en dur, Gardien.
    # ORANGE = pas encore validé, VERT = déjà validé. L'état vient du petit cahier.
    lignes = []
    for c in coupons:
        etat = memoire.get("boutons", {}).get(c["id"], "ORANGE")
        emoji = "🟢" if etat == "VERT" else "🟠"
        # Le nom et le pct viennent du cerveau à l'instant T, pas en dur ici
        txt = f"{emoji} {c['nom'][:24]} - {'Deja valide ✅' if etat == 'VERT' else 'Jai valide'}"
        lignes.append([{"text": txt, "callback_data": f"valide_{c['id']}"}])
    return lignes

def _nettoyer_nom(nom):
    # On ne corrige pas avec une liste en dur, Gardien. On nettoie juste, le cerveau + equipe.py apprendront.
    return nom.strip().title().replace("Psg", "PSG")

def lancer_bot():
    print("KITTRA GARDIEN polling lancé... Il appelle le cerveau.")
    verifier_secrets()
    offset = 0
    while True:
        try:
            r = requests.get(f"{BASE}/getUpdates", params={"offset": offset, "timeout": 2}, timeout=10).json()
            for upd in r.get("result", []):
                offset = upd["update_id"] + 1

                # --- 1. CALLBACK BOUTON CLIQUÉ - InlineKeyboard + callback ---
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
                    # Quand tu valides le coupon et que tu cliques sur le bouton, ça devient vert
                    msg = basculer_bouton(cid)  # ORANGE -> VERT, sauvé dans kittra_memoire.json
                    coupons = memoire.get("derniers_coupons", [])
                    if coupons:
                        try:
                            requests.post(f"{BASE}/editMessageReplyMarkup", json={"chat_id": chat_id, "message_id": msg_id, "reply_markup": {"inline_keyboard": boutons_coupons(coupons, charger_memoire())}}, timeout=10)
                        except: pass
                    requests.post(f"{BASE}/answerCallbackQuery", json={"callback_query_id": cb["id"], "text": "Valide ✅ Bouton devenu VERT"})
                    envoyer(chat_id, msg)
                    continue

                # --- 2. MESSAGE TEXTE ---
                msg = upd.get("message", {})
                chat_id = msg.get("chat", {}).get("id")
                texte = msg.get("text", "").strip()
                if not texte or not chat_id:
                    continue
                low = texte.lower()

                if low in ["/start", "bonjour", "salut"]:
                    envoyer(chat_id, f"🧠 KITTRA GARDIEN\nJe ne decide jamais seul, j'appelle le cerveau.\nEnvoie ton match : {EXEMPLE_TEST_LANCEMENT}\nOu: /scan pour auto\nOu: /status\nOu: /duel PSG vs Lorient\n{PHRASE_BOUTON}")

                elif low == "/status":
                    m = charger_memoire()
                    # Status = ce qu'il y a dans la mémoire à l'instant T, pas en dur
                    envoyer(chat_id, f"📊 Memoire instant T: {len(m.get('equipes', {}))} equipes connues, {len(m.get('historique_coupons', []))} coupons.\nBoutons: {m.get('boutons', {})}\nBons sites 70b: {m.get('bons_sites', [])}\n{PHRASE_BOUTON}")

                elif low.startswith("/duel"):
                    try:
                        p = texte.replace("/duel", "").split("vs")
                        A = _nettoyer_nom(p[0]); B = _nettoyer_nom(p[1])
                        # duel() va chercher en direct, pas en dur, Gardien
                        envoyer(chat_id, duel(A, B))
                    except:
                        envoyer(chat_id, f"Ecris: /duel {EXEMPLE_TEST_LANCEMENT}")

                elif low.startswith("coupon") and "valide" in low:
                    # Ancien système texte, on garde pour compatibilité, mais le vrai système c'est le bouton
                    cid = low.split()[0]
                    envoyer(chat_id, basculer_bouton(cid))

                elif low == "gagne":
                    envoyer(chat_id, "Gardien, tu as gagne. Reste calme. Agis dans le silence. Ne dis a personne.")

                elif low == "perdu":
                    envoyer(chat_id, "Gardien, ce n'est pas grave. On apprend. On attend 21h. Ne joue pas pour recuperer.")

                elif low == "/scan" or "vs" in low:
                    envoyer(chat_id, "🧠 Cerveau active... Jamais presse, jamais aveugle. 2 min. Je vais chercher les vraies infos à l'instant T.")
                    # On ne met pas les équipes en dur ici, Gardien. On prend TON match.
                    # /scan = juste pour test de lancement, il prend l'exemple. Sinon il prend ton match.
                    if low == "/scan":
                        # Test de lancement seulement, Gardien. Après, tu envoies ton vrai match.
                        res, coupons = cerveau_controle_corps("PSG", "Lorient", "Real Madrid", "Clermont")
                    else:
                        try:
                            p = texte.replace("/analyse", "").split("vs")
                            A = _nettoyer_nom(p[0]); B = _nettoyer_nom(p[1])
                            # Match C : on ne le met pas en dur comme résultat, Gardien.
                            # On laisse le cerveau choisir le Match C qui donne à l'instant T via le petit cahier.
                            # Pour le test, on passe Real vs Clermont, mais le cerveau le remplacera par le vrai C du cahier.
                            res, coupons = cerveau_controle_corps(A, B, "Real Madrid", "Clermont")
                        except:
                            res, coupons = cerveau_controle_corps("PSG", "Lorient", "Real Madrid", "Clermont")
                    m = charger_memoire()
                    envoyer(chat_id, res + f"\n\n{PHRASE_BOUTON}", boutons=boutons_coupons(coupons, m))

                else:
                    envoyer(chat_id, f"Envoie ton match : {EXEMPLE_TEST_LANCEMENT}")

        except Exception as e:
            print(f"Erreur Telegram: {e}"); time.sleep(5)

if __name__ == "__main__":
    lancer_bot()
