import asyncio
import aiohttp
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackContext
from config import Config
from logger import logger

# ===== ФУНКЦИИ ОТПРАВКИ В КАНАЛЫ =====

async def send_to_telegram(text, photo_url=None, video_url=None, document_url=None):
    """Отправка сообщения в Telegram канал"""
    try:
        bot_token = Config.TELEGRAM_TOKEN
        chat_id = Config.TELEGRAM_CHANNEL_ID
        
        if photo_url:
            url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
            payload = {"chat_id": chat_id, "photo": photo_url, "caption": text}
        elif video_url:
            url = f"https://api.telegram.org/bot{bot_token}/sendVideo"
            payload = {"chat_id": chat_id, "video": video_url, "caption": text}
        elif document_url:
            url = f"https://api.telegram.org/bot{bot_token}/sendDocument"
            payload = {"chat_id": chat_id, "document": document_url, "caption": text}
        else:
            url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
            payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as response:
                if response.status == 200:
                    logger.info("✅ Telegram: сообщение отправлено")
                    return True
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Telegram ошибка {response.status}: {error_text}")
                    return False
    except Exception as e:
        logger.error(f"❌ Telegram исключение: {e}")
        return False

async def send_to_vk(text, photo_url=None):
    """Отправка сообщения в VK группу/канал"""
    try:
        token = Config.VK_TOKEN
        group_id = Config.VK_GROUP_ID
        base_url = "https://api.vk.com/method/"
        
        if photo_url:
            # Загружаем фото на сервер VK
            upload_url = f"{base_url}photos.getWallUploadServer?group_id={group_id}&access_token={token}&v=5.131"
            async with aiohttp.ClientSession() as session:
                async with session.get(upload_url) as resp:
                    data = await resp.json()
                    upload_server = data['response']['upload_url']
                
                async with session.get(photo_url) as img_resp:
                    img_data = await img_resp.read()
                    files = {'photo': img_data}
                    async with session.post(upload_server, files=files) as upload_resp:
                        upload_result = await upload_resp.json()
                        
                        save_url = f"{base_url}photos.saveWallPhoto?group_id={group_id}&access_token={token}&v=5.131"
                        async with session.post(save_url, json=upload_result) as save_resp:
                            save_data = await save_resp.json()
                            photo_owner = save_data['response'][0]['owner_id']
                            photo_id = save_data['response'][0]['id']
                            attachment = f"photo{photo_owner}_{photo_id}"
            
            post_url = f"{base_url}wall.post?owner_id=-{group_id}&message={text}&attachments={attachment}&from_group=1&access_token={token}&v=5.131"
        else:
            post_url = f"{base_url}wall.post?owner_id=-{group_id}&message={text}&from_group=1&access_token={token}&v=5.131"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(post_url) as response:
                if response.status == 200:
                    logger.info("✅ VK: сообщение отправлено")
                    return True
                else:
                    error_text = await response.text()
                    logger.error(f"❌ VK ошибка {response.status}: {error_text}")
                    return False
    except Exception as e:
        logger.error(f"❌ VK исключение: {e}")
        return False

async def send_to_max(text, photo_url=None):
    """Отправка сообщения в MAX канал"""
    try:
        token = Config.MAX_TOKEN
        channel_id = Config.MAX_CHANNEL_ID
        
        url = "https://platform-api.max.ru/messages"
        headers = {"Authorization": token, "Content-Type": "application/json"}
        payload = {"chat_id": channel_id, "text": text}
        
        if photo_url:
            payload["attachments"] = [{"type": "photo", "url": photo_url}]
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=headers) as response:
                if response.status in [200, 201]:
                    logger.info("✅ MAX: сообщение отправлено")
                    return True
                else:
                    error_text = await response.text()
                    logger.error(f"❌ MAX ошибка {response.status}: {error_text}")
                    return False
    except Exception as e:
        logger.error(f"❌ MAX исключение: {e}")
        return False

# ===== ОСНОВНАЯ ФУНКЦИЯ ОТПРАВКИ =====

async def send_to_all_channels(text, photo_url=None, video_url=None, document_url=None):
    """Отправка сообщения во все каналы"""
    logger.info(f"📤 Начинаем рассылку: {text[:50]}...")
    
    tasks = [
        send_to_telegram(text, photo_url, video_url, document_url),
        send_to_vk(text, photo_url),
        send_to_max(text, photo_url)
    ]
    
    results = await asyncio.gather(*tasks)
    success_count = sum(results)
    total = len(results)
    
    logger.info(f"📊 Рассылка завершена: {success_count}/{total} успешно")
    return results

# ===== ОБРАБОТЧИКИ КОМАНД =====

async def start(update: Update, context: CallbackContext):
    """Команда /start"""
    await update.message.reply_text(
        "🤖 <b>Бот-рассыльщик запущен!</b>\n\n"
        "Просто отправьте мне сообщение, и оно будет разослано в:\n"
        "📱 Telegram канал\n"
        "📱 VK группу\n"
        "📱 MAX канал\n\n"
        "Поддерживаются:\n"
        "• Текст\n"
        "• Фото (отправьте как файл)\n"
        "• Видео (отправьте как файл)\n"
        "• Документы (отправьте как файл)\n\n"
        "<b>Команды:</b>\n"
        "/start - показать это сообщение\n"
        "/status - проверить статус подключений\n"
        "/channels - список каналов для рассылки",
        parse_mode="HTML"
    )

async def status(update: Update, context: CallbackContext):
    """Команда /status - проверка статуса"""
    status_text = "📊 <b>Статус подключений:</b>\n\n"
    
    # Проверяем Telegram
    if Config.TELEGRAM_TOKEN and Config.TELEGRAM_CHANNEL_ID:
        status_text += "✅ Telegram: подключен\n"
    else:
        status_text += "❌ Telegram: не настроен\n"
    
    # Проверяем VK
    if Config.VK_TOKEN and Config.VK_GROUP_ID:
        status_text += "✅ VK: подключен\n"
    else:
        status_text += "❌ VK: не настроен\n"
    
    # Проверяем MAX
    if Config.MAX_TOKEN and Config.MAX_CHANNEL_ID:
        status_text += "✅ MAX: подключен\n"
    else:
        status_text += "❌ MAX: не настроен\n"
    
    await update.message.reply_text(status_text, parse_mode="HTML")

async def channels(update: Update, context: CallbackContext):
    """Команда /channels - список каналов"""
    channels_text = "📢 <b>Каналы для рассылки:</b>\n\n"
    channels_text += f"📱 Telegram: {Config.TELEGRAM_CHANNEL_ID or 'не указан'}\n"
    channels_text += f"📱 VK: {Config.VK_GROUP_ID or 'не указан'}\n"
    channels_text += f"📱 MAX: {Config.MAX_CHANNEL_ID or 'не указан'}"
    
    await update.message.reply_text(channels_text, parse_mode="HTML")

async def handle_message(update: Update, context: CallbackContext):
    """Обработка всех входящих сообщений"""
    user = update.effective_user
    user_id = user.id
    username = user.username or user.first_name
    
    # Проверяем, разрешен ли этот пользователь (опционально)
    allowed_users = Config.ALLOWED_USERS.split(',') if Config.ALLOWED_USERS else []
    if allowed_users and str(user_id) not in allowed_users:
        await update.message.reply_text("⛔ У вас нет прав на использование этого бота.")
        logger.warning(f"⚠️ Неавторизованный пользователь: @{username} (ID: {user_id})")
        return
    
    # Получаем текст и медиа
    text = update.message.text or update.message.caption or "📎 Медиафайл"
    photo = None
    video = None
    document = None
    
    # Проверяем, есть ли фото
    if update.message.photo:
        photo = update.message.photo[-1].file_id
        # Получаем URL фото
        file = await context.bot.get_file(photo)
        photo = file.file_path
    
    # Проверяем видео
    elif update.message.video:
        video = update.message.video.file_id
        file = await context.bot.get_file(video)
        video = file.file_path
    
    # Проверяем документ
    elif update.message.document:
        document = update.message.document.file_id
        file = await context.bot.get_file(document)
        document = file.file_path
    
    # Отправляем подтверждение
    status_msg = await update.message.reply_text("⏳ Отправляю сообщение во все каналы...")
    
    # Отправляем во все каналы
    results = await send_to_all_channels(text, photo, video, document)
    
    # Отправляем результат
    success_count = sum(results)
    total = len(results)
    
    if success_count == total:
        await status_msg.edit_text(f"✅ Сообщение успешно отправлено во все {total} каналов!")
    else:
        await status_msg.edit_text(
            f"⚠️ Частичная отправка: {success_count}/{total} каналов\n"
            "Проверьте логи для подробностей."
        )
    
    logger.info(f"📨 Пользователь @{username} (ID: {user_id}) отправил: {text[:50]}...")

async def error_handler(update: Update, context: CallbackContext):
    """Обработчик ошибок"""
    logger.error(f"❌ Ошибка: {context.error}")
    if update and update.effective_message:
        await update.effective_message.reply_text(
            "❌ Произошла ошибка при обработке запроса. Проверьте логи."
        )

# ===== ЗАПУСК БОТА =====

def main():
    """Главная функция запуска бота"""
    try:
        # Проверяем конфигурацию
        Config.validate()
        
        # Создаем приложение
        application = Application.builder().token(Config.TELEGRAM_TOKEN).build()
        
        # Регистрируем команды
        application.add_handler(CommandHandler("start", start))
        application.add_handler(CommandHandler("status", status))
        application.add_handler(CommandHandler("channels", channels))
        
        # Регистрируем обработчик сообщений
        application.add_handler(MessageHandler(
            filters.TEXT | filters.PHOTO | filters.VIDEO | filters.Document.ALL,
            handle_message
        ))
        
        # Регистрируем обработчик ошибок
        application.add_error_handler(error_handler)
        
        # Запускаем бота
        logger.info("🚀 Бот запущен и слушает сообщения...")
        application.run_polling(allowed_updates=Update.ALL_TYPES)
        
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        raise

if __name__ == "__main__":
    main()
