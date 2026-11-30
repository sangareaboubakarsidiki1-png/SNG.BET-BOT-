# main.py - SNG.BET-BOT - Telegram polling - 1 seul bot
import os, logging, re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from kittra_cerveau import cerveau_controle_corps, basculer_bouton

logging.basicConfig(level=logging.INFO)
TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip() or os.getenv("BOT_TOKEN", "").strip()

def clavier_coupons(coupons):
    rows = []
    for c in coupons:
        rows.append([InlineKeyboardButton(c["nom"] + " - " + c["mise"], callback_data=c["id"])])
    return InlineKeyboardMarkup(rows)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "KITTRA GARDIEN actif.\nEnvoie: /duel Arsenal vs Man City\nOu: /duel PSG vs Real Madrid\nOu: /aide"
    )

async def aide(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "MODE D EMPLOI GARDIEN:\n1) /duel EquipeA vs EquipeB\n2) J analyse infos reelles Tavily + API-Football\n3) Je donne 5 coupons SUR LE MEME MATCH\n4) Clique bouton pour passer ORANGE -> VERT\nNe renvoie pas 2 fois le meme duel."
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
    A, B = parts[0].strip().title(), parts[1].strip().title()
    # Evite double envoi
    msg = await update.message.reply_text(f"Cerveau cherche {A} vs {B}... Tavily + API-Football, 70b decide...")
    try:
        def cb(t):
            pass
        final, coupons = cerveau_controle_corps(A, B, callback=cb)
        # Telegram limite 4096 caracteres
        if len(final) > 3900:
            final = final[:3900] + "\n...suite tronquee, infos principales ci-dessus"
        await msg.edit_text(final)
        await update.message.reply_text("Choisis ton coupon Gardien, clique:", reply_markup=clavier_coupons(coupons))
    except Exception as e:
        await msg.edit_text(f"Erreur Gardien: {e}. Reessaie /duel {A} vs {B}")

async def texte_libre(update: Update, context: ContextTypes.DEFAULT_TYPE):
    t = (update.message.text or "").strip()
    if "vs" in t.lower():
        # Transforme en duel
        update.message.text = "/duel " + t
        await duel(update, context)
        return
    await update.message.reply_text("Envoie /duel Arsenal vs Man City  ou  /aide")

async def bouton(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    res = basculer_bouton(q.data)
    await q.message.reply_text(res)

def main():
    if not TOKEN:
        print("MANQUE TELEGRAM_TOKEN")
        return
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("aide", aide))
    app.add_handler(CommandHandler("duel", duel))
    app.add_handler(CallbackQueryHandler(bouton))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, texte_libre))
    print("SNG BET BOT lance polling...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
