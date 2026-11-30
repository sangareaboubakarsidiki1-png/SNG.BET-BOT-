# app.py - Web service pour Render - garde le bot en vie
import os, threading
from flask import Flask, jsonify
from main import main as run_bot

app = Flask(__name__)

@app.route("/")
def home():
    return jsonify({"ok": True, "bot": "SNG.BET-BOT", "status": "live"})

@app.route("/health")
def health():
    return jsonify({"ok": True})

def lancer_bot():
    try:
        run_bot()
    except Exception as e:
        print("BOT erreur:", e)

if __name__ == "__main__":
    t = threading.Thread(target=lancer_bot, daemon=True)
    t.start()
    port = int(os.getenv("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
