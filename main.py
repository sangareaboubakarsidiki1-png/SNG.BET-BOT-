# main.py - SNG.BET-BOT - V2 Gardien
# Systeme : Flask (Render) + Bot polling + Rattrapage messages en retard + UptimeRobot
# 1 seul bot, ne perd plus aucun message
import os
import re
import json
import time
import logging
import threading
import asyncio
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters,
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

# ---------- OFFSET : memoire des messages deja traites ----------
OFFSET_FILE = "offset.json"
OFFSET_LOCK = threading.Lock()

def load_offset():
    if os.path.exists(OFFSET_FILE):
        try:
            with open(OFFSET_FILE, "r") as f:
                return int(json.load(f).get("offset", 0))
        except Exception:
            return 0
    return 0

def save_offset(offset):
    with OFFSET_LOCK:
        try:
            with open(OFFSET_FILE, "w") as f:
                json.dump({"offset": int(offset)}, f)
        except Exception as e:
            logger.error(f"Save offset erreur: {e}")

# File d'attente pour eviter 2 duels en meme temps qui plantent Render
DUEL_EN_COURS = set()

# ---------- FLASK POUR RENDER + UPTIMEROBOT ----------
# Render veut un port ouvert. UptimeRobot ping /health toutes les 5 min.
flask_app = Flask(__name__)

@flask_app.route("/")
def home():
    return "SNG BET BOT est vivant - Gardien actif", 200

@flask_app.route("/health")
def health():
    return "OK", 200

@flask_app.route("/ping")
def ping():
    return "pong", 200

def lancer_flask():
    port = int(os.getenv("PORT", "10000"))
    logger.info(f"Flask lance pour Render sur port {port}...")
    flask_app.run(host="0.0.0.0", port=port, use_reloader=False)

def auto_ping_interne():
    # Securite si UptimeRobot tombe : le bot se ping lui-meme toutes les 4 min
    import urllib.request
    url = os.getenv("RENDER_EXTERNAL_URL", "").strip()
    if not url:
        return
    while True:
        try:
            time.sleep(240)
            urllib.request.urlopen(url + "/health", timeout=10)
            logger.info("Auto-ping interne OK")
        except Exception:
            pass

# ---------- CLAVIER ----------
def clavier_coupons(coupons):
    rows = []
    if not coupons:
        return None
    for c in coupons:
        nom = c.get("nom", "Coupon")
        mise = c.get("mise", "")
        cid = c.get("id", "x")
        rows.append([InlineKeyboardButton(f"{nom} - {mise}", callback_data=cid)])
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

    cle = f"{A.lower()}|{B.lower()}|{update.effective_chat.id}"
    if cle in DUEL_EN_COURS:
        await update.message.reply_text(f"Deja en cours Gardien: {A} vs {B}, attends la reponse...")
        return
    DUEL_EN_COURS.add(cle)

    msg = await update.message.reply_text(
        f"Cerveau cherche {A} vs {B}... Tavily + API-Football, 70b decide..."
    )
    try:
        def cb(t):
            pass
        # On lance le cerveau en thread pour ne pas bloquer le bot
        loop = asyncio.get_running_loop()
        final, coupons = await loop.run_in_executor(
            None, lambda: cerveau_controle_corps(A, B, callback=cb)
        )
        if not final:
            final = f"Aucune analyse pour {A} vs {B}. Reessaie."
        if len(final) > 3900:
            final = final[:3900] + "\n...suite tronquee, infos principales ci-dessus"
        await msg.edit_text(final)
        clavier = clavier_coupons(coupons)
        if clavier:
            await update.message.reply_text(
                "Choisis ton coupon Gardien, clique:", reply_markup=clavier,
            )
        else:
            await update.message.reply_text("Pas de coupons generes Gardien.")
    except Exception as e:
        logger.error(f"Erreur duel {A} vs {B} : {e}")
        try:
            await msg.edit_text(f"Erreur Gardien: {e}. Reessaie /duel {A} vs {B}")
        except Exception:
            await update.message.reply_text(f"Erreur Gardien: {e}")
    finally:
        DUEL_EN_COURS.discard(cle)

async def texte_libre(update: Update, context: ContextTypes.DEFAULT_TYPE):
    t = (update.message.text or "").strip()
    if not t:
        return
    if "vs" in t.lower():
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

# ---------- RATTRAPAGE : LE COEUR DU NOUVEAU SYSTEME ----------
async def rattraper_messages_en_retard(app):
    # Appele au demarrage : il checke Telegram s'il a un message non resolu
    logger.info("GARDIEN - Je checke les messages non resolus...")
    offset = load_offset()
    try:
        updates = await app.bot.get_updates(offset=offset, timeout=10)
    except Exception as e:
        logger.error(f"Rattrapage get_updates erreur: {e}")
        return
    if not updates:
        logger.info("GARDIEN - Aucun message en retard, je suis a jour")
        return
    logger.info(f"GARDIEN - {len(updates)} message(s) en retard trouves, je traite...")
    for upd in updates:
        try:
            await app.process_update(upd)
            # On valide SEULEMENT apres traitement reussi
            offset = upd.update_id + 1
            save_offset(offset)
            await asyncio.sleep(0.5)
        except Exception as e:
            logger.error(f"Rattrapage erreur sur {upd.update_id}: {e}")
            # On ne valide pas, il sera repris au prochain reveil
            break
    logger.info("GARDIEN - Rattrapage fini")

# ---------- MAIN - 1 SEUL BOT ----------
def main():
    if not TOKEN:
        print("MANQUE TELEGRAM_TOKEN")
        logger.error("MANQUE TELEGRAM_TOKEN ou BOT_TOKEN dans Environment Render")
        return

    # 1) Flask pour Render
    threading.Thread(target=lancer_flask, daemon=True).start()
    # 2) Auto-ping interne en secours d'UptimeRobot
    threading.Thread(target=auto_ping_interne, daemon=True).start()

    # 3) Bot
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("aide", aide))
    app.add_handler(CommandHandler("duel", duel))
    app.add_handler(CallbackQueryHandler(bouton))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, texte_libre))
    app.add_error_handler(erreur_globale)

    print("SNG BET BOT lance polling...")
    logger.info("SNG BET BOT lance polling...")

    # TRÈS IMPORTANT : False = ne jette PAS les messages en attente
    # On rattrape d'abord, puis on lance le polling normal
    async def demarrage_complet():
        await rattraper_messages_en_retard(app)
        await app.run_polling(
            drop_pending_updates=False,
            allowed_updates=Update.ALL_TYPES,
            close_loop=False,
        )

    # run_polling avec post_init pour faire le rattrapage avant d'ecouter
    # Methode simple et stable sur Render :
    app.post_init = rattraper_messages_en_retard
    app.run_polling(drop_pending_updates=False, allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
