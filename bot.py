import json
import os
import time

from telegram import (
    Update,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    LabeledPrice
)

from telegram.ext import (
    ApplicationBuilder,
    ContextTypes,
    MessageHandler,
    CallbackQueryHandler,
    CommandHandler,
    PreCheckoutQueryHandler,
    filters
)

# =========================
# НАСТРОЙКИ
# =========================

TOKEN = "8363002465:AAFKEIPg4oxkYqyiarg1pShbhcxGXv5l9qI"   # <-- вставь токен
ADMIN_ID = 6093420887 
DATA_FILE = "data.json"

PLAYERS = {
    "Said": 6093420887,
    "Selim": 8377680784,
    "Mamed": 7870432502,
    "Raul": 8417296172,
}

balances = {}
last_daily = {}
admin_state = {}


# =========================
# ФАЙЛ
# =========================

def load_data():
    global balances, last_daily
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
            balances = d.get("balances", {})
            last_daily = d.get("daily", {})
    except:
        balances = {}
        last_daily = {}


def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump({
            "balances": balances,
            "daily": last_daily
        }, f)


# =========================
# КЛАВИАТУРЫ
# =========================

def main_kb(is_admin=False):
    kb = [
        [KeyboardButton("🎰 Слоты"), KeyboardButton("💰 Баланс")],
        [KeyboardButton("🎁 Дейли"), KeyboardButton("💎 Донат")],
        [KeyboardButton("🏆 Топ")]
    ]

    if is_admin:
        kb.append([KeyboardButton("⚙ Админ")])

    return ReplyKeyboardMarkup(kb, resize_keyboard=True)


def players_kb():
    rows = [[KeyboardButton(name)] for name in PLAYERS]
    rows.append([KeyboardButton("⬅ Назад")])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)


def amounts_kb():
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton("+100"), KeyboardButton("+50"), KeyboardButton("+25")],
            [KeyboardButton("-100"), KeyboardButton("-50"), KeyboardButton("-25")],
            [KeyboardButton("⬅ Назад")]
        ],
        resize_keyboard=True
    )


# =========================
# START
# =========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)

    if uid not in balances:
        balances[uid] = 1000

    save_data()

    await update.message.reply_text(
        "Welcome to Aura Farm",
        reply_markup=main_kb(update.effective_user.id == ADMIN_ID)
    )


# =========================
# БАЛАНС
# =========================

async def show_balance(update):
    uid = str(update.effective_user.id)
    await update.message.reply_text(f"💰 Аура: {balances.get(uid, 0)}")


# =========================
# ДЕЙЛИ (+25)
# =========================

async def daily_reward(update):
    uid = str(update.effective_user.id)

    now = time.time()
    last = last_daily.get(uid, 0)

    if now - last < 86400:
        hours = int((86400 - (now - last)) // 3600)
        await update.message.reply_text(f"⏳ Можно через {hours}ч")
        return

    balances[uid] = balances.get(uid, 0) + 25
    last_daily[uid] = now
    save_data()

    await update.message.reply_text("🎁 +25 ауры получено!")


# =========================
# ТОП
# =========================

async def show_top(update):
    ranking = []

    for name, uid in PLAYERS.items():
        ranking.append((name, balances.get(str(uid), 0)))

    ranking.sort(key=lambda x: x[1], reverse=True)

    medals = ["🥇", "🥈", "🥉", "4️⃣"]

    text = "🏆 Топ игроков:\n\n"
    for i, (name, bal) in enumerate(ranking):
        text += f"{medals[i]} {name} — {bal}\n"

    await update.message.reply_text(text)


# =========================
# 🎰 СЛОТ
# =========================

async def slots_menu(update):
    keyboard = [
        [
            InlineKeyboardButton("100", callback_data="slot_100"),
            InlineKeyboardButton("150", callback_data="slot_150"),
            InlineKeyboardButton("200", callback_data="slot_200"),
        ],
        [
            InlineKeyboardButton("300", callback_data="slot_300"),
            InlineKeyboardButton("500", callback_data="slot_500"),
            InlineKeyboardButton("1000", callback_data="slot_1000"),
        ]
    ]

    await update.message.reply_text(
        "🎰 Ставка:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def slot_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    bet = int(query.data.split("_")[1])
    uid = str(query.from_user.id)

    if balances.get(uid, 0) < bet:
        await query.message.reply_text("❌ Недостаточно ауры")
        return

    balances[uid] -= bet

    msg = await query.message.reply_dice(emoji="🎰")

    if msg.dice.value == 64:
        win = bet * 3
        balances[uid] += win
        await query.message.reply_text(f"🔥 777 → +{win}")
    else:
        await query.message.reply_text("💀 Проигрыш")

    save_data()


# =========================
# 💎 ДОНАТ (STARS)
# =========================

async def donate_menu(update):
    keyboard = [
        [
            InlineKeyboardButton("⭐ 1 → +100", callback_data="donate_1"),
            InlineKeyboardButton("⭐⭐ 2 → +225", callback_data="donate_2")
        ]
    ]

    await update.message.reply_text(
        "💎 Поддержать:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def donate_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    stars = int(query.data.split("_")[1])

    prices = [LabeledPrice("Stars", stars)]

    await context.bot.send_invoice(
        chat_id=query.from_user.id,
        title="Aura донат",
        description="Покупка ауры",
        payload=str(stars),
        currency="XTR",  # Telegram Stars
        prices=prices
    )


async def precheckout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.pre_checkout_query.answer(ok=True)


async def successful_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    stars = int(update.message.successful_payment.invoice_payload)
    uid = str(update.effective_user.id)

    aura = stars * 25

    balances[uid] = balances.get(uid, 0) + aura
    save_data()

    await update.message.reply_text(f"💎 Спасибо! +{aura} ауры")


# =========================
# АДМИН
# =========================

async def admin_menu(update):
    await update.message.reply_text("Выбери игрока:", reply_markup=players_kb())


# =========================
# ТЕКСТ
# =========================

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    uid = update.effective_user.id

    if text == "⬅ Назад":
        admin_state.pop(uid, None)
        await update.message.reply_text("Меню", reply_markup=main_kb(uid == ADMIN_ID))
        return

    if text == "💰 Баланс":
        await show_balance(update)

    elif text == "🎁 Дейли":
        await daily_reward(update)

    elif text == "🏆 Топ":
        await show_top(update)

    elif text == "🎰 Слоты":
        await slots_menu(update)

    elif text == "💎 Донат":
        await donate_menu(update)

    elif text == "⚙ Админ" and uid == ADMIN_ID:
        await admin_menu(update)

    elif uid == ADMIN_ID and text in PLAYERS:
        admin_state[uid] = text
        await update.message.reply_text(f"Игрок: {text}", reply_markup=amounts_kb())

    elif uid == ADMIN_ID and text.startswith(("+", "-")):
        name = admin_state.get(uid)
        if name:
            pid = str(PLAYERS[name])
            balances[pid] = balances.get(pid, 0) + int(text)
            save_data()
            await update.message.reply_text(f"{name}: {balances[pid]}", reply_markup=amounts_kb())


# =========================
# ЗАПУСК
# =========================

load_data()

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
app.add_handler(CallbackQueryHandler(slot_callback, pattern="slot_"))
app.add_handler(CallbackQueryHandler(donate_callback, pattern="donate_"))
app.add_handler(PreCheckoutQueryHandler(precheckout))
app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment))

print("Бот запущен...")
app.run_polling()