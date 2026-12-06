# main.py - SNG.BET-BOT V6.4 - Flask + Polling + Toggle
import os, re, json, time, logging, threading, asyncio, urllib.request
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from kittra_cerveau import cerveau_controle_corps

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger("SNG.BET-BOT")
TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip() or os.getenv("BOT_TOKEN", "").strip()
OFFSET_FILE = "offset.json"; OFFSET_LOCK = threading.Lock()
DUEL_EN_COURS = set(); ETAT_COCHE = {}; COUPONS_PAR_MSG = {}

def check_cles():
    for k in ["TELEGRAM_TOKEN", "API_FOOTBALL_KEY", "TAVILY_API_KEY", "BRAIN_API_KEY"]:
        v = os.getenv(k, "").strip()
        logger.info(f"{k} : OK {v[:4]}***{v[-3:]}" if v else f"{k} : MANQUANT")

def load_offset():
    if os.path.exists(OFFSET_FILE):
        try: return int(json.load(open(OFFSET_FILE)).get("offset", 0))
        except Exception: return 0
    return 0

def save_offset(o):
    with OFFSET_LOCK:
        try: json.dump({"offset": int(o)}, open(OFFSET_FILE, "w"))
        except Exception as e: logger.error(f"Save offset: {e}")

flask_app = Flask(__name__)
@flask_app.route("/")
def home(): return "SNG BET BOT vivant - Gardien actif", 200
@flask_app.route("/health")
def health(): return "OK", 200
@flask_app.route("/ping")
def ping(): return "pong", 200

def lancer_flask():
    flask_app.run(host="0.0.0.0", port=int(os.getenv("PORT", "10000")), use_reloader=False)

def auto_ping():
    url = os.getenv("RENDER_EXTERNAL_URL", "").strip()
    if not url: return
    while True:
        try: time.sleep(240); urllib.request.urlopen(url + "/health", timeout=10)
        except Exception: pass

def clavier_coupons(user_id, coupons):
    if user_id not in ETAT_COCHE: ETAT_COCHE[user_id] = {}
    etat = ETAT_COCHE[user_id]; rows = []
    if not coupons: return None
    for c in coupons:
        cid = str(c.get("id", c.get("nom", "x"))); nom = c.get("nom", "Coupon"); mise = c.get("mise", "")
        coche = etat.get(cid, False)
        prefix = "🔵" if coche else "⚪"; suffix = "✅ JOUÉ" if coche else "PAS JOUÉ"
        rows.append([InlineKeyboardButton(f"{prefix} {nom} - {mise} - {suffix}", callback_data=f"toggle_{cid}")])
    return InlineKeyboardMarkup(rows)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("SNG.BET-BOT GARDIEN actif.\nEnvoie: /duel Equipe A vs Equipe B\nExemple: /duel A vs B\nOu: /aide")

async def aide(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("MODE D'EMPLOI:\n1) /duel A-INTERIEUR vs B-EXTERIEUR\nEx: /duel A vs B -> A domicile, B exterieur\n2) J'analyse 5 derniers, 2 recents, MT/Fin, blesses, 24h, semaine\n3) Je donne 5 coupons sur LE MEME MATCH\n4) Clique: ⚪ GRIS = PAS JOUÉ -> 🔵 BLEU = JOUÉ\nRe-clique pour decocher.")

async def duel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texte = re.sub(r"^/duel\s*", "", update.message.text or "", flags=re.IGNORECASE).strip()
    if "vs" not in texte.lower():
        await update.message.reply_text("Ecris: /duel Equipe A vs Equipe B"); return
    parts = re.split(r"\s+vs\s+", texte, flags=re.IGNORECASE)
    if len(parts) != 2:
        await update.message.reply_text("Ecris: /duel Equipe A vs Equipe B"); return
    A, B = parts[0].strip().title(), parts[1].strip().title()
    if not A or not B:
        await update.message.reply_text("Ecris: /duel Equipe A vs Equipe B"); return
    cle = f"{A.lower()}|{B.lower()}|{update.effective_chat.id}"
    if cle in DUEL_EN_COURS:
        await update.message.reply_text(f"Deja en cours: {A} vs {B}, attends..."); return
    DUEL_EN_COURS.add(cle); user_id = update.effective_user.id
    msg = await update.message.reply_text(f"🧠 Cerveau cherche {A} (INTERIEUR) vs {B} (EXTERIEUR)... API-Football puis Web...")
    try:
        loop = asyncio.get_running_loop()
        final, coupons = await loop.run_in_executor(None, lambda: cerveau_controle_corps(A, B))
        if not final: final = f"Aucune analyse pour {A} vs {B}."
        if len(final) > 3900: final = final[:3900] + "\n...suite tronquee"
        await msg.edit_text(final)
        clavier = clavier_coupons(user_id, coupons)
        if clavier:
            m2 = await update.message.reply_text("Choisis ton coupon, clique pour cocher ⚪ -> 🔵 :", reply_markup=clavier)
            COUPONS_PAR_MSG[m2.message_id] = coupons
        else: await update.message.reply_text("Pas de coupons generes.")
    except Exception as e:
        logger.error(f"Erreur duel {A} vs {B}: {e}")
        try: await msg.edit_text(f"Erreur: {e}. Reessaie /duel {A} vs {B}")
        except Exception: await update.message.reply_text(f"Erreur: {e}")
    finally: DUEL_EN_COURS.discard(cle)

async def texte_libre(update: Update, context: ContextTypes.DEFAULT_TYPE):
    t = (update.message.text or "").strip()
    if not t: return
    if "vs" in t.lower():
        update.message.text = "/duel " + t; await duel(update, context); return
    await update.message.reply_text("Envoie /duel Equipe A vs Equipe B ou /aide")

async def bouton(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if not q: return
    await q.answer()
    data = q.data or ""
    if not data.startswith("toggle_"): return
    cid = data.replace("toggle_", ""); user_id = q.from_user.id
    if user_id not in ETAT_COCHE: ETAT_COCHE[user_id] = {}
    ETAT_COCHE[user_id][cid] = not ETAT_COCHE[user_id].get(cid, False)
    coche = ETAT_COCHE[user_id][cid]
    coupons = COUPONS_PAR_MSG.get(q.message.message_id, [])
    if not coupons:
        await q.answer("✅ Coche !" if coche else "⚪ Decoche"); return
    try: await q.edit_message_reply_markup(reply_markup=clavier_coupons(user_id, coupons))
    except Exception as e: logger.error(f"Edit clavier: {e}")
    await q.answer("🔵 ✅ JOUÉ - Coche !" if coche else "⚪ Decoche - Pas joue")

async def erreur_globale(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Erreur globale: {context.error}")

async def rattraper_messages_en_retard(app):
    logger.info("GARDIEN - Check retard...")
    offset = load_offset()
    try: updates = await app.bot.get_updates(offset=offset, timeout=10)
    except Exception as e: logger.error(f"Rattrapage: {e}"); return
    if not updates: logger.info("GARDIEN - Aucun retard"); return
    for upd in updates:
        try: await app.process_update(upd); offset = upd.update_id + 1; save_offset(offset); await asyncio.sleep(0.5)
        except Exception as e: logger.error(f"Rattrapage erreur {upd.update_id}: {e}"); break
    logger.info("GARDIEN - Rattrapage fini")

def main():
    if not TOKEN: print("MANQUE TELEGRAM_TOKEN"); return
    check_cles()
    threading.Thread(target=lancer_flask, daemon=True).start()
    threading.Thread(target=auto_ping, daemon=True).start()
    # CORRIGE : post_init passe ici, pas app.post_init = ...
    app = ApplicationBuilder().token(TOKEN).post_init(rattraper_messages_en_retard).build()
    app.add_handler(CommandHandler("start", start)); app.add_handler(CommandHandler("aide", aide)); app.add_handler(CommandHandler("duel", duel))
    app.add_handler(CallbackQueryHandler(bouton)); app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, texte_libre))
    app.add_error_handler(erreur_globale)
    print("SNG BET BOT V6.4 lance...")
    app.run_polling(drop_pending_updates=False, allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
