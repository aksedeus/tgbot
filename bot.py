import asyncio
import logging
import sqlite3
from datetime import datetime
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

logging.basicConfig(level=logging.INFO)
TOKEN = ""
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

conn = sqlite3.connect('birthdays.db')
cursor = conn.cursor()
cursor.execute('''
CREATE TABLE IF NOT EXISTS birthdays (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    name TEXT,
    date TEXT
)
''')
conn.commit()


@dp.message(Command("start"))
async def cmd_start(message: Message):
    user_name = message.from_user.first_name
    await message.answer(
        f"Привет, {user_name}!\n"
        f"Я бот для сохранения дней рождения друзей\n"
        f"Доступные команды:\n"
        f"/add имя ДД.ММ - добавить дату рождения\n"
        f"/delete имя - удалить дату по имени\n"
        f"/datelist - список всех дней рождений\n"
        f"/help - помощь"
    )


@dp.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "ПОМОЩЬ\n\n"
        "/add имя ДД.ММ - добавить дату рождения (пример: /add Анна 15.05)\n"
        "/delete имя - удалить запись (пример: /delete Анна)\n"
        "/datelist - показать все сохранённые даты\n"
        "/start - приветствие\n\n"
        "Бот будет напоминать о днях рождения за 3 дня до события"
    )


@dp.message(Command("add"))
async def cmd_add(message: Message):
    try:
        parts = message.text.split()
        if len(parts) != 3:
            await message.answer("Неправильный формат. Используй: /add имя ДД.ММ")
            return

        name = parts[1]
        date_str = parts[2]

        try:
            datetime.strptime(date_str, "%d.%m")
        except ValueError:
            await message.answer("Неправильный формат даты. Используй ДД.ММ (например, 15.05)")
            return

        user_id = message.from_user.id

        cursor.execute("INSERT INTO birthdays (user_id, name, date) VALUES (?, ?, ?)",
                       (user_id, name, date_str))
        conn.commit()

        await message.answer(f"День рождения {name} ({date_str}) добавлен!")

    except Exception as e:
        await message.answer("Произошла ошибка. Попробуй ещё раз.")
        logging.error(f"Error in add: {e}")


@dp.message(Command("delete"))
async def cmd_delete(message: Message):
    try:
        parts = message.text.split()
        if len(parts) != 2:
            await message.answer("Неправильный формат. Используй: /delete имя")
            return

        name = parts[1]
        user_id = message.from_user.id

        cursor.execute("DELETE FROM birthdays WHERE user_id = ? AND name = ?",
                       (user_id, name))
        conn.commit()

        if cursor.rowcount > 0:
            await message.answer(f"Запись для {name} удалена!")
        else:
            await message.answer(f"Запись для {name} не найдена")

    except Exception as e:
        await message.answer("Произошла ошибка. Попробуй ещё раз.")
        logging.error(f"Error in delete: {e}")


@dp.message(Command("datelist"))
async def cmd_datelist(message: Message):
    try:
        user_id = message.from_user.id
        cursor.execute("SELECT name, date FROM birthdays WHERE user_id = ?", (user_id,))
        rows = cursor.fetchall()

        if not rows:
            await message.answer("У тебя пока нет сохранённых дней рождения")
            return

        text = "<b>ТВОИ ДНИ РОЖДЕНИЯ:</b>\n\n"
        for name, date in rows:
            text += f"{name} - {date}\n"

        await message.answer(text)

    except Exception as e:
        await message.answer("Произошла ошибка. Попробуй ещё раз.")
        logging.error(f"Error in datelist: {e}")


@dp.message()
async def echo_message(message: Message):
    user_name = message.from_user.first_name
    await message.answer(
        f"Привет, {user_name}!\n"
        f"Используй /help для списка команд"
    )


async def check_birthdays():
    while True:
        try:
            now = datetime.now()

            cursor.execute("SELECT user_id, name, date FROM birthdays")
            rows = cursor.fetchall()

            for user_id, name, date in rows:
                birth_date = datetime.strptime(date + f".{now.year}", "%d.%m.%Y")
                days_until = (birth_date - now).days

                if days_until <= 3:
                    await bot.send_message(
                        user_id,
                        f"НАПОМИНАНИЕ!\n\n"
                        f"Через {days_until+1} дня день рождения у {name} ({date})"
                    )

        except Exception as e:
            logging.error(f"Error in birthday check: {e}")

        await asyncio.sleep(86400)


async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    asyncio.create_task(check_birthdays())
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
