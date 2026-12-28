import asyncio
import os
import logging
import base64
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile

logging.basicConfig(level=logging.INFO)
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
SUPPORT = os.getenv("SUPPORT_USERNAME", "shrstore_support").lstrip("@")
if not TOKEN:
    raise RuntimeError("Укажи BOT_TOKEN в переменных окружения")

bot = Bot(TOKEN)
dp = Dispatcher()
PACKAGES = [(50, 122), (100, 237), (250, 574), (500, 1107), (1000, 2173)]
BANNER = "/tmp/shrstore_banner.jpg"

def make_banner():
    source = os.path.join(os.path.dirname(__file__), "shrstore_banner.jpg.b64")
    with open(source, "r", encoding="ascii") as f:
        image_data = base64.b64decode(f.read().strip())
    with open(BANNER, "wb") as f:
        f.write(image_data)

make_banner()

def catalog_keyboard():
    rows = [[InlineKeyboardButton(text=f"⭐ {qty} Stars — {price} ₽", callback_data=f"buy:{qty}:{price}")]
            for qty, price in PACKAGES]
    return InlineKeyboardMarkup(inline_keyboard=rows)

def buy_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Оформить заказ", url=f"https://t.me/{SUPPORT}")],
        [InlineKeyboardButton(text="⭐ Выбрать другой пакет", callback_data="catalog")]
    ])

@dp.message(CommandStart())
async def start(message: Message):
    caption = ("⭐ <b>SHRstore</b>\n\n"
               "Добро пожаловать! Здесь можно купить Telegram Stars.\n"
               "⚡ Быстро  •  🛡 Безопасно  •  💎 Выгодно")
    await message.answer_photo(FSInputFile(BANNER), caption=caption,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⭐ Купить Stars", callback_data="catalog")]
        ]), parse_mode="HTML")

@dp.callback_query(F.data == "catalog")
async def catalog(call: CallbackQuery):
    await call.message.edit_caption(caption="⭐ <b>Выбери пакет Telegram Stars:</b>",
        reply_markup=catalog_keyboard(), parse_mode="HTML")
    await call.answer()

@dp.callback_query(F.data.startswith("buy:"))
async def buy(call: CallbackQuery):
    _, qty, price = call.data.split(":")
    qty, price = int(qty), int(price)
    await call.message.edit_caption(
        caption=f"⭐ <b>Заказ: {qty} Telegram Stars</b>\nЦена: <b>{price} ₽</b>\n\n"
                "Оформление заказа сейчас проходит через поддержку. Автоматическая выдача подключается отдельно.",
        reply_markup=buy_keyboard(), parse_mode="HTML")
    if ADMIN_ID:
        await bot.send_message(ADMIN_ID, f"🛒 Запрос заказа\nПользователь: {call.from_user.id} (@{call.from_user.username or 'нет'})\nПакет: {qty} Stars\nЦена: {price} ₽")
    await call.answer("Заказ сформирован")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
