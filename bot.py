import os
import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
import anthropic

# Настройки
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "8336819039:AAFfT9FTfu_i1FmvNvWC05Q_9nrUVfsvBhY")
CLAUDE_API_KEY = os.environ.get("CLAUDE_API_KEY", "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")

# Логирование
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Клиент Claude
claude = anthropic.Anthropic(api_key=CLAUDE_API_KEY)

# Хранилище истории чатов (в памяти)
chat_histories = {}

SYSTEM_PROMPT = """Ты дружелюбный и разговорчивый ИИ-ассистент. 
Отвечай на русском языке, если пользователь пишет на русском.
Будь естественным, живым и интересным собеседником.
Можешь шутить, задавать вопросы в ответ, поддерживать беседу."""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_histories[user_id] = []
    await update.message.reply_text(
        "Привет! 👋 Я разговорный ИИ на базе Claude.\n"
        "Напиши мне что-нибудь, и мы поболтаем!\n\n"
        "Команды:\n/start — начать заново\n/clear — очистить историю"
    )

async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_histories[user_id] = []
    await update.message.reply_text("История очищена! Начнём с чистого листа 🧹")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_text = update.message.text

    # Инициализируем историю если нет
    if user_id not in chat_histories:
        chat_histories[user_id] = []

    # Добавляем сообщение пользователя в историю
    chat_histories[user_id].append({
        "role": "user",
        "content": user_text
    })

    # Ограничиваем историю последними 20 сообщениями
    if len(chat_histories[user_id]) > 20:
        chat_histories[user_id] = chat_histories[user_id][-20:]

    # Показываем "печатает..."
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action="typing"
    )

    try:
        # Запрос к Claude
        response = claude.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=chat_histories[user_id]
        )

        reply = response.content[0].text

        # Добавляем ответ ассистента в историю
        chat_histories[user_id].append({
            "role": "assistant",
            "content": reply
        })

        await update.message.reply_text(reply)

    except Exception as e:
        logger.error(f"Ошибка Claude API: {e}")
        await update.message.reply_text(
            "Упс, что-то пошло не так 😅 Попробуй ещё раз!"
        )

def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("clear", clear))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Бот запущен!")
    app.run_polling()

if __name__ == "__main__":
    main()
