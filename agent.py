import asyncio
import json
import gspread
from datetime import datetime, timedelta
from os import getenv
from dotenv import load_dotenv
from oauth2client.service_account import ServiceAccountCredentials

from aiogram import Bot, Dispatcher, types, F
from openai import AsyncOpenAI

load_dotenv()

# --- НАСТРОЙКИ ---
OPENROUTER_KEY = getenv("OPENAI_API_KEY") 
GOOGLE_SHEET_NAME = "Записи салон" 
WORKING_START = "10:00"
WORKING_END = "20:00"
SLOT_DURATION = 30  # минут

# ID чатов мастеров (замените на реальные ID)
MASTER_CHAT_ID = {
    "Ирина": 8005742286,
    "Мария": 8005742286,
    "София": 8005742286,
    "Арина": 8005742286,
}

client = AsyncOpenAI(api_key=OPENROUTER_KEY, base_url="https://openrouter.ai/api/v1")
bot = Bot(token=getenv("TELEGRAM_TOKEN"))
dp = Dispatcher()

# Хранилище контекста
user_history = {}

# --- РАБОТА С GOOGLE SHEETS ---

def get_gs_sheet():
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = ServiceAccountCredentials.from_json_keyfile_name("credentials.json", scope)
    client_gs = gspread.authorize(creds)
    return client_gs.open(GOOGLE_SHEET_NAME).sheet1

def save_to_google_sheets(client_name, date, time, service, master):
    """Сохраняет запись, гарантируя заполнение всех 6 колонок"""
    sheet = get_gs_sheet()
    sheet.append_row([
        datetime.now().strftime("%d.%m %H:%M"), # A: Дата создания
        client_name,                            # B: Клиент
        date,                                   # C: Дата приема
        time,                                   # D: Время
        service,                                # E: Услуга
        master                                  # F: Мастер
    ])

def get_free_slots(target_date):
    """Ищет занятое время в таблице и возвращает список свободных окон"""
    try:
        sheet = get_gs_sheet()
        records = sheet.get_all_records()
        
        # Собираем всё занятое время на конкретную дату
        # Предполагается, что в таблице есть колонки 'Дата' и 'Время'
        occupied_slots = [str(r.get('Время')) for r in records if str(r.get('Дата')) == target_date]
        
        fmt = "%H:%M"
        start = datetime.strptime(WORKING_START, fmt)
        end = datetime.strptime(WORKING_END, fmt)
        
        free_slots = []
        current = start
        while current < end:
            slot_str = current.strftime(fmt)
            if slot_str not in occupied_slots:
                free_slots.append(slot_str)
            current += timedelta(minutes=SLOT_DURATION)
        
        return free_slots
    except Exception as e:
        print(f"Ошибка при чтении таблицы: {e}")
        return []

# --- ОПИСАНИЕ ИНСТРУМЕНТОВ ДЛЯ ИИ ---
tools = [
    {
        "type": "function",
        "function": {
            "name": "check_availability",
            "description": "Узнать свободные окна на конкретную дату",
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "Дата в формате дд.мм (например 24.12)"}
                },
                "required": ["date"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "book_appointment",
            "description": "Записать клиента в таблицу",
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "Дата (дд.мм)"},
                    "time": {"type": "string", "description": "Время (чч:мм)"},
                    "service": {"type": "string", "description": "Название услуги"},
                    "master": {"type": "string", "description": "Имя мастера (Ирина, Мария, София или Арина)"}
                },
                "required": ["date", "time", "service", "master"]
            }
        }
    }
]

@dp.message()
async def handle_ai_chat(message: types.Message):
    user_id = message.from_user.id
    
    if user_id not in user_history:
        user_history[user_id] = [
            {"role": "system", "content": (
                f"Ты — администратор салона красоты. Сегодня {datetime.now().strftime('%d.%m.%Y')}. "
                "Твоя цель: записать клиента. Обязательно нужны: Дата, Время, Услуга и Мастер. "
                "Список мастеров: Ирина, Мария, София, Арина. "
                "Если клиент спрашивает о свободных местах, СНАЧАЛА спроси дату, а потом используй check_availability. "
                "НЕ вызывай book_appointment, пока не узнаешь имя мастера."
            )}
        ]
    
    user_history[user_id].append({"role": "user", "content": message.text})

    response = await client.chat.completions.create(
        model="openai/gpt-4o-mini",
        messages=user_history[user_id],
        tools=tools
    )

    ai_msg = response.choices[0].message
    
    if ai_msg.tool_calls:
        for tool_call in ai_msg.tool_calls:
            name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)
            
            if name == "check_availability":
                slots = get_free_slots(args['date'])
                if slots:
                    res_content = f"На {args['date']} свободны окна: {', '.join(slots)}"
                else:
                    res_content = f"На {args['date']} свободных мест нет."
                
                # Возвращаем результат функции ИИ, чтобы он ответил пользователю
                user_history[user_id].append(ai_msg)
                user_history[user_id].append({"role": "tool", "tool_call_id": tool_call.id, "content": res_content})
                
                second_res = await client.chat.completions.create(model="openai/gpt-4o-mini", messages=user_history[user_id])
                await message.answer(second_res.choices[0].message.content)

            elif name == "book_appointment":
                master = args.get('master')
                # Дополнительная проверка мастера в коде
                if not master or master not in MASTER_CHAT_ID:
                    await message.answer("Пожалуйста, выберите одного из наших мастеров: Ирина, Мария, София или Арина.")
                    return

                try:
                    save_to_google_sheets(
                        message.from_user.full_name, 
                        args['date'], 
                        args['time'], 
                        args['service'], 
                        master
                    )
                    
                    # Подтверждение пользователю
                    await message.answer(f"✅ Вы успешно записаны к мастеру {master}!\nУслуга: {args['service']}\nДата: {args['date']} в {args['time']}.")
                    
                    # Уведомление мастеру
                    m_id = MASTER_CHAT_ID.get(master)
                    await bot.send_message(m_id, f"🔔 НОВАЯ ЗАПИСЬ:\n👤 Клиент: {message.from_user.full_name}\n✂️ Услуга: {args['service']}\n📅 Время: {args['date']} {args['time']}")
                    
                    user_history[user_id] = [] # Очистка истории после успеха
                except Exception as e:
                    print(f"Ошибка сохранения: {e}")
                    await message.answer("Произошла техническая ошибка при доступе к таблице.")
    else:
        await message.answer(ai_msg.content)
        user_history[user_id].append({"role": "assistant", "content": ai_msg.content})

async def main():
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())