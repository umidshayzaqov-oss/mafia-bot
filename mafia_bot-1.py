"""
🎭 MAFIYA O'YINI TELEGRAM BOTI
================================
O'rnatish:
  pip install python-telegram-bot==20.7

Ishga tushirish:
  python mafia_bot.py

Sozlash:
  BOT_TOKEN o'zgaruvchisini o'zgartiring
"""

import random
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    ContextTypes, MessageHandler, filters
)

# ============================
# BOT TOKEN — @BotFather dan oling
# ============================
BOT_TOKEN = "8680304783:AAEcTyGfezQQZKqg3JpVT6i5tZhjlGGCWvE"

# ============================
# ROLLAR
# ============================
ROLES = {
    "mafiya":    {"emoji": "🔫", "team": "yomon", "count_per": 4},   # har 4 kishiga 1 mafiya
    "doktor":    {"emoji": "👨‍⚕️", "team": "yaxshi", "count_per": 6},  # har 6 kishiga 1 doktor
    "detektiv":  {"emoji": "🕵️", "team": "yaxshi", "count_per": 7},  # har 7 kishiga 1 detektiv
    "tinch":     {"emoji": "👤", "team": "yaxshi", "count_per": 1},   # qolganlar
}

ROLE_DESCRIPTIONS = {
    "mafiya":   "🔫 *Siz MAFIYASIZ!*\nKechasi boshqa mafiya a'zolari bilan birgalikda bir o'yinchini yo'q qilasiz.",
    "doktor":   "👨‍⚕️ *Siz DOKTORSIZ!*\nKechasi bir o'yinchini (yoki o'zingizni) davolaysiz.",
    "detektiv": "🕵️ *Siz DETEKTIVsiz!*\nKechasi bir o'yinchining rolini bilib olasiz.",
    "tinch":    "👤 *Siz TINCH AHOLIsiz!*\nKunduz mafiyani toping va ovoz bering.",
}

# ============================
# O'YIN HOLATI
# ============================
games = {}  # chat_id -> game_data

def new_game():
    return {
        "state": "waiting",       # waiting | night | day | voting | ended
        "players": {},            # user_id -> {name, role, alive}
        "votes": {},              # user_id -> voted_for
        "night_actions": {},      # role -> target_id
        "day": 0,
        "last_killed": None,
        "last_saved": None,
    }

def get_game(chat_id):
    if chat_id not in games:
        games[chat_id] = new_game()
    return games[chat_id]

# ============================
# ROLLARNI TAQSIMLASH
# ============================
def assign_roles(player_ids):
    n = len(player_ids)
    roles_list = []

    mafia_count = max(1, n // ROLES["mafiya"]["count_per"])
    doctor_count = 1 if n >= 6 else 0
    detective_count = 1 if n >= 7 else 0
    peaceful_count = n - mafia_count - doctor_count - detective_count

    roles_list += ["mafiya"] * mafia_count
    roles_list += ["doktor"] * doctor_count
    roles_list += ["detektiv"] * detective_count
    roles_list += ["tinch"] * peaceful_count

    random.shuffle(roles_list)
    return dict(zip(player_ids, roles_list))

# ============================
# KOMANDALAR
# ============================

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = (
        "🎭 *MAFIYA O'YINI BOTIGA XUSH KELIBSIZ!*\n\n"
        "Guruh chatida quyidagi komandalardan foydalaning:\n\n"
        "🟢 /newgame — Yangi o'yin boshlash\n"
        "✋ /join — O'yinga qo'shilish\n"
        "▶️ /startgame — O'yinni ishga tushirish\n"
        "📋 /players — O'yinchilar ro'yxati\n"
        "❌ /endgame — O'yinni tugatish\n\n"
        "Minimum *4 o'yinchi* kerak!"
    )
    await update.message.reply_text(text, parse_mode="Markdown")

async def newgame(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    games[chat_id] = new_game()
    await update.message.reply_text(
        "🎭 *Yangi Mafiya o'yini boshlandi!*\n\n"
        "O'yinga qo'shilish uchun /join yozing.\n"
        "Kamida *4 o'yinchi* kerak.",
        parse_mode="Markdown"
    )

async def join(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user = update.effective_user
    game = get_game(chat_id)

    if game["state"] != "waiting":
        await update.message.reply_text("❌ O'yin allaqachon boshlangan!")
        return

    if user.id in game["players"]:
        await update.message.reply_text(f"⚠️ {user.first_name}, siz allaqachon ro'yxatdasiz!")
        return

    game["players"][user.id] = {
        "name": user.first_name,
        "role": None,
        "alive": True
    }

    count = len(game["players"])
    await update.message.reply_text(
        f"✅ *{user.first_name}* o'yinga qo'shildi! ({count} o'yinchi)",
        parse_mode="Markdown"
    )

async def players(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    game = get_game(chat_id)

    if not game["players"]:
        await update.message.reply_text("Hali hech kim qo'shilmagan.")
        return

    lines = ["👥 *O'YINCHILAR RO'YXATI:*\n"]
    for i, (uid, p) in enumerate(game["players"].items(), 1):
        status = "🟢" if p["alive"] else "💀"
        lines.append(f"{i}. {status} {p['name']}")

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

async def startgame(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    game = get_game(chat_id)

    if game["state"] != "waiting":
        await update.message.reply_text("❌ O'yin allaqachon boshlangan!")
        return

    if len(game["players"]) < 4:
        await update.message.reply_text("❌ Kamida 4 o'yinchi kerak!")
        return

    # Rollarni taqsimlash
    player_ids = list(game["players"].keys())
    role_map = assign_roles(player_ids)

    for uid, role in role_map.items():
        game["players"][uid]["role"] = role

    game["state"] = "day"
    game["day"] = 1

    await update.message.reply_text(
        f"🎭 *O'YIN BOSHLANDI!* {len(player_ids)} o'yinchi\n\n"
        "Har bir o'yinchi shaxsiy xabar ko'rinishida o'z rolini oldi.\n\n"
        "🌅 *1-KUN* — Tanishish vaqti!\n"
        "Ovoz berish uchun /vote yozing.",
        parse_mode="Markdown"
    )

    # Har bir o'yinchiga shaxsiy xabar yuborish
    for uid, role in role_map.items():
        try:
            await ctx.bot.send_message(
                chat_id=uid,
                text=ROLE_DESCRIPTIONS[role],
                parse_mode="Markdown"
            )
        except Exception:
            pass  # O'yinchi botni bloklagan bo'lishi mumkin

async def vote(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    game = get_game(chat_id)

    if game["state"] not in ("day", "voting"):
        await update.message.reply_text("❌ Hozir ovoz berish vaqti emas!")
        return

    alive_players = {uid: p for uid, p in game["players"].items() if p["alive"]}

    keyboard = []
    for uid, p in alive_players.items():
        keyboard.append([InlineKeyboardButton(f"👤 {p['name']}", callback_data=f"vote_{uid}")])

    game["state"] = "voting"
    await update.message.reply_text(
        "🗳️ *OVOZ BERISH!*\nKimni shahardan chiqaramiz?",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def handle_vote_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    chat_id = query.message.chat_id
    voter_id = query.from_user.id
    game = get_game(chat_id)

    if game["state"] != "voting":
        await query.answer("Ovoz berish tugagan!")
        return

    if voter_id not in game["players"] or not game["players"][voter_id]["alive"]:
        await query.answer("Siz o'yinda emassiz yoki vafot etgansiz!")
        return

    target_id = int(query.data.split("_")[1])

    if voter_id == target_id:
        await query.answer("O'zingizga ovoz bera olmaysiz!")
        return

    game["votes"][voter_id] = target_id
    target_name = game["players"][target_id]["name"]
    voter_name = game["players"][voter_id]["name"]

    await query.answer(f"✅ {target_name}ga ovoz berdingiz!")

    alive_count = sum(1 for p in game["players"].values() if p["alive"])
    vote_count = len(game["votes"])

    if vote_count >= alive_count:
        await tally_votes(query.message, game, ctx, chat_id)

async def tally_votes(message, game, ctx, chat_id):
    """Ovozlarni hisoblash va natijani e'lon qilish"""
    vote_tally = {}
    for target_id in game["votes"].values():
        vote_tally[target_id] = vote_tally.get(target_id, 0) + 1

    if not vote_tally:
        await message.reply_text("Hech kim ovoz bermadi!")
        return

    max_votes = max(vote_tally.values())
    candidates = [uid for uid, v in vote_tally.items() if v == max_votes]
    eliminated_id = random.choice(candidates)

    game["players"][eliminated_id]["alive"] = False
    eliminated = game["players"][eliminated_id]
    role_emoji = ROLES[eliminated["role"]]["emoji"]

    game["votes"] = {}

    result_text = (
        f"⚖️ *OVOZ BERISH NATIJASI:*\n\n"
        f"💀 *{eliminated['name']}* shahardan chiqarildi!\n"
        f"U {role_emoji} *{eliminated['role'].upper()}* ekan!\n\n"
    )

    winner = check_winner(game)
    if winner:
        result_text += get_winner_text(winner, game)
        game["state"] = "ended"
    else:
        game["state"] = "day"
        game["day"] += 1
        result_text += f"🌙 Endi kecha boshlanadi. /night yozing."

    await message.reply_text(result_text, parse_mode="Markdown")

async def night(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    game = get_game(chat_id)

    if game["state"] != "day":
        await update.message.reply_text("❌ Hozir kecha vaqti emas!")
        return

    game["state"] = "night"
    game["night_actions"] = {}

    alive_players = {uid: p for uid, p in game["players"].items() if p["alive"]}

    keyboard = []
    for uid, p in alive_players.items():
        keyboard.append([InlineKeyboardButton(f"👤 {p['name']}", callback_data=f"night_{uid}")])

    await update.message.reply_text(
        "🌙 *KECHA BOSHLANDI!*\n\n"
        "🔫 Mafiya — qurbonni tanlang (shaxsiy xabarda)\n"
        "👨‍⚕️ Doktor — kimni davolaysiz?\n"
        "🕵️ Detektiv — kimni tekshirasiz?\n\n"
        "Har bir rol egasi qurbonini tanlash uchun quyidagi tugmalardan foydalansin:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def handle_night_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    chat_id = query.message.chat_id
    actor_id = query.from_user.id
    game = get_game(chat_id)

    if game["state"] != "night":
        await query.answer("Kecha vaqti emas!")
        return

    if actor_id not in game["players"] or not game["players"][actor_id]["alive"]:
        await query.answer("Siz o'yinda emassiz!")
        return

    role = game["players"][actor_id]["role"]
    target_id = int(query.data.split("_")[1])
    target_name = game["players"][target_id]["name"]

    game["night_actions"][role] = target_id

    if role == "mafiya":
        await query.answer(f"🔫 Nishon: {target_name}")
    elif role == "doktor":
        await query.answer(f"💊 Davolaysiz: {target_name}")
    elif role == "detektiv":
        target_role = game["players"][target_id]["role"]
        role_emoji = ROLES[target_role]["emoji"]
        await query.answer(f"🕵️ {target_name} — {role_emoji} {target_role.upper()}!")
    else:
        await query.answer("Siz kechasi harakat qila olmaysiz.")
        return

    # Barcha rollar harakat qilgandan so'ng tongni boshlash
    needed_roles = set()
    for uid, p in game["players"].items():
        if p["alive"] and p["role"] in ("mafiya", "doktor", "detektiv"):
            needed_roles.add(p["role"])

    if needed_roles.issubset(set(game["night_actions"].keys())):
        await resolve_night(query.message, game, ctx, chat_id)

async def resolve_night(message, game, ctx, chat_id):
    """Kecha natijalarini hal qilish"""
    killed_id = game["night_actions"].get("mafiya")
    saved_id = game["night_actions"].get("doktor")

    morning_text = "🌅 *TONG OTDI!*\n\n"

    if killed_id and killed_id != saved_id:
        game["players"][killed_id]["alive"] = False
        victim_name = game["players"][killed_id]["name"]
        role_emoji = ROLES[game["players"][killed_id]["role"]]["emoji"]
        morning_text += f"💀 Kechasi *{victim_name}* o'ldirildi!\nU {role_emoji} *{game['players'][killed_id]['role'].upper()}* ekan!\n\n"
    elif killed_id and killed_id == saved_id:
        victim_name = game["players"][killed_id]["name"]
        morning_text += f"🏥 Kechasi *{victim_name}*ga hujum bo'ldi, lekin doktor qutqardi!\n\n"
    else:
        morning_text += "😴 Kechasi hech narsa bo'lmadi...\n\n"

    game["night_actions"] = {}

    winner = check_winner(game)
    if winner:
        morning_text += get_winner_text(winner, game)
        game["state"] = "ended"
    else:
        game["state"] = "day"
        morning_text += f"☀️ *{game['day']}-KUN* — Muhokama boshlandi!\nOverig berish uchun /vote yozing."

    await message.reply_text(morning_text, parse_mode="Markdown")

def check_winner(game):
    alive = [p for p in game["players"].values() if p["alive"]]
    mafia_alive = [p for p in alive if p["role"] == "mafiya"]
    good_alive = [p for p in alive if p["role"] != "mafiya"]

    if not mafia_alive:
        return "good"
    if len(mafia_alive) >= len(good_alive):
        return "mafia"
    return None

def get_winner_text(winner, game):
    if winner == "mafia":
        return (
            "🔫 *MAFIYA G'ALABA QOZONDI!*\n\n"
            "Qorong'ulik shaharga egalik qildi...\n"
        )
    else:
        return (
            "🎉 *TINCH AHOLI G'ALABA QOZONDI!*\n\n"
            "Shahar mafiyadan xalos bo'ldi! Hurmat!\n"
        )

async def endgame(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id in games:
        del games[chat_id]
    await update.message.reply_text("❌ O'yin tugatildi. Yangi o'yin uchun /newgame yozing.")

# ============================
# ASOSIY FUNKSIYA
# ============================
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("newgame", newgame))
    app.add_handler(CommandHandler("join", join))
    app.add_handler(CommandHandler("players", players))
    app.add_handler(CommandHandler("startgame", startgame))
    app.add_handler(CommandHandler("vote", vote))
    app.add_handler(CommandHandler("night", night))
    app.add_handler(CommandHandler("endgame", endgame))

    app.add_handler(CallbackQueryHandler(handle_vote_callback, pattern="^vote_"))
    app.add_handler(CallbackQueryHandler(handle_night_callback, pattern="^night_"))

    print("🎭 Mafiya boti ishga tushdi!")
    app.run_polling()

if __name__ == "__main__":
    main()
