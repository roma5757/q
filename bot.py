import asyncio
import random
import time

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.filters import Command
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web

from config import BOT_TOKEN, WEBHOOK_URL
import database

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# Кнопка участия
def join_keyboard(giveaway_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎉 Участвовать", callback_data=f"join_{giveaway_id}")]
    ])


# Создание розыгрыша
@dp.message(Command("giveaway"))
async def create_giveaway(message: Message):
    if message.chat.type != "channel":
        return await message.answer("Команда работает только в канале.")

    winners = 1
    duration = 60  # секунд

    end_time = int(time.time()) + duration

    msg = await message.answer(
        "🎁 Розыгрыш!\n\nНажмите кнопку для участия.\n⏳ 1 минута",
        reply_markup=join_keyboard(0)
    )

    database.cursor.execute(
        "INSERT INTO giveaways (channel_id, message_id, winners_count, end_time) VALUES (?, ?, ?, ?)",
        (message.chat.id, msg.message_id, winners, end_time)
    )
    database.conn.commit()

    giveaway_id = database.cursor.lastrowid

    await msg.edit_reply_markup(reply_markup=join_keyboard(giveaway_id))


# Участие
@dp.callback_query(F.data.startswith("join_"))
async def join_giveaway(callback: CallbackQuery):
    giveaway_id = int(callback.data.split("_")[1])

    database.cursor.execute(
        "SELECT * FROM participants WHERE giveaway_id=? AND user_id=?",
        (giveaway_id, callback.from_user.id)
    )

    if database.cursor.fetchone():
        return await callback.answer("Вы уже участвуете!")

    database.cursor.execute(
        "INSERT INTO participants (giveaway_id, user_id) VALUES (?, ?)",
        (giveaway_id, callback.from_user.id)
    )
    database.conn.commit()

    await callback.answer("Вы участвуете 🎉")


# Проверка завершения
async def check_giveaways():
    while True:
        now = int(time.time())

        database.cursor.execute(
            "SELECT id, channel_id, message_id, winners_count FROM giveaways WHERE end_time<=? AND finished=0",
            (now,)
        )

        giveaways = database.cursor.fetchall()

        for giveaway in giveaways:
            giveaway_id, channel_id, message_id, winners_count = giveaway

            database.cursor.execute(
                "SELECT user_id FROM participants WHERE giveaway_id=?",
                (giveaway_id,)
            )

            users = [u[0] for u in database.cursor.fetchall()]

            if users:
                winners = random.sample(users, min(winners_count, len(users)))
                text = "🏆 Победители:\n" + "\n".join([f"<a href='tg://user?id={w}'>Пользователь</a>" for w in winners])
            else:
                text = "Нет участников."

            await bot.send_message(channel_id, text, parse_mode="HTML")

            database.cursor.execute(
                "UPDATE giveaways SET finished=1 WHERE id=?",
                (giveaway_id,)
            )
            database.conn.commit()

        await asyncio.sleep(10)


# Webhook
async def on_startup(app):
    await bot.set_webhook(WEBHOOK_URL)
    asyncio.create_task(check_giveaways())


def main():
    app = web.Application()
    dp.startup.register(on_startup)

    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")
    setup_application(app, dp, bot=bot)

    web.run_app(app, port=int(os.getenv("PORT", 8080)))


if __name__ == "__main__":
    main()