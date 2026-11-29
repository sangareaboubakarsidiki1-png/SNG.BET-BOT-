# main.py - SNG BET BOT - 1 seul bot, pas de conflit 409
import os, logging, threading
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from kittra_cerveau import cerveau_controle_corps, basculer_bouton

TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
logging.basicConfig(level=logging.INFO)

# --- PETIT SITE POUR RENDER - NE PAS ENLEVER, GARDIEN ---
app_flask = Flask(__name__)

@app_flask.route('/')
def home():
    return "KITTRA GARDIEN est en vie !"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app_flask.run(host="0.0.0.0", port=port)
# --- FIN PETIT SITE ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🧠 KITTRA GARDIEN actif.\nEnvoie: Arsenal vs Man City\nOu: /duel Arsenal vs Man City")

async def duel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = " ".join(context.args)
    if "vs" not in txt:
        await update.message.reply_text("Exemple: /duel Arsenal vs Man City")
        return
    a, b = [x.strip() for x in txt.split("vs", 1)]
    await update.message.reply_text(f"🧠 Cerveau cherche {a} vs {b} sur 4 API...")
    res, coupons = cerveau_controle_corps(a, b)
    kb = [[InlineKeyboardButton(f"{c['nom']} - {c['mise']} - 🟠", callback_data=c["id"])] for c in coupons]
    await update.message.reply_text(res, reply_markup=InlineKeyboardMarkup(kb))

async def message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = update.message.text.strip()
    if "vs" not in txt.lower():
        return
    a, b = [x.strip() for x in txt.split("vs", 1)]
    await update.message.reply_text(f"🧠 Cerveau cherche {a} vs {b}...")
    res, coupons = cerveau_controle_corps(a, b)
    kb = [[InlineKeyboardButton(f"{c['nom']} - {c['mise']} - 🟠", callback_data=c["id"])] for c in coupons]
    await update.message.reply_text(res, reply_markup=InlineKeyboardMarkup(kb))

async def bouton(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    msg = basculer_bouton(q.data)
    await q.edit_message_text(f"{msg}\n\nNe rejoue pas si c'est VERT, Gardien.")

if __name__ == "__main__":
    if not TOKEN:
        print("Pas de TELEGRAM_TOKEN")
        exit(1)
    # On lance le petit site AVANT le bot, Gardien
    threading.Thread(target=run_flask, daemon=True).start()
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("duel", duel))
    app.add_handler(CallbackQueryHandler(bouton))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message))
    print("BOT LANCE - 1 seule instance")
    app.run_polling(drop_pending_updates=True)
