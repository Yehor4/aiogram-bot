from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    CallbackQuery,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    FSInputFile
)
import aiohttp
import aiosqlite


router = Router()

DB_NAME = "yehor.sql"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY,
                        full_name TEXT,
                        age INTEGER
                        )
                        """)
        await db.commit()

async def clear_users():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("DELETE FROM users")
        await db.commit()



async def add_user(full_name, age):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("INSERT INTO users (full_name, age) VALUES(?, ?)", (full_name, age))
        await db.commit()


async def get_users():
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT * FROM users")
        result = await cursor.fetchall()
        return result





async def get_product(product_id):
    url = f"https://fakestoreapi.com/products/{product_id}"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status == 404:
                return None

            data = await resp.json()
            return data




def get_main_reply_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Зарегистрироваться")],
            [KeyboardButton(text="Старт"), KeyboardButton(text="Помощь")]

        ],
        resize_keyboard=True
    )

    return keyboard


def get_main_inline_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Сайт с одеждой", url="https://fakestoreapi.com/products/3")],
            [InlineKeyboardButton(text="Дальнейшая информация", callback_data="info_more")]

        ]
    )

    return keyboard

def get_main_inline_keyboard_2():
    keyboard_2 = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Дальнейшая помощь", callback_data="more_info")]


        ]

    )

    return keyboard_2





@router.callback_query(lambda c: c.data == "info_more")
async def procces_more_info(callback):
    await callback.message.answer("Этот бот на данный момент в разработке следите за дальнейшей информацией")
    await callback.answer()


@router.callback_query(lambda c: c.data == "more_info")
async def procces_info_more(callback):
    await callback.message.answer("Нажмите на команду сверху над этим сообщением")
    await callback.answer()



@router.message(Command("start"))
@router.message(F.text.lower() == "старт")
async def start(message: Message):
    await init_db()
    await message.answer("Привет я *простой* бот для тебя\n\nНапиши /help для помощи",
    parse_mode="Markdown", reply_markup=get_main_inline_keyboard_2())


@router.message(Command("product"))
async def get_product_cmd(message: Message):
    parts = message.text.strip().split()

    if len(parts) != 2:
        await message.answer("Используйте к примеру: /product 1")
        return

    product_id = parts[1]
    if not product_id.isdigit():
        await message.answer("ID товара должно быть числом")
        return

    await message.answer(f"Ищу товар с id: {product_id}")

    try:
        product = await get_product(int(product_id))
    except Exception:
        await message.answer("Не удалось обратиться к серверу")
        return

    if product is None:
        await message.answer("Такого товара нет")
        return

    title = product.get("title", "Без названия")
    price = product.get("price", "-")
    desc = product.get("description", "No description")
    category = product.get("category", "No category")
    image = product.get("image")

    text = (
        f"<b>{title}</b>\n\n"
        f"Категория: <i>{category}</i>\n"
        f"Цена: <b>{price}</b>\n"
        f"{desc}"
    )

    photo = FSInputFile("no-image.png")
    await message.answer_photo(photo=photo, caption=text, parse_mode="HTML")

   
   
    #if image:
        #await message.answer_photo(photo=image, caption=text, parse_mode="HTML")
    #else:
        #await message.answer(text, parse_mode="HTML")


@router.message(Command("help"))
@router.message(F.text.lower() == "помощь")
async def help(message: Message):
    await message.answer(
        "<b>Команды:</b>\n/start - запустить бота\n<i>/help</i> - список команд\n/about - про нас\n/product ID чтобы найти товар\n/file - пользовательское соглашение\n/reg ваш возраст чтобы зарегистрироваться\n/users - пользователи в базе",
        parse_mode="HTML",
        reply_markup=get_main_reply_keyboard())



@router.message(Command("about"))
async def help_cmd(message: Message):
    await message.answer(f"Это команда про бота. Твое имя: {message.from_user.first_name}")


@router.message(F.document)
async def procces_photo(message: Message):
    document = message.document
    file_id = document.file_id

    file = await bot.get_file(file_id)
    file_path = file.file_path

    local_path = f"downloads/{document.file_name}"

    await bot.download_file(file_path=file_path, destination=local_path)

    await message.answer("Файл сохранен")


@router.message(Command("file"))
async def send_file(message: Message):
    file = FSInputFile("files/example.txt")

    await message.answer_document(file)


@router.message(Command("reg"))
@router.message(F.text.lower() == "зарегистрироваться")
async def reg(message: Message):
    parts = message.text.strip().split()

    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Введите команду верно к примеру /reg 22")
        return

    age = int(parts[1])

    if age < 1 or age > 100:
        await message.answer("Введите верный возраст")   
        return

    await add_user(message.from_user.full_name, int(parts[1]))

    await message.answer("_Все готово_", parse_mode="Markdown", reply_markup=get_main_reply_keyboard())


@router.message(Command("users"))
async def users(message: Message):
    users = await get_users()

    if not users:
        await message.answer("В базе нет пользователей")
        return

    text = "Пользователи в базе\n\n"
    for user_id, full_name, age in users:
        text += f"- {full_name} - <code>{age}</code>\n"

    await message.answer(text, parse_mode="HTML")

ADMIN_ID = 826642494

@router.message(Command("clear_users"))
async def clear_users_cmd(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("У вас нету прав на выполнения этой команды")
        return
    
    await clear_users()
    await message.answer("_Список с пользователями был отчищен_", parse_mode="Markdown")


@router.message(Command("myid"))
async def myid(message: Message):
    print(message.from_user.id)
    await message.answer(f"Ваш ID: {message.from_user.id}")
    