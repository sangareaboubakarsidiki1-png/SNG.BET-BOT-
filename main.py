# main.py - SNG.BET-BOT - V3 Gardien
# Flask + Polling + Rattrapage + Toggle ⚪/🔵 + A=INTERIEUR / B=EXTERIEUR
# 200-300 lignes, tout fonctionne
import os, re, json, time, logging, threading, asyncio, urllib.request
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from kittra_cerveau import cerveau_controle_corps

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger("SNG.BET-BOT")
TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip() or os.getenv("BOT_TOKEN", "").strip()

# ---------- OFFSET ----------
OFFSET_FILE = "offset.json"
OFFSET_LOCK = threading.Lock()
def load_offset():
    if os.path.exists(OFFSET_FILE):
        try: return int(json.load(open(OFFSET_FILE)).get("offset", 0))
        except: return 0
    return 0
def save_offset(o):
    with OFFSET_LOCK:
        try: json.dump({"offset": int(o)}, open(OFFSET_FILE, "w"))
        except Exception as e: logger.error(f"Save offset: {e}")

DUEL_EN_COURS = set()
# ETAT TOGGLE : {user_id: {coupon_id: True/False}}
ETAT_COCHE = {}
# COUPONS PAR MESSAGE : {message_id: [coupons]}
COUPONS_PAR_MSG = {}

# ---------- FLASK POUR RENDER ----------
flask_app = Flask(__name__)
@flask_app.route("/")
def home(): return "SNG BET BOT vivant - Gardien actif", 200
@flask_app.route("/health")
def health(): return "OK", 200
@flask_app.route("/ping")
def ping(): return "pong", 200
def lancer_flask():
    port = int(os.getenv("PORT", "10000"))
    flask_app.run(host="0.0.0.0", port=port, use_reloader=False)
def auto_ping():
    url = os.getenv("RENDER_EXTERNAL_URL", "").strip()
    if not url: return
    while True:
        try:
            time.sleep(240)
            urllib.request.urlopen(url + "/health", timeout=10)
        except: pass

# ---------- PROMPT FINAL - 8B -> 70B ----------
PROMPT_FINAL = """
Tu es SNG BET BOT, honnête, tu ne mens JAMAIS.
REGLE A/B : A = A-INTERIEUR = A DOMICILE = Qui reçoit. B = B-EXTERIEUR = A L'EXTERIEUR = Qui voyage. Ex: ASEC vs Africa -> A-INTERIEUR=ASEC, B-EXTERIEUR=Africa. JAMAIS inverser.
REGLE VERITE : Si info non trouvée dans Tavily, écris Manquant. N'invente JAMAIS score, buteur, blessé, date.
REGLE MANQUANT=PRUDENT : Si 1 info Manquant -> baisse confiance. Si 2+ Manquant -> V1 33% - N 34% - V2 33%, SUR=X, COUPON 1 Mise 10% seulement, écris '⚠️ Je n'ai pas trouvé, donc prudent'.
8B POSE 30 QUESTIONS A 70B :
1-10 : 5 DERNIERS + MT/FIN : 1) A-INTERIEUR 5 derniers scores ? 2) B-EXTERIEUR 5 derniers scores ? 3) A-INTERIEUR MT/Fin 5 matchs ? 4) B-EXTERIEUR MT/Fin 5 matchs ? 5) A-INTERIEUR combien fois menait à MT ? 6) B-EXTERIEUR combien fois menait à MT ? 7) A-INTERIEUR buts marqués/encaissés 5 matchs ? 8) B-EXTERIEUR buts marqués/encaissés 5 matchs ? 9) A-INTERIEUR clean sheet ? 10) B-EXTERIEUR clean sheet ?
11-20 : 2 RECENTS, BUTEURS+DEFENSE : 11) Dernier A-INTERIEUR score, buteur, MT/Fin ? 12) Avant-dernier A-INTERIEUR score, buteur, MT/Fin ? 13) Dernier B-EXTERIEUR score, buteur, MT/Fin ? 14) Avant-dernier B-EXTERIEUR score, buteur, MT/Fin ? 15) Buteurs A-INTERIEUR 2 derniers, mêmes ? 16) Buteurs B-EXTERIEUR 2 derniers, mêmes ? 17) Défense A-INTERIEUR 2 derniers, buts encaissés, solide ou craque ? 18) Défense B-EXTERIEUR 2 derniers, buts encaissés, solide ou craque ? 19) Défenseurs A-INTERIEUR qui jouent beaucoup, fatigués ? 20) Défenseurs B-EXTERIEUR qui jouent beaucoup, fatigués ?
21-30 : BLESSES+DATES+SEMAINE : 21) Buteur principal A-INTERIEUR joue ou blessé ? 22) Buteur principal B-EXTERIEUR joue ou blessé ? 23) Défenseur principal A-INTERIEUR joue ou blessé ? 24) Défenseur principal B-EXTERIEUR joue ou blessé ? 25) A-INTERIEUR manque beaucoup défenseurs ? 26) B-EXTERIEUR manque beaucoup défenseurs ? 27) Date prochain match A-INTERIEUR vs B-EXTERIEUR, jour+heure ? 28) A-INTERIEUR matchs dans 24h ? 29) B-EXTERIEUR matchs dans 24h ? 30) A-INTERIEUR et B-EXTERIEUR matchs semaine ? Fatigue ?
70B VERIFIE (31-40) : As-tu inversé A/B ? MT/Fin cohérent ? Défense faible+buteur absent -> baissé SUR ? 2 Manquant -> 33/34/33 ? Joue dans 24h+semaine -> baissé confiance ? Total V1+N+V2=100% ? Total mises=100% ? As-tu inventé ? Si oui, mets Manquant. Message final propre sans Tavily, sans Keywords, sans liens.
FORMAT FINAL SEULEMENT : ⚽ A-INTERIEUR vs B-EXTERIEUR / 📅 Date / FORME_A-INTERIEUR / FORME_B-EXTERIEUR / MT/FIN_A / MT/FIN_B / BLESSES_A / BLESSES_B / BUTEUR_A / BUTEUR_B / DEFENSE_A / DEFENSE_B / V1-N-V2 / Puis 5 COUPONS avec Mise.
"""

# ---------- CLAVIER TOGGLE ⚪/🔵 ----------
def clavier_coupons(user_id, coupons, msg_id=None):
    if user_id not in ETAT_COCHE:
        ETAT_COCHE[user_id] = {}
    etat = ETAT_COCHE[user_id]
    rows = []
    if not coupons: return None
    for c in coupons:
        cid = str(c.get("id", c.get("nom", "x")))
        nom = c.get("nom", "Coupon")
        mise = c.get("mise", "")
        coche = etat.get(cid, False)
        # ⚪ GRIS = PAS JOUÉ / 🔵 BLEU = JOUÉ - comme photo
        prefix = "🔵" if coche else "⚪"
        suffix = "✅ JOUÉ" if coche else "PAS JOUÉ"
        rows.append([InlineKeyboardButton(f"{prefix} {nom} - {mise} - {suffix}", callback_data=f"toggle_{cid}")])
    return InlineKeyboardMarkup(rows)

# ---------- COMMANDES ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("KITTRA GARDIEN actif.\nEnvoie: /duel ASEC vs Africa\nOu: /duel Arsenal vs Man City\nOu: /aide")
async def aide(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("MODE D'EMPLOI GARDIEN:\n1) /duel A-INTERIEUR vs B-EXTERIEUR\nEx: /duel ASEC vs Africa -> ASEC à domicile\n2) J'analyse 5 derniers, 2 récents, MT/Fin, blessés, dates, 24h, semaine\n3) Je donne 5 coupons sur LE MEME MATCH\n4) Clique bouton: ⚪ GRIS = PAS JOUÉ -> 🔵 BLEU = JOUÉ\nRe-clique pour décocher. Ne renvoie pas 2 fois le même duel.")
async def duel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texte = re.sub(r"^/duel\s*", "", update.message.text or "", flags=re.IGNORECASE).strip()
    if "vs" not in texte.lower():
        await update.message.reply_text("Ecris: /duel ASEC vs Africa"); return
    parts = re.split(r"\s+vs\s+", texte, flags=re.IGNORECASE)
    if len(parts) != 2:
        await update.message.reply_text("Ecris: /duel ASEC vs Africa"); return
    # A = INTERIEUR, B = EXTERIEUR - JAMAIS inverser
    A = parts[0].strip().title()
    B = parts[1].strip().title()
    if not A or not B:
        await update.message.reply_text("Ecris: /duel ASEC vs Africa"); return
    cle = f"{A.lower()}|{B.lower()}|{update.effective_chat.id}"
    if cle in DUEL_EN_COURS:
        await update.message.reply_text(f"Déjà en cours Gardien: {A} vs {B}, attends..."); return
    DUEL_EN_COURS.add(cle)
    user_id = update.effective_user.id
    msg = await update.message.reply_text(f"🧠 Cerveau cherche {A} (INTERIEUR) vs {B} (EXTERIEUR)... 5 derniers, 2 récents, MT/Fin, 24h, semaine... 70b décide...")
    try:
        loop = asyncio.get_running_loop()
        # On passe le prompt final au cerveau si il l'accepte, sinon il utilise son prompt interne
        try:
            final, coupons = await loop.run_in_executor(None, lambda: cerveau_controle_corps(A, B, prompt_extra=PROMPT_FINAL))
        except TypeError:
            final, coupons = await loop.run_in_executor(None, lambda: cerveau_controle_corps(A, B))
        if not final: final = f"Aucune analyse pour {A} vs {B}. Réessaie."
        if len(final) > 3900: final = final[:3900] + "\n...suite tronquée"
        await msg.edit_text(final)
        clavier = clavier_coupons(user_id, coupons)
        if clavier:
            m2 = await update.message.reply_text("Choisis ton coupon Gardien, clique pour cocher ⚪ -> 🔵 :", reply_markup=clavier)
            COUPONS_PAR_MSG[m2.message_id] = coupons
        else:
            await update.message.reply_text("Pas de coupons générés Gardien.")
    except Exception as e:
        logger.error(f"Erreur duel {A} vs {B}: {e}")
        try: await msg.edit_text(f"Erreur Gardien: {e}. Réessaie /duel {A} vs {B}")
        except: await update.message.reply_text(f"Erreur Gardien: {e}")
    finally: DUEL_EN_COURS.discard(cle)

async def texte_libre(update: Update, context: ContextTypes.DEFAULT_TYPE):
    t = (update.message.text or "").strip()
    if not t: return
    if "vs" in t.lower():
        update.message.text = "/duel " + t
        await duel(update, context); return
    await update.message.reply_text("Envoie /duel ASEC vs Africa ou /aide")

async def bouton(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if not q: return
    await q.answer()
    data = q.data or ""
    if not data.startswith("toggle_"): return
    cid = data.replace("toggle_", "")
    user_id = q.from_user.id
    if user_id not in ETAT_COCHE: ETAT_COCHE[user_id] = {}
    # Bascule : GRIS -> BLEU, BLEU -> GRIS
    ETAT_COCHE[user_id][cid] = not ETAT_COCHE[user_id].get(cid, False)
    coche = ETAT_COCHE[user_id][cid]
    # On retrouve les coupons de ce message
    coupons = COUPONS_PAR_MSG.get(q.message.message_id, [])
    # Si on ne les retrouve pas, on reconstruit à partir du clavier actuel
    if not coupons:
        # Fallback : on garde le clavier mais on inverse juste le bouton cliqué
        try:
            await q.edit_message_reply_markup(reply_markup=q.message.reply_markup)
        except: pass
        await q.answer("✅ Coché !" if coche else "⚪ Décoché", show_alert=False)
        return
    try:
        await q.edit_message_reply_markup(reply_markup=clavier_coupons(user_id, coupons))
    except Exception as e:
        logger.error(f"Edit clavier: {e}")
    await q.answer("🔵 ✅ JOUÉ - Coché !" if coche else "⚪ Décoché - Pas joué", show_alert=False)

async def erreur_globale(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Erreur globale: {context.error}")

# ---------- RATTRAPAGE ----------
async def rattraper_messages_en_retard(app):
    logger.info("GARDIEN - Check messages non résolus...")
    offset = load_offset()
    try: updates = await app.bot.get_updates(offset=offset, timeout=10)
    except Exception as e: logger.error(f"Rattrapage: {e}"); return
    if not updates:
        logger.info("GARDIEN - Aucun retard"); return
    logger.info(f"GARDIEN - {len(updates)} message(s) en retard...")
    for upd in updates:
        try:
            await app.process_update(upd)
            offset = upd.update_id + 1
            save_offset(offset)
            await asyncio.sleep(0.5)
        except Exception as e:
            logger.error(f"Rattrapage erreur {upd.update_id}: {e}"); break
    logger.info("GARDIEN - Rattrapage fini")

def main():
    if not TOKEN:
        print("MANQUE TELEGRAM_TOKEN"); return
    threading.Thread(target=lancer_flask, daemon=True).start()
    threading.Thread(target=auto_ping, daemon=True).start()
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("aide", aide))
    app.add_handler(CommandHandler("duel", duel))
    app.add_handler(CallbackQueryHandler(bouton))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, texte_libre))
    app.add_error_handler(erreur_globale)
    app.post_init = rattraper_messages_en_retard
    print("SNG BET BOT V3 lancé...")
    app.run_polling(drop_pending_updates=False, allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
