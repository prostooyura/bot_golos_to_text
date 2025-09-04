import asyncio
import os
import tempfile
import json
import wave
import subprocess
from vosk import Model, KaldiRecognizer  # Vosk — библиотека для распознавания речи
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

# ------------------- Настройки бота -------------------
TELEGRAM_TOKEN = "8462038810:AAFLWBeqtWBb7oFQSGw1XujJcXpCBj3ZPCg"

bot = Bot(token=TELEGRAM_TOKEN)       # Создаем объект бота
dp = Dispatcher()                     # Создаем диспетчер для обработки сообщений

# Загружаем модель Vosk один раз при старте
# Укажи путь к распакованной модели
vosk_model = Model(r"D:\models\vosk-model-small-ru-0.22\vosk-model-small-ru-0.22")


# ------------------- Команда /start -------------------
@dp.message(Command("start"))
async def cmd_start(message: Message):
    """
    Обработчик команды /start.
    Отправляет пользователю приветственное сообщение с инструкцией.
    """
    await message.answer(
        "Привет 👋\n"
        "Я бот для расшифровки голосовых сообщений.\n"
        "Просто отправь мне voice 🎤, и я верну текстовую расшифровку."
    )


# ------------------- Обработка голосовых сообщений -------------------
@dp.message(F.voice)
async def transcribe_voice(message: Message):
    """
    Основная функция бота:
    1. Скачивает голосовое сообщение.
    2. Конвертирует его в WAV через ffmpeg.
    3. Распознает текст с помощью Vosk.
    4. Отвечает пользователю текстом или кнопкой.
    """

    # Получаем информацию о файле, который прислал пользователь
    file_info = await bot.get_file(message.voice.file_id)
    file_path = file_info.file_path

    # Создаем временный файл для скачивания .ogg
    with tempfile.NamedTemporaryFile(delete=False, suffix=".ogg") as tmp:
        ogg_path = tmp.name
    await bot.download_file(file_path, destination=ogg_path)  # Скачиваем файл

    # ------------------- Конвертация в WAV -------------------
    # ffmpeg конвертирует OGG (Opus) в WAV 16kHz, 1 канал, PCM16
    # это формат, который понимает Vosk
    wav_path = ogg_path + ".wav"
    subprocess.run([
        "ffmpeg", "-y", "-i", ogg_path,
        "-ar", "16000", "-ac", "1", "-f", "wav", wav_path
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # ------------------- Распознавание речи -------------------
    wf = wave.open(wav_path, "rb")  # Открываем WAV для чтения
    rec = KaldiRecognizer(vosk_model, wf.getframerate())  # Создаем распознаватель
    rec.SetWords(True)  # Включаем получение слов (не обязательно, но полезно)

    result_text = ""  # Переменная для текста распознанной речи
    while True:
        data = wf.readframes(4000)  # Читаем аудио блоками
        if len(data) == 0:
            break
        if rec.AcceptWaveform(data):  # Если блок принят, получаем промежуточный результат
            res = json.loads(rec.Result())
            result_text += " " + res.get("text", "")
    # Финальный результат после окончания аудио
    res = json.loads(rec.FinalResult())
    result_text += " " + res.get("text", "")

    wf.close()  # Закрываем WAV файл

    # ------------------- Логика ответа -------------------
    # Простейший пример "команд" голосом
    if result_text.strip() == "привет":
        await message.answer("Привет! Как дела?")
    elif result_text.strip() == "музыка":
        # Если пользователь сказал "музыка", отправляем кнопку для перехода на сайт
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="Открыть Яндекс Музыку", url="https://music.yandex.ru/")]
            ]
        )
        await message.answer("Нажми на кнопку, чтобы открыть сайт:", reply_markup=keyboard)
    # Если это любое другое сообщение, просто возвращаем расшифровку
    elif result_text.strip():
        await message.answer(f"📝 Расшифровка:\n{result_text.strip()}")
    else:
        # Если не удалось распознать речь
        await message.answer("Не удалось распознать речь 😔")

    # ------------------- Удаление временных файлов -------------------
    os.remove(ogg_path)
    os.remove(wav_path)


# ------------------- Запуск бота -------------------
async def main():
    try:
        print("Бот запущен...")
        await dp.start_polling(bot)  # Запуск бота на опрос
    except:
        print('Бот остановлен...')


if __name__ == "__main__":
    asyncio.run(main())
