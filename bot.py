import os
import json
import asyncio
import requests

from datetime import datetime
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
import re
import html



load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
API_KEY = os.getenv("API_KEY")
FOLDER_ID = os.getenv("FOLDER_ID")
AGENT_ID = os.getenv("AGENT_ID")
PROXY_URL = os.getenv("PROXY_URL", None)



if PROXY_URL:
    session = AiohttpSession(proxy=PROXY_URL)
    print(f"🔗 Используется прокси: {PROXY_URL}")
else:
    session = None
    print("⚠️ Прокси не настроен. Используется системный VPN.")



bot = Bot(
    token=TELEGRAM_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    session=session
)

dp = Dispatcher()



CHAT_HISTORY_FILE = "chat_history.json"



SYSTEM_PROMPT = """
Ты — интеллектуальный AI-ассистент по химии и математическому моделированию химических процессов.

Ты работаешь со scientific RAG-базой знаний.

Правила:
• отвечай только на основе документов;
• не выдумывай факты;
• используй научный стиль;
• структурируй ответ;
• если информации нет — сообщи об этом.
"""



def save_message(user_id: int, role: str, content: str):

    try:
        with open(CHAT_HISTORY_FILE, "r", encoding="utf-8") as f:
            history = json.load(f)

    except FileNotFoundError:
        history = {}

    if str(user_id) not in history:
        history[str(user_id)] = []

    history[str(user_id)].append({
        "role": role,
        "content": content[:1000],
        "timestamp": datetime.now().isoformat()
    })

    history[str(user_id)] = history[str(user_id)][-50:]

    with open(CHAT_HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)



def clear_user_history(user_id: int):

    try:
        with open(CHAT_HISTORY_FILE, "r", encoding="utf-8") as f:
            history = json.load(f)

        if str(user_id) in history:
            del history[str(user_id)]

            with open(CHAT_HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(history, f, ensure_ascii=False, indent=2)

            return True

        return False

    except FileNotFoundError:
        return False



def get_user_history(user_id: int):

    try:
        with open(CHAT_HISTORY_FILE, "r", encoding="utf-8") as f:
            history = json.load(f)

        return history.get(str(user_id), [])

    except FileNotFoundError:
        return []



def query_ai_studio(user_query: str):

    url = "https://ai.api.cloud.yandex.net/v1/responses"

    headers = {
        "Authorization": f"Api-Key {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "prompt": {
            "id": AGENT_ID
        },
        "input": user_query
    }

    try:

        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=120
        )

        print("STATUS:", response.status_code)

        if response.status_code == 200:

            data = response.json()

            answer_text = ""

            if "output" in data:

                for item in data["output"]:

                    if item.get("type") == "message":

                        for content in item.get("content", []):

                            if content.get("type") == "output_text":

                                answer_text += content.get("text", "")

            if not answer_text:
                answer_text = "Не удалось получить ответ от модели."

            return {
                "success": True,
                "answer": answer_text
            }

        else:

            return {
                "success": False,
                "answer": f"Ошибка API: {response.status_code}\n\n{response.text[:500]}"
            }

    except Exception as e:

        return {
            "success": False,
            "answer": f"Ошибка подключения:\n{str(e)}"
        }


def clean_html(text: str) -> str:

    text = re.sub(r"</?sub>", "", text)
    text = re.sub(r"</?sup>", "", text)
    text = html.unescape(text)
    return text




@dp.message(Command("start"))
async def start_command(message: types.Message):

    text = """
🧪 <b>Интеллектуальный AI-агент</b>

Я анализирую научные статьи по химии
и математическому моделированию.

📚 <b>База знаний:</b>
• 50 научных статей
• PDF документы
• исследования

<b>Я умею:</b>
🔍 Анализировать научные тексты
📝 Кратко пересказывать статьи
💡 Объяснять сложные термины
📊 Выделять выводы и методы

<b>Примеры запросов:</b>
• Объясни электроконвекцию
• Сравни методы синтеза
• Какие выводы у исследования?

/help — Справка по командам
"""

    await message.answer(text)




@dp.message(Command("help"))
async def help_command(message: types.Message):

    text = """
💡 <b>Руководство по использованию</b>

<b>Типы запросов:</b>
📌 Поиск информации:
"Какая температура синтеза в статье?"

📌 Объяснение терминов:
"Что такое константа Михаэлиса?"

📌 Анализ и сравнение:
"Сравни методы синтеза из статей А и Б"

📌 Пересказ:
"Кратко перескажи статью про наночастицы"

<b>Доступные команды:</b>
/start — Главное меню
/help — Эта справка
/about — Информация об агенте
/clear — Очистить историю диалога
/history — Показать последние запросы

⚠️ Я отвечаю строго на основе загруженных документов
"""

    await message.answer(text)




@dp.message(Command("about"))
async def about_command(message: types.Message):

    text = """
🔬 <b>Об агенте</b>

<b>Название:</b> Интеллектуальный агент для анализа научных статей

<b>Область знаний:</b>
• Химия
• Физическая химия
• Математическое моделирование

<b>Технические характеристики:</b>
🧠 Модель: DeepSeek V3.2
📚 База знаний: 50 научных статей
🔍 Поиск: Гибридный (векторный + лексический)
💾 Память: Сохраняет контекст диалога

<b>Разработано в рамках курсового проекта</b>
Тема: "Разработка интеллектуального агента с применением технологии RAG"
"""

    await message.answer(text)




@dp.message(Command("clear"))
async def clear_command(message: types.Message):

    if clear_user_history(message.from_user.id):

        await message.answer("🗑 <b>История диалога очищена!</b>\nНачинаем новый диалог.")

    else:

        await message.answer("✅ История диалога уже пуста.")




@dp.message(Command("history"))
async def history_command(message: types.Message):

    user_history = get_user_history(message.from_user.id)

    if not user_history:

        await message.answer("📝 <b>История пуста.</b>\nЗадайте первый вопрос!")
        return

    history_text = f"📋 <b>Последние {min(10, len(user_history))} сообщений:</b>\n\n"

    for msg in user_history[-10:]:

        emoji = "🔬" if msg['role'] == 'user' else "🤖"
        role_name = "Вопрос" if msg['role'] == 'user' else "Ответ"

        content_preview = msg['content'][:80] + "..." if len(msg['content']) > 80 else msg['content']

        history_text += f"{emoji} <b>{role_name}:</b> {content_preview}\n"

        if 'timestamp' in msg:
            history_text += f"   <i>{msg['timestamp'][:16]}</i>\n"

        history_text += "\n"

    await message.answer(history_text)




@dp.message()
async def handle_message(message: types.Message):

    user_id = message.from_user.id
    query = message.text.strip()

    if not query:
        return

    save_message(user_id, "user", query)

    await bot.send_chat_action(
        chat_id=message.chat.id,
        action="typing"
    )

    processing = await message.answer(
        "🔍 <i>Анализирую документы...</i>"
    )

    result = query_ai_studio(query)

    try:
        await processing.delete()
    except:
        pass

    if result["success"]:

        answer = result["answer"]
        answer = clean_html(answer)

        save_message(user_id, "assistant", answer)

        if len(answer) > 4000:

            for i in range(0, len(answer), 4000):

                await message.answer(
                    answer[i:i + 4000]
                )

                await asyncio.sleep(0.5)

        else:

            await message.answer(answer)

    else:

        await message.answer(
            f"❌ {result['answer']}"
        )




async def main():

    print("=" * 50)
    print("🧪 AI AGENT STARTED")
    print("=" * 50)

    me = await bot.get_me()

    print(f"🤖 BOT: @{me.username}")

    await dp.start_polling(bot)




if __name__ == "__main__":
    asyncio.run(main())