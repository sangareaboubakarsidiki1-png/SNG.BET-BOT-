# app.py - KITTRA GARDIEN - Garde la porte PORT 10000
# Role: Flask seul + lance le bot Telegram en fond. 1 seul chef.
import os, threading, time
from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return "KITTRA GARDIEN en ligne - sng-bet-bot - @sng_bet_bot"

@app.route("/health")
def health():
    return "OK"

def lancer_bot_en_fond():
    time.sleep(2)
    try:
        import main
        if hasattr(main, "lancer_bot"):
            main.lancer_bot()
        else:
            print("app.py: main.py n a pas lancer_bot, bot non lance")
    except Exception as e:
        print("app.py main erreur: " + str(e))

if not getattr(app, "_thread_lance", False):
    app._thread_lance = True
    t = threading.Thread(target=lancer_bot_en_fond, daemon=True)
    t.start()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
