# app.py - Flask seul pour Render - VERSION NETTOYEE
# ROLE : LA PORTE - Elle ecoute Telegram et Render, elle ne decide rien
# REGLE : Aucune logique de duel ici, aucune logique de coupon ici.
# REGLE : Pour le duel, elle appelle systemes/equipe.py -> duel()
# REGLE : Pour le scan / coupon, elle appelle main.py -> do_scan() qui appelle kittra_cerveau.py
# REGLE : 0 doublon, 0 fonction de test, 0 cle directe. Les cles sont dans main.py
# ROUTES :
# / -> Render verifie que la porte est ouverte
# /health -> Render verifie que le bot est vivant
# /webhook -> Telegram envoie /start /status /fix /scan /duel
# /scan -> Lance un scan manuel, sans Telegram
# /duel?A=PSG&B=Lorient -> Teste equipe.py avec web seul, sans Telegram
# /source -> Dit d'ou vient la derniere info : api / web_seul_sans_cle / base_fixe

import os
import threading
import time
from flask import Flask, request, jsonify

import main as bot
from systemes.equipe import duel as duel_equipe

app = Flask(__name__)

# Memoire simple pour /source, Gardien : on garde juste la derniere source
# On ne fait pas de base de donnees, on garde en memoire, c'est leger
DERNIERE_SOURCE = {"A": "-", "B": "-", "source_A": "-", "source_B": "-", "verdict": "-", "texte": "-"}

# ========== ROUTE 1 : PORTE POUR RENDER ==========
@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "KITTRA en ligne", "keys_ok": bot.KEYS_OK})

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"alive": True, "keys_ok": bot.KEYS_OK})

# ========== ROUTE 2 : WEBHOOK TELEGRAM ==========
@app.route("/webhook", methods=["POST"])
def webhook():
    try:
        data = request.get_json(force=True, silent=True) or {}
        msg = data.get("message", {})
        txt = msg.get("text", "").lower().strip()

        if txt == "/start":
            bot.send_tg(f"KITTRA en ligne Gardien.\nCles OK ? {bot.KEYS_OK}\nCommandes: /start /status /fix /scan /duel PSG Lorient")
        elif txt == "/status":
            bot.send_tg(f"STATUS\nCles OK: {bot.KEYS_OK}\nTelegram: {'OK' if bot.TELEGRAM_TOKEN else 'MANQUANT'}\nAPI1: {'OK' if bot.API1 else 'MANQUANT'}\nAPI2: {'OK' if bot.API2 else 'MANQUANT'}")
        elif txt == "/fix":
            bot.send_tg(f"FIX lance. Cles OK ? {bot.check_keys()}")
        elif txt == "/scan":
            bot.do_scan()
        elif txt.startswith("/duel"):
            # Exemple sur Telegram : /duel PSG Lorient ou /duel PSG vs Lorient
            # On ne fait pas le duel ici, Gardien, on demande a equipe.py
            parties = txt.replace("/duel", "").replace("vs", " ").strip().split()
            if len(parties) >= 2:
                equipe_A = parties[0]
                equipe_B = parties[1]
                resultat = duel_equipe(equipe_A, equipe_B)
                # On memorise pour /source
                DERNIERE_SOURCE["A"] = equipe_A
                DERNIERE_SOURCE["B"] = equipe_B
                DERNIERE_SOURCE["source_A"] = resultat.get("A", {}).get("source", "-") if resultat.get("A") else "-"
                DERNIERE_SOURCE["source_B"] = resultat.get("B", {}).get("source", "-") if resultat.get("B") else "-"
                DERNIERE_SOURCE["verdict"] = resultat.get("verdict", "-")
                DERNIERE_SOURCE["texte"] = resultat.get("texte", "-")
                bot.send_tg(resultat.get("texte", "Duel fait, mais pas de texte"))
            else:
                bot.send_tg("Pour duel, envoie : /duel PSG Lorient\nExemple : /duel PSG Lorient")
        else:
            bot.send_tg(f"Recu: {txt}\nEssaye /status ou /fix ou /duel PSG Lorient")
        return jsonify({"ok": True}), 200
    except Exception as e:
        try:
            bot.send_tg(f"Erreur webhook: {e}")
        except:
            pass
        return jsonify({"ok": False}), 200

# ========== ROUTE 3 : SCAN MANUEL, SANS TELEGRAM ==========
@app.route("/scan", methods=["GET", "POST"])
def scan():
    try:
        result = bot.do_scan()
        return jsonify(result), 200
    except Exception as e:
        try:
            bot.send_tg(f"KITTRA a casse mais je suis vivante !\nErreur: {e}\nJe passe en mode secours. Envoie /fix")
        except:
            pass
        return jsonify({"ok": False, "mode": "secours"}), 200

# ========== ROUTE 4 : DUEL, NOUVELLE IDEE GARDIEN - POUR TESTER EQUIPE.PY AVEC WEB SEUL ==========
# Exemple sur internet : https://ton-bot-sur-render.com/duel?A=PSG&B=Lorient
# Ca appelle equipe.py duel(), qui fait API -> Web seul sans cle -> Base fixe
# Tu vois la source, Gardien : api / web_seul_sans_cle / base_fixe
@app.route("/duel", methods=["GET"])
def duel_route():
    try:
        equipe_A = request.args.get("A", "PSG")
        equipe_B = request.args.get("B", "Lorient")
        resultat = duel_equipe(equipe_A, equipe_B)
        # On memorise pour /source
        DERNIERE_SOURCE["A"] = equipe_A
        DERNIERE_SOURCE["B"] = equipe_B
        DERNIERE_SOURCE["source_A"] = resultat.get("A", {}).get("source", "-") if resultat.get("A") else "-"
        DERNIERE_SOURCE["source_B"] = resultat.get("B", {}).get("source", "-") if resultat.get("B") else "-"
        DERNIERE_SOURCE["verdict"] = resultat.get("verdict", "-")
        DERNIERE_SOURCE["texte"] = resultat.get("texte", "-")
        return jsonify({
            "ok": True,
            "A": equipe_A,
            "B": equipe_B,
            "source_A": DERNIERE_SOURCE["source_A"],
            "source_B": DERNIERE_SOURCE["source_B"],
            "verdict": resultat.get("verdict"),
            "mtft": resultat.get("mtft"),
            "danger": resultat.get("danger"),
            "texte": resultat.get("texte"),
        }), 200
    except Exception as e:
        return jsonify({"ok": False, "erreur": str(e)}), 200

# ========== ROUTE 5 : SOURCE - POUR VOIR D'OU VIENT LA DERNIERE INFO ==========
# Exemple : https://ton-bot-sur-render.com/source
# Ca te dit si le dernier duel venait de API, ou web seul, ou base fixe
@app.route("/source", methods=["GET"])
def source_route():
    return jsonify({
        "dernier_duel": f"{DERNIERE_SOURCE['A']} vs {DERNIERE_SOURCE['B']}",
        "source_A": DERNIERE_SOURCE["source_A"],
        "source_B": DERNIERE_SOURCE["source_B"],
        "verdict": DERNIERE_SOURCE["verdict"],
        "texte": DERNIERE_SOURCE["texte"],
        "explication": "api = main.py avec cles API | web_seul_sans_cle = equipe.py va seul sur TheSportsDB gratuit, idee Gardien | base_fixe = base 20 equipes, si API et web ne marchent pas",
    }), 200

# ========== REVEIL AUTOMATIQUE TOUTES LES 6 HEURES ==========
def scheduler():
    while True:
        try:
            bot.do_scan()
            time.sleep(6 * 3600)
        except Exception as e:
            print(e)
            time.sleep(300)

if __name__ == "__main__":
    bot.check_keys()
    threading.Thread(target=scheduler, daemon=True).start()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
