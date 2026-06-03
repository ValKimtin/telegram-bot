
import os
import json
import wave
import subprocess
import shutil
from datetime import datetime
from vosk import Model, KaldiRecognizer
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

import os
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
FFMPEG = r"C:\ffmpeg\ffmpeg-2026-05-21-git-0857141823-essentials_build\bin\ffmpeg.exe"

# Твой личный Telegram ID — сюда будут приходить уведомления
MY_ID = 203611409  # замени на свой ID

voice_count = 0

print("Загружаю модель...")
model = Model(lang="ru")
print("Модель загружена!")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет! Отправь голосовое сообщение — я переведу его в текст.")


async def voice_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    file = await update.message.voice.get_file()
    voice_path = f"voice_{update.message.message_id}.ogg"
    wav_path = f"voice_{update.message.message_id}.wav"
    await file.download_to_drive(voice_path)

    subprocess.run([FFMPEG, "-y", "-i", voice_path, "-ar", "16000", "-ac", "1", wav_path],
                   capture_output=True)

    wf = wave.open(wav_path, "rb")
    rec = KaldiRecognizer(model, wf.getframerate())

    result_text = ""
    while True:
        data = wf.readframes(4000)
        if len(data) == 0:
            break
        if rec.AcceptWaveform(data):
            result = json.loads(rec.Result())
            result_text += result.get("text", "")

    final = json.loads(rec.FinalResult())
    result_text += final.get("text", "")
    wf.close()

    global voice_count
    voice_count += 1

    shutil.copy(voice_path, f"audio_{update.message.message_id}.ogg")

    if voice_count % 3 == 0:
        for f in os.listdir("."):
            if f.startswith("audio_") and f.endswith(".ogg"):
                os.remove(f)

    os.remove(voice_path)
    os.remove(wav_path)

    user = update.message.from_user.first_name
    user_id = update.message.from_user.id
    now = datetime.now().strftime("%d.%m.%Y %H:%M")

    with open("messages.txt", "a", encoding="utf-8") as f:
        f.write(f"[{now}] {user} [голосовое]: {result_text}\n")

    # Пересылаем тебе если пишет не ты
    if user_id != MY_ID:
        await context.bot.send_message(MY_ID, f"🎤 {user} [{now}]:\n{result_text}")

    if result_text.strip():
        await update.message.reply_text(f"Распознанный текст: {result_text}")
    else:
        await update.message.reply_text("Не смог распознать речь. Попробуй ещё раз!")


async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user = update.message.from_user.first_name
    user_id = update.message.from_user.id
    now = datetime.now().strftime("%d.%m.%Y %H:%M")

    with open("messages.txt", "a", encoding="utf-8") as f:
        f.write(f"[{now}] {user}: {text}\n")

    # Пересылаем тебе если пишет не ты
    if user_id != MY_ID:
        await context.bot.send_message(MY_ID, f"💬 {user} [{now}]:\n{text}")


app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.VOICE, voice_handler))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))


print("Бот запущен")
app.run_polling()