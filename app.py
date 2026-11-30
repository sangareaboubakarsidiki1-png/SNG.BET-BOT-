# app.py - Web service pour Render - VERSION CORRIGEE
# Flask en petit thread, Bot en grand. Sinon Telegram plante.
import os, threading
from flask import Flask, jsonify

app = Flask(__name__)

@app.route("/")
def home():
    return jsonify({"ok": True, "bot": "SNG.BET-BOT", "status": "live"})

@app.route("/health")
def health():
    return jsonify({"ok": True})

def lancer_flask():
    port = int(os.getenv("PORT", 10000))
    # Flask en petit thread, juste pour garder Render vivant
    app.run(host="0.0.0.0", port=port, use_reloader=False)

if __name__ == "__main__":
    # 1. Flask d'abord, en arriere
    t = threading.Thread(target=lancer_flask, daemon=True)
    t.start()
    print("Flask lance pour Render...")
    # 2. Bot apres, en principal - LUI il doit etre en principal
    from main import main as run_bot
    run_bot()
