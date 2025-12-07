import asyncio
import sys
import logging
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

# Фикс для Windows
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    Message, CallbackQuery, FSInputFile,
    InlineKeyboardButton, InlineKeyboardMarkup,
    LabeledPrice, PreCheckoutQuery, InputMediaPhoto
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

# ============== КОНФИГУРАЦИЯ ==============
TOKEN = "8518915883:AAFyIA44hlCnkrphVTN7uBqnsG7zWTFBWs8"

# ЮKassa токен (от BotFather после подключения провайдера)
YUKASSA_TOKEN = "390540012:LIVE:83743"

# Админы (Telegram ID)
ADMINS = [785219206, 720773271]

# Базовая директория
BASE_DIR = Path(__file__).resolve().parent
FILES_DIR = BASE_DIR / "files"
DB_FILE = BASE_DIR / "users.json"

# FILE_ID файлов
GUIDE_FILE_ID = "BQACAgIAAxkBAANiaSv_cXbXKAwhCtmiIyVexd2jG9YAAhJ8AALKRGBJHrvdaDclSm02BA"
CHEATSHEET_FILE_ID = "BQACAgIAAxkBAANkaSv_0JIzZ0VMSScSDnB0oFpkr4AAAhp8AALKRGBJv2pENruxl7I2BA"
PRODUCT_FILE_ID = "BQACAgIAAxkBAAICB2kt0rzqvQpXCs4YQZ7PZGYE7uKyAAKYmAAC5vhwSROtzLW9rQoUNgQ"
PD_AGREEMENT_FILE_ID = "BQACAgIAAxkBAAIGZGk1nRKl4OAalOMSkFOE_st36tWsAAJbkgACC1CoST42zP49garzNgQ"

# FILE_ID содержания (6 картинок)
CONTENT_FILE_IDS = [
    "AgACAgIAAxkBAAO0aSwe_siNEFNQiAxn_GvGb10hSG8AAjYOaxvKRGBJAt0g1uM1tCwBAAMCAAN5AAM2BA",
    "AgACAgIAAxkBAAO2aSwfBN7HtNwaegUrFhtsEY5UV3YAAjcOaxvKRGBJ_napXXUXc6cBAAMCAAN5AAM2BA",
    "AgACAgIAAxkBAAO4aSwfCQgc7q_dGnJrWBKpWfWVJhQAAjgOaxvKRGBJVXrnhTgXvsMBAAMCAAN5AAM2BA",
    "AgACAgIAAxkBAAO6aSwfDYbrGjPC89NNAAHc71lSDwEZAAI5DmsbykRgSSI2d1gphVI4AQADAgADeQADNgQ",
    "AgACAgIAAxkBAAO8aSwfFNLaDv8GGB4DKKsEGKFWQTQAAjoOaxvKRGBJ7qKP2C3pgk0BAAMCAAN5AAM2BA",
    "AgACAgIAAxkBAAO-aSwfG0_b9HMae0vnEIqwgVtQwn8AAjwOaxvKRGBJjYroMfhC8wsBAAMCAAN5AAM2BA",
]

# FILE_ID примеров рецептов (8 картинок)
SAMPLE_RECIPE_IDS = [
    "AgACAgIAAxkBAAPkaSwjLWwbgoTjZBiHDbhZdd1xv2kAAlIOaxvKRGBJ2J-vYu7STWEBAAMCAAN5AAM2BA",
    "AgACAgIAAxkBAAP9aSwkp0eUM9izPHUNPFaZYyCYaikAAmAOaxvKRGBJ-zcOCU2fziABAAMCAAN5AAM2BA",
    "AgACAgIAAxkBAAP_aSwkrUeA5NjM3jfLUueh16BvM7cAAmEOaxvKRGBJt8YUSvyEePgBAAMCAAN5AAM2BA",
    "AgACAgIAAxkBAAIBAWksJLN8Cfj0n1nWFiosU9O50TBFAAJiDmsbykRgSZbgsmMHZ014AQADAgADeQADNgQ",
    "AgACAgIAAxkBAAIBA2ksJLgRZcd51CZ8bm38ZwYCk4IEAAJjDmsbykRgSYkh6bhJmv5xAQADAgADeQADNgQ",
    "AgACAgIAAxkBAAIBBWksJL2AVLR-C_3ENF89vQR1oqb8AAJkDmsbykRgSeNq92XG3h3UAQADAgADeQADNgQ",
    "AgACAgIAAxkBAAIBB2ksJMLehpBgTPKN5vMBr3Y8QNWbAAJnDmsbykRgSew5w3WwV1q5AQADAgADeQADNgQ",
    "AgACAgIAAxkBAAIBCWksJMfqIdhBHNNW4LBgwj6knM1wAAJoDmsbykRgST9gecPdGLDPAQADAgADeQADNgQ",
]

# Цена
PRICE = "999"
PRICE_AMOUNT = 99900  # в копейках! 999₽ = 99900

# Ссылки
INSTAGRAM = "@your_instagram"

# Таймеры (в секундах)
DELAY_MSG2 = 300  # 5 минут после гайда
DELAY_AUTO_CHEATSHEET = 300  # 5 минут после msg2 если не нажал кнопки
DELAY_MSG5_6 = 180  # 3 минуты после шпаргалки
DELAY_MSG7 = 43200  # 12 часов

# ============== ТЕКСТЫ ==============
TEXTS = {
    "msg1": (
        "Привет! 🎂 Рада, что вы хотите творить!\n\n"
        "Держите ваш гайд «Торт как искусство и бизнес» — "
        "он станет вашим надежным помощником. 👇\n\n"
        "Сохраните его, чтобы не потерять!"
    ),
    "msg2": "Как вам гайд? Нашли ли вы уже идею для своего следующего торта? 🎂",
    "msg3_yes": (
        "Это здорово! 🙌\n\n"
        "Чтобы воплотить идею идеально, вам пригодится моя шпаргалка по сочетаниям. "
        "Она убережёт от ошибок — например, нежного лавандового бисквита с тяжёлым кремом.\n\n"
        "Хотите получить?"
    ),
    "msg3_no": (
        "Самое сложное — это начать. Понимаю! 💫\n\n"
        "Чтобы вам было проще, дарю шпаргалку-помощник. "
        "В ней готовые сочетания бисквитов, кремов и начинок.\n\n"
        "Берите и творите без лишних раздумий!"
    ),
    "msg4": (
        "Вот она! Ваша карта вкусов! 👇\n\n"
        "Теперь вы можете быть уверены в сочетаниях.\n\n"
        "Но это лишь верхушка айсберга! Шпаргалка — как одна страница "
        "из большой поваренной книги. А что, если бы у вас была вся книга?"
    ),
    "msg5": (
        "Представьте, что вам больше НЕ НУЖНО:\n\n"
        "❌ Искать рецепты в интернете, проверяя каждый на «вшивость»\n"
        "❌ Гадать, почему бисквит не поднялся, а крем расслоился\n"
        "❌ Вручную пересчитывать граммовки для другой формы\n"
        "❌ Ограничивать себя 5-6 проверенными рецептами\n\n"
        "Вместо этого у вас есть мой «Конструктор Тортов» — "
        "ваша личная кондитерская библия на 82 страницах. 📖"
    ),
    "msg6": (
        "Что вы получите внутри:\n\n"
        "✅ 12 рецептов бисквитов (классика, шоколадные, морковный, лавандовый, медовые коржи)\n"
        "✅ 15+ рецептов кремов (от крем-чиза до бетонного ганаша)\n"
        "✅ 15 рецептов начинок (конфи, курды, карамель)\n"
        "✅ Формула пересчёта на любую форму — никакой математики!\n"
        "✅ Готовые сочетания + создавайте сотни своих\n\n"
        "Это не просто сборник рецептов. Это система, которая превращает "
        "испытания в удовольствие, а хобби — в искусство. ✨\n\n"
        f"🎁 Для подписчиков бота — специальная цена!\n"
        f"Всего {PRICE}₽ за пожизненный доступ.\n\n"
        "(Стоимость одного проваленного торта из-за плохого рецепта "
        "часто превышает эту сумму)"
    ),
    "msg7": (
        "Напоминаю о специальной цене на «Конструктор Тортов»! 🎂\n\n"
        "Не упустите шанс сделать свои торты стабильно идеальными!"
    ),
    "already_subscribed": (
        "Вы уже получали гайд! 😊\n\n"
        "Если хотите посмотреть «Конструктор Тортов» — нажмите кнопку ниже."
    ),
}


# ============== БАЗА ДАННЫХ (JSON) ==============
def load_users() -> dict:
    if DB_FILE.exists():
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_users(data: dict):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)


def get_user(user_id: int) -> dict:
    users = load_users()
    uid = str(user_id)
    if uid not in users:
        users[uid] = {
            "started": False,
            "got_guide": False,
            "got_cheatsheet": False,
            "got_offer": False,
            "got_reminder": False,
            "purchased": False,
            "created_at": datetime.now().isoformat()
        }
        save_users(users)
    return users[uid]


def update_user(user_id: int, **kwargs):
    users = load_users()
    uid = str(user_id)
    if uid in users:
        users[uid].update(kwargs)
        save_users(users)


def get_users_by_status(purchased: bool) -> list[int]:
    users = load_users()
    return [int(uid) for uid, data in users.items() if data.get("purchased") == purchased]


def get_all_users() -> list[int]:
    users = load_users()
    return [int(uid) for uid in users.keys()]


# ============== КЛАВИАТУРЫ ==============
def kb_agree():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Согласна / Согласен", callback_data="agree_mailing")]
    ])


def kb_msg2():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✨ Да, есть идеи!", callback_data="ideas_yes")],
        [InlineKeyboardButton(text="🤔 Пока нет, нужна помощь", callback_data="ideas_no")]
    ])


def kb_get_cheatsheet():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Получить шпаргалку", callback_data="get_cheatsheet")]
    ])


def kb_offer():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"💳 Купить сборник за {PRICE}₽", callback_data="buy_product")],
        [InlineKeyboardButton(text="👀 Посмотреть пример рецепта", callback_data="show_sample")],
        [InlineKeyboardButton(text="📑 Посмотреть содержание", callback_data="show_content")]
    ])


def kb_reminder():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎂 Выбрать свой вкус!", callback_data="buy_product")]
    ])


def kb_main():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📖 О сборнике", callback_data="about_product")],
        [InlineKeyboardButton(text=f"💳 Купить за {PRICE}₽", callback_data="buy_product")]
    ])


def kb_admin():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="📨 Рассылка покупателям", callback_data="admin_broadcast_purchased")],
        [InlineKeyboardButton(text="📨 Рассылка НЕ купившим", callback_data="admin_broadcast_not_purchased")],
        [InlineKeyboardButton(text="📨 Рассылка ВСЕМ", callback_data="admin_broadcast_all")],
        [InlineKeyboardButton(text="✅ Отметить оплату", callback_data="admin_mark_paid")]
    ])


def kb_cancel():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отмена", callback_data="admin_cancel")]
    ])


# ============== БОТ ==============
logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())
router = Router()


class UserStates(StatesGroup):
    broadcast_text = State()
    broadcast_image = State()
    mark_paid_user = State()


broadcast_data: dict = {}


# ============== ПЛАТЕЖИ ==============

async def send_invoice(chat_id: int):
    """Отправить инвойс для оплаты"""
    await bot.send_invoice(
        chat_id=chat_id,
        title="📖 Конструктор Тортов",
        description=(
            "Полный сборник рецептов на 82 страницы:\n\n"
            "• 12 рецептов бисквитов\n"
            "• 15+ рецептов кремов\n"
            "• 15 рецептов начинок\n"
            "• Формулы пересчёта на любую форму\n"
            "• Готовые сочетания вкусов\n\n"
            "Автор: @NayleAsanova1013\n"
            "Формат: PDF, пожизненный доступ"
        ),
        payload=f"product_{chat_id}_{datetime.now().timestamp()}",
        provider_token=YUKASSA_TOKEN,
        currency="RUB",
        prices=[LabeledPrice(label="Конструктор Тортов (PDF)", amount=PRICE_AMOUNT)],
        need_email=True,
        send_email_to_provider=True,
        start_parameter="buy",
        provider_data='{"receipt":{"items":[{"description":"Конструктор Тортов - сборник рецептов","quantity":"1.00","amount":{"value":"60.00","currency":"RUB"},"vat_code":1}]}}'
    )


@router.pre_checkout_query()
async def process_pre_checkout(pre_checkout: PreCheckoutQuery):
    """Подтверждение перед оплатой (обязательно!)"""
    await bot.answer_pre_checkout_query(pre_checkout.id, ok=True)


@router.message(F.successful_payment)
async def process_successful_payment(message: Message):
    """Обработка успешной оплаты"""
    user_id = message.from_user.id

    # Отмечаем оплату в базе
    update_user(user_id, purchased=True)

    # Отправляем сборник
    await message.answer(
        "🎉 Оплата прошла успешно! Спасибо за покупку!\n\n"
        "Вот ваш «Конструктор Тортов» — творите с удовольствием! 🎂\n\n"
        "Если возникнут вопросы — пишите, всегда рада помочь! 💬"
    )
    await message.answer_document(PRODUCT_FILE_ID)

    # Уведомление админам
    amount = message.successful_payment.total_amount // 100
    for admin_id in ADMINS:
        try:
            await bot.send_message(
                admin_id,
                f"💰 Новая оплата!\n\n"
                f"👤 {message.from_user.full_name}\n"
                f"🆔 {user_id}\n"
                f"💵 {amount}₽"
            )
        except Exception as e:
            logging.error(f"Failed to notify admin {admin_id}: {e}")


@router.callback_query(F.data == "buy_product")
async def cb_buy_product(callback: CallbackQuery):
    """Обработка нажатия кнопки покупки"""
    user_id = callback.from_user.id
    user = get_user(user_id)

    if user["purchased"]:
        await callback.answer("Вы уже купили сборник! Отправляю повторно...")
        await callback.message.answer("Вот ваш сборник! 🎂")
        await callback.message.answer_document(PRODUCT_FILE_ID)
        return

    await callback.answer()
    await send_invoice(user_id)


# ============== АДМИН-ПАНЕЛЬ ==============

def is_admin(user_id: int) -> bool:
    return user_id in ADMINS


@router.message(Command("admin"))
async def cmd_admin(message: Message):
    if not is_admin(message.from_user.id):
        return

    users = load_users()
    purchased = len([u for u in users.values() if u.get("purchased")])
    total = len(users)

    await message.answer(
        f"🔐 **Админ-панель**\n\n"
        f"👥 Всего пользователей: {total}\n"
        f"💰 Купили: {purchased}\n"
        f"🎯 Не купили: {total - purchased}",
        reply_markup=kb_admin(),
        parse_mode="Markdown"
    )


@router.callback_query(F.data == "admin_stats")
async def cb_admin_stats(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return

    users = load_users()
    total = len(users)
    purchased = len([u for u in users.values() if u.get("purchased")])
    got_guide = len([u for u in users.values() if u.get("got_guide")])
    got_cheatsheet = len([u for u in users.values() if u.get("got_cheatsheet")])

    await callback.answer()
    await callback.message.answer(
        f"📊 **Статистика**\n\n"
        f"👥 Всего: {total}\n"
        f"📥 Получили гайд: {got_guide}\n"
        f"📋 Получили шпаргалку: {got_cheatsheet}\n"
        f"💰 Купили: {purchased}\n"
        f"🎯 Не купили: {total - purchased}",
        parse_mode="Markdown"
    )


@router.callback_query(F.data.startswith("admin_broadcast_"))
async def cb_admin_broadcast(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return

    target = callback.data.replace("admin_broadcast_", "")
    broadcast_data[callback.from_user.id] = {"target": target}

    target_text = {
        "purchased": "покупателям",
        "not_purchased": "НЕ купившим",
        "all": "ВСЕМ"
    }

    await callback.answer()
    await callback.message.answer(
        f"📨 Рассылка {target_text[target]}\n\n"
        "Отправь текст сообщения для рассылки:",
        reply_markup=kb_cancel()
    )
    await state.set_state(UserStates.broadcast_text)


@router.message(UserStates.broadcast_text)
async def process_broadcast_text(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    broadcast_data[message.from_user.id]["text"] = message.text

    await message.answer(
        "Теперь отправь картинку для рассылки.\n\n"
        "Или нажми /skip чтобы отправить без картинки.",
        reply_markup=kb_cancel()
    )
    await state.set_state(UserStates.broadcast_image)


@router.message(Command("skip"), UserStates.broadcast_image)
async def skip_broadcast_image(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await do_broadcast(message, state, image_id=None)


@router.message(UserStates.broadcast_image, F.photo)
async def process_broadcast_image(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    image_id = message.photo[-1].file_id
    await do_broadcast(message, state, image_id=image_id)


async def do_broadcast(message: Message, state: FSMContext, image_id: Optional[str]):
    admin_id = message.from_user.id
    data = broadcast_data.get(admin_id, {})
    text = data.get("text", "")
    target = data.get("target", "all")

    if target == "purchased":
        users = get_users_by_status(purchased=True)
    elif target == "not_purchased":
        users = get_users_by_status(purchased=False)
    else:
        users = get_all_users()

    await message.answer(f"⏳ Начинаю рассылку {len(users)} пользователям...")

    success = 0
    failed = 0

    for user_id in users:
        try:
            if image_id:
                await bot.send_photo(user_id, image_id, caption=text)
            else:
                await bot.send_message(user_id, text)
            success += 1
            await asyncio.sleep(0.05)
        except Exception as e:
            logging.error(f"Broadcast to {user_id} failed: {e}")
            failed += 1

    await message.answer(
        f"✅ Рассылка завершена!\n\n"
        f"📨 Отправлено: {success}\n"
        f"❌ Ошибок: {failed}"
    )

    broadcast_data.pop(admin_id, None)
    await state.clear()


@router.callback_query(F.data == "admin_mark_paid")
async def cb_admin_mark_paid(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return

    await callback.answer()
    await callback.message.answer(
        "Отправь user_id пользователя, которому нужно отметить оплату:\n\n"
        "(Можно переслать любое сообщение от пользователя)",
        reply_markup=kb_cancel()
    )
    await state.set_state(UserStates.mark_paid_user)


@router.message(UserStates.mark_paid_user)
async def process_mark_paid(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return

    if message.forward_from:
        user_id = message.forward_from.id
    else:
        try:
            user_id = int(message.text.strip())
        except ValueError:
            await message.answer("❌ Неверный формат. Отправь число (user_id).")
            return

    update_user(user_id, purchased=True)
    await message.answer(f"✅ Пользователь {user_id} отмечен как оплативший!")
    await state.clear()


@router.callback_query(F.data == "admin_cancel")
async def cb_admin_cancel(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return

    broadcast_data.pop(callback.from_user.id, None)
    await state.clear()
    await callback.answer("Отменено")
    await callback.message.answer("❌ Действие отменено.", reply_markup=kb_admin())


# ============== ОСНОВНЫЕ ХЕНДЛЕРЫ ==============

async def schedule_message(user_id: int, delay: int, message_key: str):
    await asyncio.sleep(delay)
    user = get_user(user_id)

    try:
        if message_key == "msg2" and user["got_guide"] and not user["got_cheatsheet"]:
            await bot.send_message(user_id, TEXTS["msg2"], reply_markup=kb_msg2())
            # Запускаем таймер на автоматическую отправку шпаргалки
            asyncio.create_task(schedule_message(user_id, DELAY_AUTO_CHEATSHEET, "auto_cheatsheet"))

        elif message_key == "auto_cheatsheet" and not user["got_cheatsheet"]:
            # Автоматически отправляем шпаргалку если пользователь не нажал кнопки
            update_user(user_id, got_cheatsheet=True)
            await bot.send_message(user_id, TEXTS["msg4"])
            await bot.send_document(user_id, CHEATSHEET_FILE_ID)
            asyncio.create_task(schedule_message(user_id, DELAY_MSG5_6, "msg5_6"))

        elif message_key == "msg5_6" and user["got_cheatsheet"] and not user["got_offer"]:
            update_user(user_id, got_offer=True)
            await bot.send_message(user_id, TEXTS["msg5"])
            await asyncio.sleep(1)  # небольшая пауза между сообщениями
            await bot.send_message(user_id, TEXTS["msg6"], reply_markup=kb_offer())
            asyncio.create_task(schedule_message(user_id, DELAY_MSG7, "msg7"))

        elif message_key == "msg7" and user["got_offer"] and not user["purchased"] and not user["got_reminder"]:
            update_user(user_id, got_reminder=True)
            await bot.send_message(user_id, TEXTS["msg7"], reply_markup=kb_reminder())
    except Exception as e:
        logging.error(f"Failed to send {message_key} to {user_id}: {e}")


@router.message(CommandStart())
async def cmd_start(message: Message):
    user_id = message.from_user.id

    # Сбрасываем пользователя — начинаем воронку заново
    users = load_users()
    users[str(user_id)] = {
        "started": True,
        "got_guide": False,
        "got_cheatsheet": False,
        "got_offer": False,
        "got_reminder": False,
        "purchased": False,
        "created_at": datetime.now().isoformat()
    }
    save_users(users)

    await message.answer(
        "Привет! 👋🎂\n\n"
        "Рада видеть тебя здесь! Я — бот-помощник для кондитеров.\n\n"
        "У меня для тебя есть бесплатный подарок — гайд «Торт как искусство и бизнес» 🎁\n\n"
        "Нажимая кнопку «Согласна/Согласен», ты подтверждаешь согласие на получение полезных материалов, рассылки и обработку персональных данных ✉️",
        reply_markup=kb_agree()
    )
    await message.answer_document(
        PD_AGREEMENT_FILE_ID,
        caption="📋 Согласие на обработку персональных данных"
    )


@router.callback_query(F.data == "agree_mailing")
async def cb_agree_mailing(callback: CallbackQuery):
    user_id = callback.from_user.id
    user = get_user(user_id)

    await callback.answer()

    if user["got_guide"]:
        await callback.message.answer(TEXTS["already_subscribed"], reply_markup=kb_main())
        return

    update_user(user_id, got_guide=True)
    await callback.message.answer(TEXTS["msg1"])
    await callback.message.answer_document(GUIDE_FILE_ID)
    asyncio.create_task(schedule_message(user_id, DELAY_MSG2, "msg2"))


@router.callback_query(F.data == "ideas_yes")
async def cb_ideas_yes(callback: CallbackQuery):
    user_id = callback.from_user.id
    user = get_user(user_id)

    await callback.answer()

    if user["got_cheatsheet"]:
        return

    await callback.message.answer(TEXTS["msg3_yes"], reply_markup=kb_get_cheatsheet())


@router.callback_query(F.data == "ideas_no")
async def cb_ideas_no(callback: CallbackQuery):
    user_id = callback.from_user.id
    user = get_user(user_id)

    await callback.answer()

    if user["got_cheatsheet"]:
        return

    await callback.message.answer(TEXTS["msg3_no"], reply_markup=kb_get_cheatsheet())


@router.callback_query(F.data == "get_cheatsheet")
async def cb_get_cheatsheet(callback: CallbackQuery):
    user_id = callback.from_user.id
    user = get_user(user_id)

    await callback.answer()

    if user["got_cheatsheet"]:
        await callback.message.answer("Вы уже получали шпаргалку! 😊", reply_markup=kb_main())
        return

    update_user(user_id, got_cheatsheet=True)
    await callback.message.answer(TEXTS["msg4"])
    await callback.message.answer_document(CHEATSHEET_FILE_ID)
    asyncio.create_task(schedule_message(user_id, DELAY_MSG5_6, "msg5_6"))


@router.callback_query(F.data == "show_sample")
async def cb_show_sample(callback: CallbackQuery):
    """Показать примеры рецептов — альбом из 8 картинок"""
    await callback.answer()

    media = [InputMediaPhoto(media=file_id) for file_id in SAMPLE_RECIPE_IDS]

    await callback.message.answer(
        "👀 Загляните одним глазком в сборник!\n\n"
        "Вот лишь малая часть того, что ждёт вас внутри... ✨"
    )
    await callback.message.answer_media_group(media)
    await callback.message.answer(
        "🎂 82 страницы проверенных рецептов\n"
        "🍰 Секреты идеальных бисквитов и кремов\n"
        "💫 Формулы пересчёта на любую форму\n"
        "❤️ Любовь к выпечке в каждой строчке\n\n"
        "Готовы открыть для себя мир идеальных тортов? 🌟",
        reply_markup=kb_offer()
    )


@router.callback_query(F.data == "show_content")
async def cb_show_content(callback: CallbackQuery):
    """Показать содержание — альбом из 6 картинок (мгновенно)"""
    await callback.answer()

    media = [InputMediaPhoto(media=file_id) for file_id in CONTENT_FILE_IDS]

    await callback.message.answer(
        "📋 А вот и полное содержание сборника!\n\n"
        "Смотрите, сколько всего вас ждёт... 🤩"
    )
    await callback.message.answer_media_group(media)
    await callback.message.answer(
        "🔥 Всё это — ваш путь к идеальным тортам!\n\n"
        "✅ Бисквиты, которые всегда получаются\n"
        "✅ Кремы на любой вкус и случай\n"
        "✅ Начинки, от которых все в восторге\n"
        "✅ Пошаговые инструкции без воды\n\n"
        "Каждый рецепт проверен сотни раз! 💯",
        reply_markup=kb_offer()
    )


@router.callback_query(F.data == "about_product")
async def cb_about_product(callback: CallbackQuery):
    await callback.answer()
    await callback.message.answer(TEXTS["msg6"], reply_markup=kb_offer())


@router.message()
async def fallback(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state:
        return

    user = get_user(message.from_user.id)

    if not user["got_guide"]:
        await message.answer(
            "Нажми кнопку «Согласна/Согласен» выше, чтобы получить бесплатный гайд! 🎂"
        )
    else:
        await message.answer(
            "Не совсем понял вас 🤔\n\nВыберите действие:",
            reply_markup=kb_main()
        )


dp.include_router(router)


async def main():
    logging.info("Bot starting...")
    logging.info(f"Admins: {ADMINS}")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
