"""
Запусти один раз, отправь боту файлы — получишь file_id
"""
import asyncio
from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message

TOKEN = "8518915883:AAFyIA44hlCnkrphVTN7uBqnsG7zWTFBWs8"

bot = Bot(token=TOKEN)
dp = Dispatcher()
router = Router()

@router.message(F.document)
async def get_file_id(message: Message):
    file_id = message.document.file_id
    file_name = message.document.file_name
    await message.answer(f"📄 {file_name}\n\n`{file_id}`", parse_mode="Markdown")

@router.message(F.photo)
async def get_photo_id(message: Message):
    file_id = message.photo[-1].file_id  # максимальное качество
    await message.answer(f"🖼 photo\n\n`{file_id}`", parse_mode="Markdown")

dp.include_router(router)

if __name__ == "__main__":
    print("Отправь боту файлы — получишь file_id")
    asyncio.run(dp.start_polling(bot))