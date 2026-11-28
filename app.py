# app.py - MINCE - PORTE POUR RENDER - APPELLE main.py COMPLET
# REGLE : app.py ne fait RIEN lui-meme. Il appelle main.py. 1 seul Flask, dans main.py.
# REGLE : Render lance app.py -> app.py appelle main.py -> main.py ouvre Flask + Webhook + Polling
# REGLE : 0 doublon, 0 Flask ici, 0 Webhook ici. Tout est dans main.py.

import main as bot

# On recupere l'app Flask de main.py, Gardien. C'est lui qui a /, /webhook, /duel, /scan, /health, /test
app = bot.creer_app_flask()

# Si Flask n'est pas la, on fait une petite app de secours, pour ne pas planter Render
if app is None:
    from flask import Flask, jsonify
    app = Flask(__name__)
    @app.route("/", methods=["GET"])
    def accueil_secours():
        return jsonify({"status": "KITTRA en mode secours, Flask de main.py non trouve", "keys_ok": bot.check_keys()})

# Pour que Render puisse lancer avec gunicorn : gunicorn app:app
# C'est tout, Gardien. Pas de Flask en double, pas de Webhook en double.
