
import logging
import sqlite3
import datetime
import asyncio
from typing import Dict, List, Tuple, Optional, Any

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.keyboard import InlineKeyboardBuilder

# ========== НАСТРОЙКИ ==========
BOT_TOKEN = "8095288450:AAGDElaoSyCkzQ9T8gyfg4xLKTrEXfig_P4"

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# ========== БАЗА ПРОДУКТОВ И РЕЦЕПТОВ (в памяти) ==========
PRODUCTS_DB = {
    # Молочные продукты
    "молоко": {"calories": 60, "proteins": 3.2, "fats": 3.6, "carbs": 4.8},
    "творог": {"calories": 120, "proteins": 16, "fats": 5, "carbs": 3},
    "йогурт": {"calories": 80, "proteins": 5, "fats": 2.5, "carbs": 10},
    "кефир": {"calories": 50, "proteins": 3, "fats": 2.5, "carbs": 4},
    "сыр": {"calories": 350, "proteins": 25, "fats": 28, "carbs": 0.5},
    # Мясо и рыба
    "курица": {"calories": 165, "proteins": 31, "fats": 3.6, "carbs": 0},
    "говядина": {"calories": 250, "proteins": 26, "fats": 17, "carbs": 0},
    "свинина": {"calories": 320, "proteins": 20, "fats": 27, "carbs": 0},
    "рыба": {"calories": 120, "proteins": 20, "fats": 4, "carbs": 0},
    "тунец": {"calories": 130, "proteins": 29, "fats": 1, "carbs": 0},
    "лосось": {"calories": 208, "proteins": 20, "fats": 13, "carbs": 0},
    # Яйца
    "яйца": {"calories": 155, "proteins": 13, "fats": 11, "carbs": 1.1},
    # Овощи
    "огурец": {"calories": 15, "proteins": 0.8, "fats": 0.1, "carbs": 3},
    "помидор": {"calories": 18, "proteins": 0.9, "fats": 0.2, "carbs": 3.9},
    "капуста": {"calories": 27, "proteins": 1.8, "fats": 0.1, "carbs": 4.7},
    "морковь": {"calories": 35, "proteins": 1.3, "fats": 0.2, "carbs": 6.9},
    "картофель": {"calories": 77, "proteins": 2, "fats": 0.4, "carbs": 16.3},
    "брокколи": {"calories": 34, "proteins": 2.8, "fats": 0.4, "carbs": 6.6},
    "лук": {"calories": 40, "proteins": 1.1, "fats": 0.1, "carbs": 8.1},
    "чеснок": {"calories": 149, "proteins": 6.5, "fats": 0.5, "carbs": 29.9},
    "перец": {"calories": 26, "proteins": 1.3, "fats": 0.3, "carbs": 5.3},
    # Фрукты
    "яблоко": {"calories": 52, "proteins": 0.3, "fats": 0.2, "carbs": 14},
    "банан": {"calories": 95, "proteins": 1.5, "fats": 0.2, "carbs": 22},
    "апельсин": {"calories": 47, "proteins": 0.9, "fats": 0.1, "carbs": 11.8},
    "груша": {"calories": 57, "proteins": 0.4, "fats": 0.3, "carbs": 15},
    # Крупы
    "гречка": {"calories": 343, "proteins": 13, "fats": 3.4, "carbs": 72},
    "рис": {"calories": 365, "proteins": 7, "fats": 1, "carbs": 79},
    "овсянка": {"calories": 370, "proteins": 13, "fats": 6.5, "carbs": 65},
    "макароны": {"calories": 360, "proteins": 12, "fats": 1.5, "carbs": 73},
    # Хлеб
    "хлеб": {"calories": 265, "proteins": 9, "fats": 3.2, "carbs": 49},
    # Напитки
    "кофе": {"calories": 2, "proteins": 0.1, "fats": 0.1, "carbs": 0.3},
    "чай": {"calories": 1, "proteins": 0, "fats": 0, "carbs": 0.3},
    "вода": {"calories": 0, "proteins": 0, "fats": 0, "carbs": 0},
}

RECIPES_DB = [
    {
        "name": "Омлет с овощами",
        "ingredients": ["яйца", "молоко", "помидор", "лук"],
        "instructions": "Взбейте яйца с молоком, добавьте нарезанные овощи, посолите и пожарьте на сковороде.",
        "calories_per_serving": 250
    },
    {
        "name": "Куриная грудка с гречкой",
        "ingredients": ["курица", "гречка", "лук", "морковь"],
        "instructions": "Отварите гречку, отдельно обжарьте курицу с луком и морковью, смешайте.",
        "calories_per_serving": 450
    },
    {
        "name": "Салат с тунцом",
        "ingredients": ["тунец", "яйца", "огурец", "помидор"],
        "instructions": "Нарежьте все ингредиенты, смешайте, заправьте оливковым маслом.",
        "calories_per_serving": 300
    },
    {
        "name": "Творожная запеканка",
        "ingredients": ["творог", "яйца", "манка", "сахар"],
        "instructions": "Смешайте творог с яйцами и манкой, выпекайте в духовке 30 минут.",
        "calories_per_serving": 200
    }
]

# ========== РАБОТА С БАЗОЙ ДАННЫХ ==========
class Database:
    """Класс для работы с SQLite."""
    def __init__(self, db_path: str = "bot_database.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Создание таблиц, если их нет (синхронно при запуске)."""
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            # Пользователи
            cur.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    registered_date TEXT
                )
            ''')
            # Записи продуктов
            cur.execute('''
                CREATE TABLE IF NOT EXISTS food_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    product_name TEXT,
                    weight INTEGER,
                    calories REAL,
                    proteins REAL,
                    fats REAL,
                    carbs REAL,
                    date TEXT,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            # Тренировки
            cur.execute('''
                CREATE TABLE IF NOT EXISTS workouts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    workout_type TEXT,
                    duration INTEGER,
                    calories_burned INTEGER,
                    notes TEXT,
                    date TEXT,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            # Задачи
            cur.execute('''
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    task_text TEXT,
                    created_date TEXT,
                    due_date TEXT,
                    completed INTEGER DEFAULT 0,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            # Заметки
            cur.execute('''
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    note_text TEXT,
                    created_date TEXT,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            conn.commit()

    async def add_user(self, user_id: int, username: str, first_name: str, last_name: str = ""):
        """Добавить пользователя, если его нет."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR IGNORE INTO users (user_id, username, first_name, last_name, registered_date) VALUES (?, ?, ?, ?, ?)",
                (user_id, username, first_name, last_name, datetime.datetime.now().isoformat())
            )
            await db.commit()

    # Продукты
    async def add_food_entry(self, user_id: int, product_name: str, weight: int,
                             calories: float, proteins: float, fats: float, carbs: float):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO food_entries (user_id, product_name, weight, calories, proteins, fats, carbs, date) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (user_id, product_name, weight, calories, proteins, fats, carbs, datetime.datetime.now().isoformat())
            )
            await db.commit()

    async def get_today_food(self, user_id: int) -> List[Dict]:
        """Получить продукты за сегодня."""
        today_start = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM food_entries WHERE user_id = ? AND date >= ? ORDER BY date DESC",
                (user_id, today_start)
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    # Тренировки
    async def add_workout(self, user_id: int, workout_type: str, duration: int, calories_burned: int, notes: str = ""):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO workouts (user_id, workout_type, duration, calories_burned, notes, date) VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, workout_type, duration, calories_burned, notes, datetime.datetime.now().isoformat())
            )
            await db.commit()

    async def get_workouts(self, user_id: int, limit: int = 20) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM workouts WHERE user_id = ? ORDER BY date DESC LIMIT ?",
                (user_id, limit)
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    # Задачи
    async def add_task(self, user_id: int, task_text: str, due_date: Optional[str] = None):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO tasks (user_id, task_text, created_date, due_date, completed) VALUES (?, ?, ?, ?, 0)",
                (user_id, task_text, datetime.datetime.now().isoformat(), due_date)
            )
            await db.commit()

    async def get_tasks(self, user_id: int, include_completed: bool = False) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if include_completed:
                cursor = await db.execute(
                    "SELECT * FROM tasks WHERE user_id = ? ORDER BY completed, created_date DESC",
                    (user_id,)
                )
            else:
                cursor = await db.execute(
                    "SELECT * FROM tasks WHERE user_id = ? AND completed = 0 ORDER BY created_date DESC",
                    (user_id,)
                )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def complete_task(self, task_id: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("UPDATE tasks SET completed = 1 WHERE id = ?", (task_id,))
            await db.commit()

    async def delete_task(self, task_id: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            await db.commit()

    # Заметки
    async def add_note(self, user_id: int, note_text: str):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO notes (user_id, note_text, created_date) VALUES (?, ?, ?)",
                (user_id, note_text, datetime.datetime.now().isoformat())
            )
            await db.commit()

    async def get_notes(self, user_id: int) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM notes WHERE user_id = ? ORDER BY created_date DESC",
                (user_id,)
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def delete_note(self, note_id: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
            await db.commit()

# Инициализация БД (создаст файл, если нет)
db = Database()

# ========== КЛАВИАТУРЫ ==========
def main_keyboard() -> ReplyKeyboardMarkup:
    """Главное меню."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🍎 КБЖУ"), KeyboardButton(text="🏋️ Тренировки")],
            [KeyboardButton(text="✅ Задачи"), KeyboardButton(text="📝 Заметки")],
            [KeyboardButton(text="🍳 Рецепты"), KeyboardButton(text="📊 Статистика")]
        ],
        resize_keyboard=True
    )

def kbju_keyboard() -> ReplyKeyboardMarkup:
    """Меню раздела КБЖУ."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Добавить продукт")],
            [KeyboardButton(text="📋 Мои продукты сегодня")],
            [KeyboardButton(text="🔍 Поиск продуктов")],
            [KeyboardButton(text="◀️ Назад")]
        ],
        resize_keyboard=True
    )

def workout_keyboard() -> ReplyKeyboardMarkup:
    """Меню раздела тренировок."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Записать тренировку")],
            [KeyboardButton(text="📋 История тренировок")],
            [KeyboardButton(text="◀️ Назад")]
        ],
        resize_keyboard=True
    )

def tasks_keyboard() -> ReplyKeyboardMarkup:
    """Меню раздела задач."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Новая задача")],
            [KeyboardButton(text="📋 Список задач")],
            [KeyboardButton(text="✅ Отметить выполненной")],
            [KeyboardButton(text="❌ Удалить задачу")],
            [KeyboardButton(text="◀️ Назад")]
        ],
        resize_keyboard=True
    )

def notes_keyboard() -> ReplyKeyboardMarkup:
    """Меню раздела заметок."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Новая заметка")],
            [KeyboardButton(text="📋 Мои заметки")],
            [KeyboardButton(text="❌ Удалить заметку")],
            [KeyboardButton(text="◀️ Назад")]
        ],
        resize_keyboard=True
    )

def recipes_keyboard() -> ReplyKeyboardMarkup:
    """Меню раздела рецептов."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📋 Все рецепты")],
            [KeyboardButton(text="🔍 Поиск рецепта")],
            [KeyboardButton(text="◀️ Назад")]
        ],
        resize_keyboard=True
    )

def back_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура только с кнопкой 'Назад' (для состояний)."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="◀️ Назад")]],
        resize_keyboard=True
    )

# Инлайн клавиатура для подтверждения
def confirm_keyboard(action: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="✅ Да", callback_data=f"confirm_{action}"))
    builder.add(InlineKeyboardButton(text="❌ Нет", callback_data=f"cancel_{action}"))
    return builder.as_markup()

# Инлайн клавиатура для выбора продукта при поиске
def products_inline_keyboard(products: List[Tuple[str, dict]]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for name, info in products[:10]:  # максимум 10 продуктов
        builder.add(InlineKeyboardButton(
            text=f"{name.title()} ({info['calories']} ккал/100г)",
            callback_data=f"select_product_{name}"
        ))
    builder.adjust(1)
    return builder.as_markup()

# Инлайн клавиатура для списка задач (с ID)
def tasks_inline_keyboard(tasks: List[Dict], action: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for task in tasks:
        short_text = task['task_text'][:30] + "..." if len(task['task_text']) > 30 else task['task_text']
        builder.add(InlineKeyboardButton(
            text=f"{'✅' if task['completed'] else '◻️'} {short_text}",
            callback_data=f"{action}_{task['id']}"
        ))
    builder.adjust(1)
    return builder.as_markup()

# Инлайн клавиатура для списка заметок
def notes_inline_keyboard(notes: List[Dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for note in notes:
        short_text = note['note_text'][:30] + "..." if len(note['note_text']) > 30 else note['note_text']
        builder.add(InlineKeyboardButton(
            text=f"📌 {short_text}",
            callback_data=f"delete_note_{note['id']}"
        ))
    builder.adjust(1)
    return builder.as_markup()

# ========== СОСТОЯНИЯ FSM ==========
class KBJUStates(StatesGroup):
    waiting_for_product_name = State()
    waiting_for_product_weight = State()

class WorkoutStates(StatesGroup):
    waiting_for_type = State()
    waiting_for_duration = State()
    waiting_for_calories = State()
    waiting_for_notes = State()

class TaskStates(StatesGroup):
    waiting_for_text = State()
    waiting_for_due_date = State()
    waiting_for_task_id_to_complete = State()
    waiting_for_task_id_to_delete = State()

class NoteStates(StatesGroup):
    waiting_for_text = State()
    waiting_for_note_id_to_delete = State()

class RecipeStates(StatesGroup):
    waiting_for_search = State()

# ========== ИНИЦИАЛИЗАЦИЯ БОТА ==========
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# ========== ОБРАБОТЧИКИ КОМАНД ==========
@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start."""
    user = message.from_user
    await db.add_user(user.id, user.username or "", user.first_name or "", user.last_name or "")
    await message.answer(
        f"Привет, {user.first_name}! Я бот для учёта питания и тренировок.\n"
        f"Выбери раздел в меню ниже:",
        reply_markup=main_keyboard()
    )

# ========== ОБРАБОТЧИКИ ГЛАВНОГО МЕНЮ ==========
@dp.message(F.text == "🍎 КБЖУ")
async def goto_kbju(message: Message):
    await message.answer("Раздел КБЖУ. Выбери действие:", reply_markup=kbju_keyboard())

@dp.message(F.text == "🏋️ Тренировки")
async def goto_workouts(message: Message):
    await message.answer("Раздел тренировок. Выбери действие:", reply_markup=workout_keyboard())

@dp.message(F.text == "✅ Задачи")
async def goto_tasks(message: Message):
    await message.answer("Раздел задач. Выбери действие:", reply_markup=tasks_keyboard())

@dp.message(F.text == "📝 Заметки")
async def goto_notes(message: Message):
    await message.answer("Раздел заметок. Выбери действие:", reply_markup=notes_keyboard())

@dp.message(F.text == "🍳 Рецепты")
async def goto_recipes(message: Message):
    await message.answer("Раздел рецептов. Выбери действие:", reply_markup=recipes_keyboard())

@dp.message(F.text == "📊 Статистика")
async def goto_stats(message: Message):
    # Здесь можно добавить статистику, пока просто заглушка
    await message.answer("Статистика пока в разработке. Загляни позже!")

@dp.message(F.text == "◀️ Назад")
async def go_back(message: Message, state: FSMContext):
    """Возврат в главное меню из любого раздела."""
    await state.clear()
    await message.answer("Главное меню:", reply_markup=main_keyboard())

# ========== КБЖУ: ОБРАБОТЧИКИ ==========
@dp.message(F.text == "➕ Добавить продукт")
async def add_product_start(message: Message, state: FSMContext):
    await message.answer("Введите название продукта (например, 'яблоко'):", reply_markup=back_keyboard())
    await state.set_state(KBJUStates.waiting_for_product_name)

@dp.message(KBJUStates.waiting_for_product_name)
async def process_product_name(message: Message, state: FSMContext):
    if message.text == "◀️ Назад":
        await state.clear()
        await goto_kbju(message)
        return
    product_name = message.text.lower().strip()
    # Ищем продукт в базе
    if product_name in PRODUCTS_DB:
        await state.update_data(product_name=product_name)
        await message.answer(f"Найден продукт: {product_name.title()}.\nВведите вес в граммах (только число):")
        await state.set_state(KBJUStates.waiting_for_product_weight)
    else:
        # Предложим похожие
        similar = [p for p in PRODUCTS_DB if product_name in p][:5]
        if similar:
            sim_text = ", ".join(similar)
            await message.answer(f"Продукт '{product_name}' не найден. Возможно, вы имели в виду: {sim_text}?\nПопробуйте ещё раз или нажмите 'Назад'.")
        else:
            await message.answer(f"Продукт '{product_name}' не найден. Попробуйте ещё раз или нажмите 'Назад'.")

@dp.message(KBJUStates.waiting_for_product_weight)
async def process_product_weight(message: Message, state: FSMContext):
    if message.text == "◀️ Назад":
        await state.clear()
        await goto_kbju(message)
        return
    try:
        weight = int(message.text)
        if weight <= 0:
            await message.answer("Вес должен быть положительным числом. Попробуйте ещё раз.")
            return
    except ValueError:
        await message.answer("Пожалуйста, введите целое число граммов.")
        return

    data = await state.get_data()
    product_name = data['product_name']
    product_info = PRODUCTS_DB[product_name]
    # Рассчитываем КБЖУ на указанный вес
    factor = weight / 100
    calories = product_info['calories'] * factor
    proteins = product_info['proteins'] * factor
    fats = product_info['fats'] * factor
    carbs = product_info['carbs'] * factor

    # Сохраняем в БД
    await db.add_food_entry(
        user_id=message.from_user.id,
        product_name=product_name,
        weight=weight,
        calories=calories,
        proteins=proteins,
        fats=fats,
        carbs=carbs
    )

    await message.answer(
        f"✅ Добавлено: {product_name.title()} {weight}г\n"
        f"Ккал: {calories:.1f}, Белки: {proteins:.1f}, Жиры: {fats:.1f}, Углеводы: {carbs:.1f}",
        reply_markup=kbju_keyboard()
    )
    await state.clear()

@dp.message(F.text == "📋 Мои продукты сегодня")
async def show_today_food(message: Message):
    entries = await db.get_today_food(message.from_user.id)
    if not entries:
        await message.answer("За сегодня нет записей о продуктах.")
        return

    total_cal = sum(e['calories'] for e in entries)
    total_prot = sum(e['proteins'] for e in entries)
    total_fat = sum(e['fats'] for e in entries)
    total_carb = sum(e['carbs'] for e in entries)

    text = "🍽 Ваши продукты за сегодня:\n\n"
    for e in entries:
        text += f"• {e['product_name'].title()} {e['weight']}г: {e['calories']:.1f} ккал\n"
    text += f"\nИтого: {total_cal:.1f} ккал, Б:{total_prot:.1f} Ж:{total_fat:.1f} У:{total_carb:.1f}"
    await message.answer(text)

@dp.message(F.text == "🔍 Поиск продуктов")
async def search_products_start(message: Message, state: FSMContext):
    await message.answer("Введите название продукта для поиска:", reply_markup=back_keyboard())
    await state.set_state(RecipeStates.waiting_for_search)  # используем состояние поиска рецептов или своё

# Поиск продуктов (обработчик)
@dp.message(RecipeStates.waiting_for_search)
async def process_product_search(message: Message, state: FSMContext):
    if message.text == "◀️ Назад":
        await state.clear()
        await goto_kbju(message)
        return
    query = message.text.lower().strip()
    results = [(name, info) for name, info in PRODUCTS_DB.items() if query in name]
    if not results:
        await message.answer(f"По запросу '{query}' ничего не найдено.")
    else:
        await message.answer(
            f"Найдено продуктов: {len(results)}. Выберите для подробностей:",
            reply_markup=products_inline_keyboard(results)
        )
    await state.clear()

# Инлайн обработчик выбора продукта
@dp.callback_query(F.data.startswith("select_product_"))
async def select_product_callback(callback: CallbackQuery):
    product_name = callback.data.replace("select_product_", "")
    info = PRODUCTS_DB.get(product_name)
    if not info:
        await callback.answer("Продукт не найден")
        return
    text = f"🍎 {product_name.title()}\nНа 100г:\n" \
           f"Калории: {info['calories']} ккал\n" \
           f"Белки: {info['proteins']}г\n" \
           f"Жиры: {info['fats']}г\n" \
           f"Углеводы: {info['carbs']}г"
    await callback.message.edit_text(text, reply_markup=None)
    await callback.answer()

# ========== ТРЕНИРОВКИ ==========
@dp.message(F.text == "➕ Записать тренировку")
async def add_workout_start(message: Message, state: FSMContext):
    await message.answer("Введите тип тренировки (например, 'бег', 'силовая'):", reply_markup=back_keyboard())
    await state.set_state(WorkoutStates.waiting_for_type)

@dp.message(WorkoutStates.waiting_for_type)
async def process_workout_type(message: Message, state: FSMContext):
    if message.text == "◀️ Назад":
        await state.clear()
        await goto_workouts(message)
        return
    await state.update_data(workout_type=message.text)
    await message.answer("Введите продолжительность в минутах:")
    await state.set_state(WorkoutStates.waiting_for_duration)

@dp.message(WorkoutStates.waiting_for_duration)
async def process_workout_duration(message: Message, state: FSMContext):
    if message.text == "◀️ Назад":
        await state.clear()
        await goto_workouts(message)
        return
    try:
        duration = int(message.text)
        if duration <= 0:
            await message.answer("Продолжительность должна быть положительным числом.")
            return
    except ValueError:
        await message.answer("Пожалуйста, введите целое число минут.")
        return
    await state.update_data(duration=duration)
    await message.answer("Введите примерное количество сожжённых калорий (целое число):")
    await state.set_state(WorkoutStates.waiting_for_calories)

@dp.message(WorkoutStates.waiting_for_calories)
async def process_workout_calories(message: Message, state: FSMContext):
    if message.text == "◀️ Назад":
        await state.clear()
        await goto_workouts(message)
        return
    try:
        calories = int(message.text)
        if calories < 0:
            await message.answer("Калории не могут быть отрицательными.")
            return
    except ValueError:
        await message.answer("Введите целое число калорий.")
        return
    await state.update_data(calories_burned=calories)
    await message.answer("Добавьте заметку (или отправьте 'пропустить'):")
    await state.set_state(WorkoutStates.waiting_for_notes)

@dp.message(WorkoutStates.waiting_for_notes)
async def process_workout_notes(message: Message, state: FSMContext):
    if message.text == "◀️ Назад":
        await state.clear()
        await goto_workouts(message)
        return
    notes = "" if message.text.lower() == "пропустить" else message.text
    data = await state.get_data()
    await db.add_workout(
        user_id=message.from_user.id,
        workout_type=data['workout_type'],
        duration=data['duration'],
        calories_burned=data['calories_burned'],
        notes=notes
    )
    await message.answer(
        f"✅ Тренировка записана!\n"
        f"Тип: {data['workout_type']}\n"
        f"Длительность: {data['duration']} мин\n"
        f"Сожжено: {data['calories_burned']} ккал",
        reply_markup=workout_keyboard()
    )
    await state.clear()

@dp.message(F.text == "📋 История тренировок")
async def show_workouts(message: Message):
    workouts = await db.get_workouts(message.from_user.id)
    if not workouts:
        await message.answer("У вас пока нет записанных тренировок.")
        return
    text = "🏋 Ваши последние тренировки:\n\n"
    for w in workouts[:10]:
        date = datetime.datetime.fromisoformat(w['date']).strftime("%d.%m %H:%M")
        text += f"• {date} — {w['workout_type']}, {w['duration']} мин, {w['calories_burned']} ккал\n"
        if w['notes']:
            text += f"  Заметка: {w['notes']}\n"
    await message.answer(text)

# ========== ЗАДАЧИ ==========
@dp.message(F.text == "➕ Новая задача")
async def add_task_start(message: Message, state: FSMContext):
    await message.answer("Введите текст задачи:", reply_markup=back_keyboard())
    await state.set_state(TaskStates.waiting_for_text)

@dp.message(TaskStates.waiting_for_text)
async def process_task_text(message: Message, state: FSMContext):
    if message.text == "◀️ Назад":
        await state.clear()
        await goto_tasks(message)
        return
    await state.update_data(task_text=message.text)
    await message.answer("Введите срок выполнения (например, 'завтра' или 'пропустить'):")
    await state.set_state(TaskStates.waiting_for_due_date)

@dp.message(TaskStates.waiting_for_due_date)
async def process_task_duedate(message: Message, state: FSMContext):
    if message.text == "◀️ Назад":
        await state.clear()
        await goto_tasks(message)
        return
    due = None if message.text.lower() == "пропустить" else message.text
    data = await state.get_data()
    await db.add_task(
        user_id=message.from_user.id,
        task_text=data['task_text'],
        due_date=due
    )
    await message.answer("✅ Задача добавлена!", reply_markup=tasks_keyboard())
    await state.clear()

@dp.message(F.text == "📋 Список задач")
async def show_tasks(message: Message):
    tasks = await db.get_tasks(message.from_user.id)
    if not tasks:
        await message.answer("У вас нет активных задач.")
        return
    text = "📋 Ваши задачи:\n\n"
    for t in tasks:
        status = "✅" if t['completed'] else "◻️"
        due = f" (до {t['due_date']})" if t['due_date'] else ""
        text += f"{status} {t['task_text']}{due}\n"
    await message.answer(text)

@dp.message(F.text == "✅ Отметить выполненной")
async def complete_task_start(message: Message, state: FSMContext):
    tasks = await db.get_tasks(message.from_user.id, include_completed=False)
    if not tasks:
        await message.answer("Нет активных задач для отметки.")
        return
    await message.answer(
        "Выберите задачу, которую хотите отметить выполненной:",
        reply_markup=tasks_inline_keyboard(tasks, "complete")
    )
    # состояние не требуется, так как обработаем через callback

@dp.message(F.text == "❌ Удалить задачу")
async def delete_task_start(message: Message, state: FSMContext):
    tasks = await db.get_tasks(message.from_user.id, include_completed=True)
    if not tasks:
        await message.answer("Нет задач для удаления.")
        return
    await message.answer(
        "Выберите задачу для удаления:",
        reply_markup=tasks_inline_keyboard(tasks, "delete")
    )

# Инлайн обработчики задач
@dp.callback_query(F.data.startswith("complete_"))
async def complete_task_callback(callback: CallbackQuery):
    task_id = int(callback.data.split("_")[1])
    await db.complete_task(task_id)
    await callback.answer("Задача отмечена выполненной!")
    # Обновим сообщение, убрав клавиатуру
    await callback.message.edit_text("✅ Задача выполнена!", reply_markup=None)

@dp.callback_query(F.data.startswith("delete_"))
async def delete_task_callback(callback: CallbackQuery):
    # Убедимся, что это задача, а не заметка (delete_task_)
    if callback.data.startswith("delete_task_"):
        task_id = int(callback.data.split("_")[2])
        await db.delete_task(task_id)
        await callback.answer("Задача удалена!")
        await callback.message.edit_text("🗑 Задача удалена.", reply_markup=None)
    else:
        await callback.answer()

# ========== ЗАМЕТКИ ==========
@dp.message(F.text == "➕ Новая заметка")
async def add_note_start(message: Message, state: FSMContext):
    await message.answer("Введите текст заметки:", reply_markup=back_keyboard())
    await state.set_state(NoteStates.waiting_for_text)

@dp.message(NoteStates.waiting_for_text)
async def process_note_text(message: Message, state: FSMContext):
    if message.text == "◀️ Назад":
        await state.clear()
        await goto_notes(message)
        return
    await db.add_note(message.from_user.id, message.text)
    await message.answer("✅ Заметка сохранена!", reply_markup=notes_keyboard())
    await state.clear()

@dp.message(F.text == "📋 Мои заметки")
async def show_notes(message: Message):
    notes = await db.get_notes(message.from_user.id)
    if not notes:
        await message.answer("У вас пока нет заметок.")
        return
    text = "📝 Ваши заметки:\n\n"
    for n in notes:
        date = datetime.datetime.fromisoformat(n['created_date']).strftime("%d.%m %H:%M")
        text += f"• {date}\n{n['note_text']}\n\n"
    await message.answer(text)

@dp.message(F.text == "❌ Удалить заметку")
async def delete_note_start(message: Message, state: FSMContext):
    notes = await db.get_notes(message.from_user.id)
    if not notes:
        await message.answer("Нет заметок для удаления.")
        return
    await message.answer(
        "Выберите заметку для удаления:",
        reply_markup=notes_inline_keyboard(notes)
    )

@dp.callback_query(F.data.startswith("delete_note_"))
async def delete_note_callback(callback: CallbackQuery):
    note_id = int(callback.data.split("_")[2])
    await db.delete_note(note_id)
    await callback.answer("Заметка удалена!")
    await callback.message.edit_text("🗑 Заметка удалена.", reply_markup=None)

# ========== РЕЦЕПТЫ ==========
@dp.message(F.text == "📋 Все рецепты")
async def show_all_recipes(message: Message):
    if not RECIPES_DB:
        await message.answer("Список рецептов пуст.")
        return
    text = "🍳 Все рецепты:\n\n"
    for idx, r in enumerate(RECIPES_DB, 1):
        text += f"{idx}. {r['name']} — {r['calories_per_serving']} ккал/порция\n"
    await message.answer(text)

@dp.message(F.text == "🔍 Поиск рецепта")
async def search_recipe_start(message: Message, state: FSMContext):
    await message.answer("Введите название рецепта или ключевое слово:", reply_markup=back_keyboard())
    await state.set_state(RecipeStates.waiting_for_search)

@dp.message(RecipeStates.waiting_for_search)
async def process_recipe_search(message: Message, state: FSMContext):
    if message.text == "◀️ Назад":
        await state.clear()
        await goto_recipes(message)
        return
    query = message.text.lower().strip()
    found = []
    for r in RECIPES_DB:
        if query in r['name'].lower() or any(query in ing.lower() for ing in r['ingredients']):
            found.append(r)
    if not found:
        await message.answer("Рецепты не найдены.")
    else:
        text = "🔍 Найденные рецепты:\n\n"
        for r in found:
            text += f"• {r['name']} — {r['calories_per_serving']} ккал\n"
            text += f"  Ингредиенты: {', '.join(r['ingredients'])}\n"
            text += f"  Приготовление: {r['instructions']}\n\n"
        await message.answer(text)
    await state.clear()

# ========== ЗАПУСК БОТА ==========
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    # Не забываем импортировать aiosqlite (добавим в начало файла, но здесь для ясности)
    import aiosqlite
    asyncio.run(main())