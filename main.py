# main.py - SNG BET BOT - 1 seul bot, pas de conflit 409
import os, logging, threading
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from kittra_cerveau import cerveau_controle_corps, basculer_bouton
try:
    from securite import nettoyer_texte, peut_jouer
    HAS_SEC = True
except:
    HAS_SEC = False
    def nettoyer_texte(t):
        return t.strip()[:100]
    def peut_jouer(u):
        return True

TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
logging.basicConfig(level=logging.INFO)
app_flask = Flask(__name__)

@app_flask.route("/")
def home():
    return "KITTRA GARDIEN est en vie !"

@app_flask.route("/health")
def health():
    return "OK"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app_flask.run(host="0.0.0.0", port=port)

def faire_clavier(coupons):
    lignes = []
    for c in coupons:
        texte = c["nom"] + " - " + c["mise"] + " - ORANGE"
        btn = InlineKeyboardButton(texte, callback_data=c["id"])
        lignes.append([btn])
    return InlineKeyboardMarkup(lignes)

def couper_texte(txt):
    if len(txt) <= 4000:
        return [txt]
    morceaux = []
    debut = 0
    while debut < len(txt):
        morceaux.append(txt[debut:debut + 4000])
        debut = debut + 4000
    return morceaux

async def envoyer_long(message_obj, txt, clavier=None):
    parts = couper_texte(txt)
    for i in range(len(parts)):
        part = parts[i]
        if i == len(parts) - 1 and clavier is not None:
            await message_obj.reply_text(part, reply_markup=clavier)
        else:
            await message_obj.reply_text(part)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = "KITTRA GARDIEN actif.\nEnvoie: Arsenal vs Man City\nOu: /duel Arsenal vs Man City\nOu: /aide"
    await update.message.reply_text(msg)

async def aide(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = "AIDE GARDIEN:\n- Envoie: Arsenal vs Man City\n- /duel Arsenal vs Man City\n- Clique sur un coupon pour le passer VERT\n- VERT = deja joue, ne rejoue pas\n- ORANGE = pas encore joue"
    await update.message.reply_text(msg)

async def lancer_analyse(message_obj, txt_brut, user_id=0):
    if HAS_SEC:
        if not peut_jouer(user_id):
            await message_obj.reply_text("Gardien, attends 5 secondes entre 2 demandes.")
            return
    txt_brut = nettoyer_texte(txt_brut)
    if "vs" not in txt_brut.lower():
        await message_obj.reply_text("Exemple: Arsenal vs Man City")
        return
    parties = txt_brut.split("vs", 1)
    a = parties[0].strip()
    b = parties[1].strip()
    if not a or not b:
        await message_obj.reply_text("Exemple: Arsenal vs Man City")
        return
    attente = "Cerveau cherche " + a + " vs " + b + "... Tavily + API-Football, 70b decide..."
    await message_obj.reply_text(attente)
    try:
        res, coupons = cerveau_controle_corps(a, b)
    except Exception as e:
        await message_obj.reply_text("Erreur cerveau: " + str(e))
        return
    kb = faire_clavier(coupons)
    await envoyer_long(message_obj, res, kb)

async def duel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = " ".join(context.args)
    if "vs" not in txt.lower():
        await update.message.reply_text("Exemple: /duel Arsenal vs Man City")
        return
    await lancer_analyse(update.message, txt, update.effective_user.id)

async def message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = update.message.text.strip()
    if "vs" not in txt.lower():
        return
    await lancer_analyse(update.message, txt, update.effective_user.id)

async def bouton(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    msg = basculer_bouton(q.data)
    texte = msg + "\n\nNe rejoue pas si c est VERT, Gardien."
    await q.edit_message_text(texte)

def lancer_bot():
    if not TOKEN:
        print("Pas de TELEGRAM_TOKEN")
        return
    app_bot = ApplicationBuilder().token(TOKEN).build()
    app_bot.add_handler(CommandHandler("start", start))
    app_bot.add_handler(CommandHandler("aide", aide))
    app_bot.add_handler(CommandHandler("help", aide))
    app_bot.add_handler(CommandHandler("duel", duel))
    app_bot.add_handler(CallbackQueryHandler(bouton))
    app_bot.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message))
    print("BOT LANCE - 1 seule instance")
    app_bot.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    if not TOKEN:
        print("Pas de TELEGRAM_TOKEN")
        exit(1)
    threading.Thread(target=run_flask, daemon=True).start()
    lancer_bot()
