# app.py - Ne lance RIEN tout seul
# Il se relie juste a main.py pour Render si Render l'appelle
from main import flask_app as app

if __name__ == "__main__":
    from main import main
    main()
