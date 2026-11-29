# app.py - KITTRA - Porte + Bot en meme temps
import os
import threading
import time
import traceback
from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return "SNG.BET-BOT est en vie - Gardien", 200

@app.route("/health")
def health():
    return "OK", 200

def lancer_bot():
    print("app.py : Je lance main.py en fond.", flush=True)
    try:
        time.sleep(2)
        print("app.py : J'importe main.py...", flush=True)
        import main
        print("app.py : main.py importe, je lance polling_secours...", flush=True)
        if hasattr(main, "polling_secours"):
            main.polling_secours()
        elif hasattr(main, "main"):
            main.main()
        else:
            print("app.py : ERREUR - main.py n'a pas polling_secours()", flush=True)
    except Exception as e:
        print(f"app.py : ERREUR FATALE : {e}", flush=True)
        traceback.print_exc()

print("app.py : Demarrage...", flush=True)
threading.Thread(target=lancer_bot, daemon=True).start()
print("app.py : Thread lance.", flush=True)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    print(f"app.py : J'ouvre la porte sur PORT {port}", flush=True)
    app.run(host="0.0.0.0", port=port)
