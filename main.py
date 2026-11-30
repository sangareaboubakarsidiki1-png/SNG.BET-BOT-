# main.py - SNG.BET-BOT - Telegram polling - 1 seul bot
# Chef unique : il lance Flask (pour Render) + Bot (polling)
import os
import re
import logging
import threading
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)
from kittra_cerveau import cerveau_controle_corps, basculer_bouton

# ---------- LOGS ----------
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("SNG.BET-BOT")

# ---------- TOKEN ----------
TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip() or os.getenv("BOT_TOKEN", "").strip()

# ---------- FLASK POUR RENDER ----------
# Render veut un port ouvert, sinon il dit "No open ports" et il tue le deploy.
# On lance Flask dans un thread, juste pour dire "je suis vivant".
flask_app = Flask(__name__)

@flask_app.route("/")
def home():
    return "SNG BET BOT est vivant - Gardien actif", 200

@flask_app.route("/health")
def health():
    return "OK", 200

def lancer_flask():
    port = int(os.getenv("PORT", "10000"))
    logger.info(f"Flask lance pour Render sur port {port}...")
    # host 0.0.0.0 obligatoire sur Render
    flask_app.run(host="0.0.0.0", port=port, use_reloader=False)

# ---------- CLAVIER ----------
def clavier_coupons(coupons):
    rows = []
    if not coupons:
        return None
    for c in coupons:
        nom = c.get("nom", "Coupon")
        mise = c.get("mise", "")
        cid = c.get("id", "x")
        texte_bouton = f"{nom} - {mise}"
        rows.append([InlineKeyboardButton(texte_bouton, callback_data=cid)])
    return InlineKeyboardMarkup(rows)

# ---------- COMMANDES ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "KITTRA GARDIEN actif.\n"
        "Envoie: /duel Arsenal vs Man City\n"
        "Ou: /duel PSG vs Real Madrid\n"
        "Ou: /aide"
    )

async def aide(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "MODE D EMPLOI GARDIEN:\n"
        "1) /duel EquipeA vs EquipeB\n"
        "2) J analyse infos reelles Tavily + API-Football\n"
        "3) Je donne 5 coupons SUR LE MEME MATCH\n"
        "4) Clique bouton pour passer ORANGE -> VERT\n"
        "Ne renvoie pas 2 fois le meme duel."
    )

async def duel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texte = update.message.text or ""
    # Enleve /duel
    texte = re.sub(r"^/duel\s*", "", texte, flags=re.IGNORECASE).strip()

    if "vs" not in texte.lower():
        await update.message.reply_text("Ecris: /duel Arsenal vs Man City")
        return

    parts = re.split(r"\s+vs\s+", texte, flags=re.IGNORECASE)
    if len(parts) != 2:
        await update.message.reply_text("Ecris: /duel Arsenal vs Man City")
        return

    A = parts[0].strip().title()
    B = parts[1].strip().title()

    if not A or not B:
        await update.message.reply_text("Ecris: /duel Arsenal vs Man City")
        return

    # Evite double envoi : on envoie 1 seul message qu'on edite apres
    msg = await update.message.reply_text(
        f"Cerveau cherche {A} vs {B}... Tavily + API-Football, 70b decide..."
    )

    try:
        def cb(t):
            # Callback pour progression, on ne spam pas Telegram
            pass

        final, coupons = cerveau_controle_corps(A, B, callback=cb)

        if not final:
            final = f"Aucune analyse pour {A} vs {B}. Reessaie."

        # Telegram limite 4096 caracteres
        if len(final) > 3900:
            final = final[:3900] + "\n...suite tronquee, infos principales ci-dessus"

        await msg.edit_text(final)

        clavier = clavier_coupons(coupons)
        if clavier:
            await update.message.reply_text(
                "Choisis ton coupon Gardien, clique:",
                reply_markup=clavier,
            )
        else:
            await update.message.reply_text("Pas de coupons generes Gardien.")

    except Exception as e:
        logger.error(f"Erreur duel {A} vs {B} : {e}")
        try:
            await msg.edit_text(f"Erreur Gardien: {e}. Reessaie /duel {A} vs {B}")
        except Exception:
            await update.message.reply_text(f"Erreur Gardien: {e}")

async def texte_libre(update: Update, context: ContextTypes.DEFAULT_TYPE):
    t = (update.message.text or "").strip()
    if not t:
        return
    if "vs" in t.lower():
        # Transforme en duel : "Arsenal vs City" -> "/duel Arsenal vs City"
        update.message.text = "/duel " + t
        await duel(update, context)
        return
    await update.message.reply_text("Envoie /duel Arsenal vs Man City ou /aide")

async def bouton(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if not q:
        return
    await q.answer()
    try:
        res = basculer_bouton(q.data)
    except Exception as e:
        res = f"Erreur bouton Gardien: {e}"
    await q.message.reply_text(res)

async def erreur_globale(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Erreur globale: {context.error}")

# ---------- MAIN - 1 SEUL BOT ----------
def main():
    if not TOKEN:
        print("MANQUE TELEGRAM_TOKEN")
        logger.error("MANQUE TELEGRAM_TOKEN ou BOT_TOKEN dans Environment Render")
        return

    # 1) Lance Flask en arriere-plan pour Render (port)
    thread_flask = threading.Thread(target=lancer_flask, daemon=True)
    thread_flask.start()

    # 2) Lance le bot - 1 seul instance, drop_pending_updates=True
    # pour effacer les vieux messages en attente qui causent Conflict
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("aide", aide))
    app.add_handler(CommandHandler("duel", duel))
    app.add_handler(CallbackQueryHandler(bouton))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, texte_libre))
    app.add_error_handler(erreur_globale)

    print("SNG BET BOT lance polling...")
    logger.info("SNG BET BOT lance polling...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
