import asyncio
import os
import logging
import base64
import sqlite3
from html import escape

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile

logging.basicConfig(level=logging.INFO)
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
SUPPORT = os.getenv("SUPPORT_USERNAME", "SHRincko").lstrip("@")
DATABASE_PATH = os.getenv("DATABASE_PATH", "referrals.db")

if not TOKEN:
    raise RuntimeError("Укажи BOT_TOKEN в переменных окружения")

bot = Bot(TOKEN)
dp = Dispatcher()
PACKAGES = [(50, 122), (100, 237), (250, 574), (500, 1107), (1000, 2173)]
BANNER = "/tmp/shrstore_banner.jpg"


def init_db():
    with sqlite3.connect(DATABASE_PATH) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                inviter_id INTEGER,
                first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        columns = [row[1] for row in db.execute("PRAGMA table_info(users)").fetchall()]
        if "balance" not in columns:
            db.execute("ALTER TABLE users ADD COLUMN balance REAL NOT NULL DEFAULT 0")
        db.execute("CREATE INDEX IF NOT EXISTS idx_users_inviter ON users(inviter_id)")


def register_user(user_id: int, inviter_id: int | None = None):
    with sqlite3.connect(DATABASE_PATH) as db:
        cursor = db.execute(
            "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
            (user_id,)
        )
        is_new = cursor.rowcount == 1
        if is_new and inviter_id and inviter_id != user_id:
            db.execute(
                "UPDATE users SET inviter_id = ? WHERE user_id = ?",
                (inviter_id, user_id)
            )
        return is_new


def referral_count(user_id: int) -> int:
    with sqlite3.connect(DATABASE_PATH) as db:
        row = db.execute(
            "SELECT COUNT(*) FROM users WHERE inviter_id = ?",
            (user_id,)
        ).fetchone()
        return row[0]


def user_balance(user_id: int) -> float:
    with sqlite3.connect(DATABASE_PATH) as db:
        row = db.execute(
            "SELECT balance FROM users WHERE user_id = ?",
            (user_id,)
        ).fetchone()
        return float(row[0]) if row else 0.0


def make_banner():
    source = os.path.join(os.path.dirname(__file__), "shrstore_banner.jpg.b64")
    with open(source, "r", encoding="ascii") as f:
        image_data = base64.b64decode(f.read().strip())
    with open(BANNER, "wb") as f:
        f.write(image_data)


def main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ Купить Stars", callback_data="catalog")],
        [InlineKeyboardButton(text="🔗 Моя ссылка и рефералы", callback_data="referrals")],
        [InlineKeyboardButton(text="💬 Поддержка", url=f"https://t.me/{SUPPORT}")],
        [InlineKeyboardButton(text="👤 Мой профиль", callback_data="profile")]
    ])


def catalog_keyboard():
    rows = [[InlineKeyboardButton(text=f"⭐ {qty} Stars — {price} ₽", callback_data=f"buy:{qty}:{price}")]
            for qty, price in PACKAGES]
    rows.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def buy_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Оформить заказ", url=f"https://t.me/{SUPPORT}")],
        [InlineKeyboardButton(text="⭐ Выбрать другой пакет", callback_data="catalog")],
        [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="home")]
    ])


async def referral_screen(target, user_id: int):
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start=ref_{user_id}"
    count = referral_count(user_id)
    text = (
        "🔗 <b>Твоя реферальная ссылка</b>\n\n"
        f"<code>{link}</code>\n\n"
        f"👥 Приглашено пользователей: <b>{count}</b>\n\n"
        "Отправь ссылку друзьям. Каждый новый пользователь, который впервые запустит бота по ней, будет засчитан. "
        "Бонусов пока нет — только статистика."
    )
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="📤 Поделиться ссылкой",
            url=f"https://t.me/share/url?url={link}&text=Покупай%20Telegram%20Stars%20в%20SHRstore"
        )],
        [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="home")]
    ])
    if isinstance(target, Message):
        await target.answer(text, reply_markup=keyboard, parse_mode="HTML")
    else:
        await target.message.edit_caption(caption=text, reply_markup=keyboard, parse_mode="HTML")
        await target.answer()


make_banner()
init_db()


@dp.message(CommandStart())
async def start(message: Message):
    inviter_id = None
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) == 2 and parts[1].startswith("ref_"):
        try:
            inviter_id = int(parts[1][4:])
        except ValueError:
            inviter_id = None

    register_user(message.from_user.id, inviter_id)
    caption = ("⭐ <b>SHRstore</b>\n\n"
               "Добро пожаловать! Здесь можно купить Telegram Stars.\n"
               "⚡ Быстро  •  🛡 Безопасно  •  💎 Выгодно")
    await message.answer_photo(
        FSInputFile(BANNER),
        caption=caption,
        reply_markup=main_keyboard(),
        parse_mode="HTML"
    )


@dp.callback_query(F.data == "home")
async def home(call: CallbackQuery):
    caption = ("⭐ <b>SHRstore</b>\n\n"
               "Добро пожаловать! Здесь можно купить Telegram Stars.\n"
               "⚡ Быстро  •  🛡 Безопасно  •  💎 Выгодно")
    await call.message.edit_caption(caption=caption, reply_markup=main_keyboard(), parse_mode="HTML")
    await call.answer()


@dp.callback_query(F.data == "referrals")
async def referrals(call: CallbackQuery):
    await referral_screen(call, call.from_user.id)




@dp.callback_query(F.data == "profile")
async def profile(call: CallbackQuery):
    user = call.from_user
    register_user(user.id)
    username = f"@{escape(user.username)}" if user.username else "не указан"
    balance = user_balance(user.id)
    count = referral_count(user.id)
    text = (
        "👤 <b>Мой профиль SHRstore</b>\\n\\n"
        f"👤 Ник: <b>{username}</b>\\n\\n"
        f"🆔 ID: <code>{user.id}</code>\\n\\n"
        f"💰 Баланс: <b>{balance:.2f} ₽</b>\\n\\n"
        f"👥 Приглашено: <b>{count}</b>"
    )
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="home")]
    ])
    await call.message.edit_caption(caption=text, reply_markup=keyboard, parse_mode="HTML")
    await call.answer()


@dp.callback_query(F.data == "catalog")
async def catalog(call: CallbackQuery):
    await call.message.edit_caption(
        caption="⭐ <b>Выбери пакет Telegram Stars:</b>",
        reply_markup=catalog_keyboard(),
        parse_mode="HTML"
    )
    await call.answer()


@dp.callback_query(F.data.startswith("buy:"))
async def buy(call: CallbackQuery):
    _, qty, price = call.data.split(":")
    qty, price = int(qty), int(price)
    await call.message.edit_caption(
        caption=f"⭐ <b>Заказ: {qty} Telegram Stars</b>\nЦена: <b>{price} ₽</b>\n\n"
                "Оформление заказа сейчас проходит через поддержку. Автоматическая выдача подключается отдельно.",
        reply_markup=buy_keyboard(),
        parse_mode="HTML"
    )
    if ADMIN_ID:
        await bot.send_message(
            ADMIN_ID,
            f"🛒 Запрос заказа\nПользователь: {call.from_user.id} (@{call.from_user.username or 'нет'})\n"
            f"Пакет: {qty} Stars\nЦена: {price} ₽"
        )
    await call.answer("Заказ сформирован")


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
