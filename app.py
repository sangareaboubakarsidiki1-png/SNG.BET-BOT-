# app.py - Flask seul pour Render
import os, threading, time
from flask import Flask, request, jsonify
import main as bot
app = Flask(__name__)

@app.route("/webhook", methods=["POST"])
def webhook():
    try:
        data = request.get_json(force=True, silent=True) or {}
        msg = data.get("message", {})
        txt = msg.get("text", "").lower().strip()
        if txt == "/start":
            bot.send_tg(f"KITTRA en ligne Gardien.\nCles OK ? {bot.KEYS_OK}\nCommandes: /start /status /fix /scan")
        elif txt == "/status":
            bot.send_tg(f"STATUS\nCles OK: {bot.KEYS_OK}\nTelegram: {'OK' if bot.TELEGRAM_TOKEN else 'MANQUANT'}\nAPI1: {'OK' if bot.API1 else 'MANQUANT'}\nAPI2: {'OK' if bot.API2 else 'MANQUANT'}")
        elif txt == "/fix":
            bot.send_tg(f"FIX lance. Cles OK ? {bot.check_keys()}")
        elif txt == "/scan":
            bot.do_scan()
        else:
            bot.send_tg(f"Recu: {txt}\nEssaye /status ou /fix")
        return jsonify({"ok": True}), 200
    except Exception as e:
        bot.send_tg(f"Erreur webhook: {e}")
        return jsonify({"ok": False}), 200

@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "KITTRA en ligne", "keys_ok": bot.KEYS_OK})

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"alive": True, "keys_ok": bot.KEYS_OK})

@app.route("/scan", methods=["GET", "POST"])
def scan():
    try:
        result = bot.do_scan()
        return jsonify(result), 200
    except Exception as e:
        bot.send_tg(f"KITTRA a casse mais je suis vivante !\nErreur: {e}\nJe passe en mode secours. Envoie /fix")
        return jsonify({"ok": False, "mode": "secours"}), 200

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
