# SHRstore Stars

Telegram Stars shop starter built with Python + aiogram 3.

## Railway environment variables
- `BOT_TOKEN` — token from @BotFather
- `ADMIN_ID` — your numeric Telegram user ID (optional)
- `SUPPORT_USERNAME` — support account username without @ (default: shrstore_support)

## Start
`pip install -r requirements.txt` then `python bot.py`

This starter has a menu, package catalog, and order-request flow. It does not automatically deliver Stars or process fiat payments yet. Connect a legitimate fulfillment provider and payment flow before accepting paid orders. Telegram native Stars invoices use currency XTR and should not be confused with fiat prices in this demo catalog.
