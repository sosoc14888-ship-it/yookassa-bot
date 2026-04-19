import os
import requests
from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor

BOT_TOKEN = os.getenv("BOT_TOKEN")
YOOKASSA_SHOP_ID = os.getenv("YOOKASSA_SHOP_ID")
YOOKASSA_SECRET = os.getenv("YOOKASSA_SECRET")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(bot)

payments = {}

def create_payment(amount, description):
    url = "https://api.yookassa.ru/v3/payments"
    auth = (YOOKASSA_SHOP_ID, YOOKASSA_SECRET)

    payload = {
        "amount": {"value": str(amount), "currency": "RUB"},
        "confirmation": {
            "type": "redirect",
            "return_url": "https://t.me/"
        },
        "capture": True,
        "description": description
    }

    res = requests.post(url, json=payload, auth=auth)
    data = res.json()

    return data["id"], data["confirmation"]["confirmation_url"]


def check_payment(payment_id):
    url = f"https://api.yookassa.ru/v3/payments/{payment_id}"
    auth = (YOOKASSA_SHOP_ID, YOOKASSA_SECRET)

    res = requests.get(url, auth=auth)
    return res.json()["status"]


@dp.message_handler(commands=["start"])
async def start(msg: types.Message):
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("💳 Купить", callback_data="buy"))
    await msg.answer("Жми 👇", reply_markup=kb)


@dp.callback_query_handler(lambda c: c.data == "buy")
async def buy(call: types.CallbackQuery):
    user_id = call.from_user.id

    payment_id, link = create_payment(100, f"user_{user_id}")

    payments[user_id] = payment_id

    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("💳 Оплатить", url=link))
    kb.add(types.InlineKeyboardButton("✅ Проверить", callback_data="check"))

    await call.message.answer("Оплати 👇", reply_markup=kb)


@dp.callback_query_handler(lambda c: c.data == "check")
async def check(call: types.CallbackQuery):
    user_id = call.from_user.id

    if user_id not in payments:
        await call.message.answer("❌ Нет платежа")
        return

    status = check_payment(payments[user_id])

    if status == "succeeded":
        await call.message.answer("✅ Оплата прошла")
        del payments[user_id]
    else:
        await call.message.answer("❌ Не оплачено")


if __name__ == "__main__":
    print("🚀 Бот запущен")
    executor.start_polling(dp, skip_updates=True)