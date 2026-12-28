import asyncio
import os
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

logging.basicConfig(level=logging.INFO)
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
SUPPORT = os.getenv("SUPPORT_USERNAME", "shrstore_support").lstrip("@")
if not TOKEN:
    raise RuntimeError("Укажи BOT_TOKEN в переменных окружения")

bot = Bot(TOKEN)
dp = Dispatcher()
PACKAGES = [(50, 1.49), (100, 2.89), (250, 6.99), (500, 13.49), (1000, 26.49)]

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ Купить Telegram Stars", callback_data="catalog")],
        [InlineKeyboardButton(text="📦 Мои заказы", callback_data="orders")],
        [InlineKeyboardButton(text="💬 Поддержка", url=f"https://t.me/{SUPPORT}")],
    ])

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer("⭐ <b>SHRstore Stars</b>\n\nМагазин Telegram Stars.\nВыбери действие в меню ниже.",
                         reply_markup=main_menu(), parse_mode="HTML")

@dp.callback_query(F.data == "catalog")
async def catalog(call: CallbackQuery):
    rows = [[InlineKeyboardButton(text=f"⭐ {qty} Stars — ${price:.2f}", callback_data=f"buy:{qty}:{price}")]
            for qty, price in PACKAGES]
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="home")])
    await call.message.edit_text("Выбери пакет звёзд:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await call.answer()

@dp.callback_query(F.data.startswith("buy:"))
async def buy(call: CallbackQuery):
    _, qty, price = call.data.split(":")
    qty, price = int(qty), float(price)
    await call.message.edit_text(
        f"⭐ Заказ: {qty} Telegram Stars\nЦена магазина: ${price:.2f}\n\n"
        "Заказы пока оформляются через поддержку. Автоматическая выдача будет подключена после настройки поставщика.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💬 Оформить через поддержку", url=f"https://t.me/{SUPPORT}")],
            [InlineKeyboardButton(text="⬅️ В каталог", callback_data="catalog")]
        ]))
    if ADMIN_ID:
        await bot.send_message(ADMIN_ID, f"🛒 Запрос заказа\nПользователь: {call.from_user.id} (@{call.from_user.username or 'нет'})\nПакет: {qty} Stars\nЦена: ${price:.2f}")
    await call.answer("Заказ сформирован")

@dp.callback_query(F.data == "orders")
async def orders(call: CallbackQuery):
    await call.message.edit_text("📦 История заказов появится после подключения базы данных.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="home")]]))
    await call.answer()

@dp.callback_query(F.data == "home")
async def home(call: CallbackQuery):
    await call.message.edit_text("⭐ SHRstore Stars\n\nВыбери действие:", reply_markup=main_menu())
    await call.answer()

@dp.message()
async def fallback(message: Message):
    await message.answer("Открой меню командой /start", reply_markup=main_menu())

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
