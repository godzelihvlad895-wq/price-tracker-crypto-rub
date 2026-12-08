import sys
import time
import logging
from datetime import datetime

# ============================================
# АВТОУСТАНОВКА БИБЛИОТЕК
# ============================================

try:
    import requests
    print("✅ requests уже установлен")
except ImportError:
    print("⚠️ requests не найден, пытаюсь установить...")
    try:
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "requests"])
        import requests
        print("✅ requests успешно установлен!")
    except Exception as e:
        print(f"❌ Не удалось установить requests: {e}")
        print("Установи вручную через меню Pip в приложении")
        sys.exit(1)

# ============================================
# НАСТРОЙКА ЛОГОВ
# ============================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler("price_tracker.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)

# ============================================
# НАСТРОЙКИ БОТА (МЕНЯЙ ПОД СЕБЯ)
# ============================================

BOT_TOKEN = "YOURBOTTOKEN"
CHANNEL_ID = "-100CHANNELTOKEN"

COINS = {
    "bitcoin": "BTC",
    "ethereum": "ETH",
    "solana": "SOL",
    "the-open-network": "TON",
    "binancecoin": "BNB",
    "ripple": "XRP"
}

UPDATE_INTERVAL = 1800  # 30 минут в секундах

# ============================================
# ОСНОВНОЙ КОД
# ============================================

def get_prices_and_history():
    """Получает цены и историю с CoinGecko"""
    logging.info("📡 Запрашиваю цены и графики с CoinGecko...")
    
    coin_ids = ",".join(COINS.keys())
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": "usd",
        "ids": coin_ids,
        "sparkline": "true",
        "order": "market_cap_desc"
    }
    
    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        prices = {}
        for coin_data in data:
            coin_id = coin_data['id']
            if coin_id in COINS:
                sparkline_7d = coin_data.get('sparkline_in_7d', {}).get('price', [])
                last_24h = sparkline_7d[-24:] if len(sparkline_7d) >= 24 else sparkline_7d
                
                prices[coin_id] = {
                    "price": coin_data["current_price"],
                    "change_24h": coin_data.get("price_change_percentage_24h", 0),
                    "history": last_24h
                }
        
        logging.info(f"✅ Получил данные для {len(prices)} монет")
        return prices
    except Exception as e:
        logging.error(f"❌ Ошибка CoinGecko: {e}")
        return None

def make_sparkline(prices_list):
    """Рисует текстовый график"""
    if not prices_list:
        return "Нет данных"
    
    BLOCKS = "▁▂▃▄▅▆▇█"
    min_p = min(prices_list)
    max_p = max(prices_list)
    
    if max_p == min_p:
        return "▁" * len(prices_list)
    
    sparkline = ""
    for p in prices_list:
        idx = int((p - min_p) / (max_p - min_p) * 7)
        sparkline += BLOCKS[idx]
        
    return sparkline

def format_message(prices):
    """Форматирует сообщение с графиками"""
    now = datetime.now().strftime('%d.%m.%Y %H:%M')
    
    message = f"💰 <b>КРИПТО ПРАЙС</b>\n"
    message += f"📅 {now}\n\n"
    
    for coin_id, data in prices.items():
        symbol = COINS[coin_id]
        price = data["price"]
        change = data["change_24h"]
        history = data["history"]
        
        trend = "🟢" if change >= 0 else "🔴"
        arrow = "↑" if change >= 0 else "↓"
        
        if price >= 1000:
            price_str = f"${price:,.0f}"
        elif price >= 1:
            price_str = f"${price:,.2f}"
        else:
            price_str = f"${price:,.4f}"
            
        min_price = min(history)
        max_price = max(history)
        if min_price >= 1000:
            min_str, max_str = f"${min_price:,.0f}", f"${max_price:,.0f}"
        elif min_price >= 1:
            min_str, max_str = f"${min_price:,.2f}", f"${max_price:,.2f}"
        else:
            min_str, max_str = f"${min_price:,.4f}", f"${max_price:,.4f}"
        
        graph = make_sparkline(history)
        
        message += f"{trend} <b>{symbol}</b>: {price_str} ({arrow} {change:+.2f}%)\n"
        message += f"   <code>{graph}</code>\n"
        message += f"   <i>Мин: {min_str} | Макс: {max_str}</i>\n\n"
    
    message += f"📊 <i>График за последние 24 часа | Данные: CoinGecko</i>"
    
    return message

def send_to_telegram(message, retries=3):
    """Отправляет сообщение в Telegram"""
    logging.info("📤 Отправляю в Telegram...")
    
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHANNEL_ID,
        "text": message,
        "parse_mode": "HTML"
    }
    
    for attempt in range(1, retries + 1):
        logging.info(f"   Попытка {attempt}/{retries}...")
        try:
            response = requests.post(url, json=payload, timeout=60)
            response.raise_for_status()
            result = response.json()
            
            if result.get("ok"):
                logging.info("✅ Отправлено в канал!")
                return True
            else:
                logging.error(f"❌ Telegram ошибка: {result}")
                return False
        except requests.exceptions.Timeout:
            logging.warning(f"⏱ Таймаут (попытка {attempt})")
            if attempt < retries:
                time.sleep(10)
            else:
                logging.error("❌ Не удалось отправить после всех попыток")
                return False
        except Exception as e:
            logging.error(f"❌ Ошибка отправки: {e}")
            return False
    
    return False

def main():
    logging.info("=" * 50)
    logging.info("🚀 КРИПТО-ПРАЙС БОТ С ГРАФИКАМИ ЗАПУЩЕН!")
    logging.info("=" * 50)
    
    if BOT_TOKEN == "ВСТАВЬ_СЮДА_ТОКЕН_ОТ_BOTFATHER":
        logging.error("⚠️ Вставь свой токен бота!")
        return
    
    if CHANNEL_ID == "-100ВСТАВЬ_СЮДА_ID_КАНАЛА":
        logging.error("⚠️ Вставь ID канала!")
        return
    
    logging.info(f"📋 Монеты: {', '.join(COINS.values())}")
    logging.info(f"⏱ Интервал: {UPDATE_INTERVAL // 60} минут")
    logging.info("=" * 50)
    
    # Первый запуск
    prices = get_prices_and_history()
    if prices:
        message = format_message(prices)
        send_to_telegram(message)
    else:
        logging.error("❌ Не удалось получить данные при первом запуске")
        return
    
    # Основной цикл
    logging.info(f"\n⏳ Следующее обновление через {UPDATE_INTERVAL // 60} минут...\n")
    
    while True:
        try:
            time.sleep(UPDATE_INTERVAL)
            logging.info("🔄 Новая проверка:")
            
            prices = get_prices_and_history()
            if prices:
                message = format_message(prices)
                send_to_telegram(message)
            
            logging.info(f"\n⏳ Следующее обновление через {UPDATE_INTERVAL // 60} минут...\n")
            
        except KeyboardInterrupt:
            logging.info("\n👋 Бот остановлен пользователем")
            break
        except Exception as e:
            logging.error(f"❌ Критическая ошибка в цикле: {e}")

if __name__ == "__main__":
    main()
