# app.py - KITTRA GARDIEN - Garde la porte PORT 10000
# Rôle : Flask seul. Il lance main.py en fond avec threading.Thread. Il ne fait que ça.
import os, threading, time
from flask import Flask
app = Flask(__name__)

@app.route("/")
def home():
    return "KITTRA GARDIEN en ligne - sng-bet-bot - @sng_bet_bot"

@app.route("/health")
def health():
    return "OK"

def lancer_main():
    time.sleep(2)
    try:
        import main
        if hasattr(main, "lancer_bot"):
            main.lancer_bot()
        elif hasattr(main, "main"):
            main.main()
    except Exception as e:
        print(f"app.py main erreur: {e}")

# Lance une seule fois même si Render recharge
if not getattr(app, "_thread_lance", False):
    app._thread_lance = True
    threading.Thread(target=lancer_main, daemon=True).start()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
