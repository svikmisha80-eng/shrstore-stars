import asyncio
import os
import logging
from PIL import Image, ImageDraw, ImageFont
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
BANNER = "/tmp/shrstore_banner.png"

def make_banner():
    w, h = 1000, 700
    im = Image.new("RGB", (w, h))
    px = im.load()
    for y in range(h):
        for x in range(w):
            glow = max(0, 1 - (((x-500)/620)**2 + ((y-300)/470)**2))
            px[x, y] = (int(8+28*glow), int(5+4*glow), int(25+95*glow))
    d = ImageDraw.Draw(im)
    try:
        title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 94)
        sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 42)
        small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 30)
    except OSError:
        title = sub = small = ImageFont.load_default()
    # stars and glowing orbit
    d.ellipse((265, 55, 735, 525), outline=(139, 55, 255), width=7)
    d.ellipse((285, 75, 715, 505), outline=(68, 34, 120), width=3)
    def star(cx, cy, r1, r2, color):
        pts = []
        for i in range(10):
            import math
            a = -math.pi/2 + i*math.pi/5
            r = r1 if i % 2 == 0 else r2
            pts.append((cx + r*math.cos(a), cy + r*math.sin(a)))
        d.polygon(pts, fill=color)
    star(500, 290, 190, 85, (255, 190, 30))
    star(155, 145, 35, 16, (255, 208, 65))
    star(840, 190, 28, 13, (190, 110, 255))
    star(825, 435, 23, 10, (255, 200, 55))
    d.rounded_rectangle((45, 535, 955, 665), radius=34, fill=(16, 8, 37), outline=(161, 67, 255), width=5)
    d.text((500, 570), "SHRstore", font=title, fill=(244, 235, 255), anchor="mm", stroke_width=2, stroke_fill=(92, 36, 180))
    d.text((500, 645), "TELEGRAM STARS  •  NFT", font=sub, fill=(197, 126, 255), anchor="mm")
    im.save(BANNER)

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
