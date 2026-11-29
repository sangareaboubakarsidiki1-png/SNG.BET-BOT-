# app.py - KITTRA - Reste en vie sur Render
# Render = Web Service, il faut ouvrir une porte, sinon il dit "exited early"

import os
import threading
from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return "KITTRA BOT EN LIGNE - Cerveau + Equipe + Securite connectes."

@app.route("/health")
def health():
    return "OK"

def lancer_bot():
    try:
        import main as bot
        print("app.py : Je lance main.py en fond.")
        try:
            threading.Thread(target=bot.boucle_travail_auto, daemon=True).start()
        except Exception as e:
            print(f"app.py : Erreur boucle auto : {e}")
        bot.polling_secours()
    except Exception as e:
        print(f"app.py : Erreur bot : {e}")

threading.Thread(target=lancer_bot, daemon=True).start()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    print(f"app.py : J'ouvre la porte sur PORT {port}")
    app.run(host="0.0.0.0", port=port)
