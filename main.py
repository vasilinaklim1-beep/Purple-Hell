
import logging
import asyncio
import os

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes
)

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

logger = logging.getLogger(__name__)

TOKEN = "8967077595:AAEe4D3iL3xBwQ8ptKJh_Wc6I7jpmyBMLok"
OWNER_ID = 7751404486

user_messages: dict[int, str] = {}

# False — обычный режим
# True — анонимный режим
anon_mode = False


async def start(
    update: Update,
    _context: ContextTypes.DEFAULT_TYPE
) -> None:
    message = update.effective_message

    if message is None:
        return

    await message.reply_text(
        "Отправьте своё сообщение, и мы постараемся ответить в ближайшее время.\n\n"
        "Это полностью анонимно.\n\n"
        "<blockquote><i>Создано на платформе @AnonCreatorBot</i></blockquote>",
        parse_mode="HTML"
    )


async def anon(
    update: Update,
    _context: ContextTypes.DEFAULT_TYPE
) -> None:
    global anon_mode

    user = update.effective_user
    message = update.effective_message

    if user is None or message is None:
        return

    if user.id != OWNER_ID:
        return

    anon_mode = not anon_mode

    if anon_mode:
        await message.reply_text(
            "✅ Режим изменён!\n\n"
            "Текущий режим: АНОНИМНЫЙ\n"
            "Вам будут приходить только тексты сообщений."
        )
    else:
        await message.reply_text(
            "✅ Режим изменён!\n\n"
            "Текущий режим: ОБЫЧНЫЙ\n"
            "Вам будут приходить username, ID и текст сообщения."
        )


async def echo(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    try:
        message = update.effective_message
        user = update.effective_user

        if message is None or user is None:
            return

        message_text = message.text

        if not message_text:
            return

        username = user.username or "Без имени"
        user_id = user.id

        # Сохраняем сообщение пользователя
        user_messages[user_id] = message_text

        # Выбираем режим отправки владельцу
        if anon_mode:
            owner_message = message_text
        else:
            owner_message = (
                f"@{username} (ID: {user_id}): {message_text}"
            )

        # Отправляем сообщение владельцу
        await context.bot.send_message(
            chat_id=OWNER_ID,
            text=owner_message
        )

        # Подтверждение пользователю
        reply_message = await message.reply_text(
            "✅ Сообщение успешно отправлено"
        )

        await asyncio.sleep(2)

        await context.bot.delete_message(
            chat_id=reply_message.chat.id,
            message_id=reply_message.message_id
        )

    except Exception as e:
        logger.error(
            f"Ошибка в обработке сообщения: {e}",
            exc_info=True
        )


async def respond_to_user(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    user = update.effective_user
    message = update.effective_message

    if user is None or message is None:
        return

    if user.id != OWNER_ID:
        return

    args = context.args or []

    if len(args) < 2:
        await message.reply_text(
            "Используйте: /reply <user_id> <ваш ответ>"
        )
        return

    user_id_text = args[0]
    response_text = " ".join(args[1:])

    if not user_id_text.isdigit():
        await message.reply_text("ID должен состоять из цифр.")
        return

    user_id = int(user_id_text)

    if user_id in user_messages:
        await context.bot.send_message(
            chat_id=user_id,
            text=response_text
        )

        await message.reply_text("✅ Ответ отправлен!")
    else:
        await message.reply_text(
            "Пользователь не найден или не отправлял сообщений."
        )


def main() -> None:
    if not TOKEN:
        raise ValueError(
            "Не задан BOT_TOKEN! Установите переменную окружения."
        )

    application = (
        ApplicationBuilder()
        .token(TOKEN)
        .build()
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("anon", anon))
    application.add_handler(CommandHandler("reply", respond_to_user))

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            echo
        )
    )

    logger.info("Бот запущен!")

    application.run_polling()


if __name__ == "__main__":
    main()
