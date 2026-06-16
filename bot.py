import asyncio
import aiohttp
import time
from datetime import datetime
from config import Config
from logger import logger

# ===== TELEGRAM =====
async def send_to_telegram(text, photo_url=None):
    """Отправка сообщения в Telegram канал"""
    try:
        bot_token = Config.TELEGRAM_TOKEN
        chat_id = Config.TELEGRAM_CHANNEL_ID
        
        if photo_url:
            url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
            payload = {
                "chat_id": chat_id,
                "photo": photo_url,
                "caption": text
            }
        else:
            url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
            payload = {
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML"
            }
        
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

# ===== VK =====
async def send_to_vk(text, photo_url=None):
    """Отправка сообщения в VK группу/канал"""
    try:
        token = Config.VK_TOKEN
        group_id = Config.VK_GROUP_ID
        
        # Базовый URL для VK API
        base_url = "https://api.vk.com/method/"
        
        if photo_url:
            # Сначала загружаем фото на сервер VK
            upload_url = f"{base_url}photos.getWallUploadServer?group_id={group_id}&access_token={token}&v=5.131"
            async with aiohttp.ClientSession() as session:
                async with session.get(upload_url) as resp:
                    data = await resp.json()
                    upload_server = data['response']['upload_url']
                
                # Скачиваем фото по URL и загружаем на сервер VK
                async with session.get(photo_url) as img_resp:
                    img_data = await img_resp.read()
                    files = {'photo': img_data}
                    async with session.post(upload_server, files=files) as upload_resp:
                        upload_result = await upload_resp.json()
                        
                        # Сохраняем фото на стену
                        save_url = f"{base_url}photos.saveWallPhoto?group_id={group_id}&access_token={token}&v=5.131"
                        async with session.post(save_url, json=upload_result) as save_resp:
                            save_data = await save_resp.json()
                            photo_owner = save_data['response'][0]['owner_id']
                            photo_id = save_data['response'][0]['id']
                            attachment = f"photo{photo_owner}_{photo_id}"
            
            # Отправляем пост с фото
            post_url = f"{base_url}wall.post?owner_id=-{group_id}&message={text}&attachments={attachment}&from_group=1&access_token={token}&v=5.131"
        else:
            # Отправляем текстовый пост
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

# ===== MAX (российский мессенджер) =====
async def send_to_max(text, photo_url=None):
    """Отправка сообщения в MAX канал"""
    try:
        token = Config.MAX_TOKEN
        channel_id = Config.MAX_CHANNEL_ID
        
        # API MAX (согласно документации)
        url = "https://platform-api.max.ru/messages"
        
        headers = {
            "Authorization": token,  # Без Bearer!
            "Content-Type": "application/json"
        }
        
        payload = {
            "chat_id": channel_id,
            "text": text
        }
        
        # Если есть фото, добавляем в attachment (если API поддерживает)
        if photo_url:
            payload["attachments"] = [
                {
                    "type": "photo",
                    "url": photo_url
                }
            ]
        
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

# ===== ОСНОВНАЯ ФУНКЦИЯ =====
async def send_to_all_channels(message, photo_url=None):
    """Отправка сообщения во все каналы одновременно"""
    logger.info(f"📤 Начинаем рассылку: {message[:50]}...")
    
    # Запускаем все отправки параллельно
    tasks = [
        send_to_telegram(message, photo_url),
        send_to_vk(message, photo_url),
        send_to_max(message, photo_url)
    ]
    
    results = await asyncio.gather(*tasks)
    
    success_count = sum(results)
    total = len(results)
    
    logger.info(f"📊 Рассылка завершена: {success_count}/{total} успешно")
    return results

# ===== ТЕСТОВАЯ РАССЫЛКА =====
async def main():
    """Главная функция для автоматической рассылки"""
    try:
        # Проверяем конфигурацию
        Config.validate()
        
        # Формируем сообщение
        current_time = datetime.now().strftime("%d.%m.%Y %H:%M")
        message = f"🔄 Автоматическое обновление\n\nВремя: {current_time}\nСтатус: ✅ Все системы работают"
        
        # Можно добавить фото (опционально)
        # photo_url = "https://example.com/image.jpg"
        photo_url = None
        
        # Отправляем
        await send_to_all_channels(message, photo_url)
        
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        raise

# ===== ЗАПУСК =====
if __name__ == "__main__":
    asyncio.run(main())
