#!/usr/bin/env python3
"""
Бот для моніторингу нерухомості в Дніпрі
Відстежує: OLX, DOM.RIA
Надсилає нові оголошення в Telegram
"""

import requests
from bs4 import BeautifulSoup
import json
import time
import hashlib
import os
from datetime import datetime, timedelta

# Дата закінчення trial Railway (через 30 днів від сьогодні)
TRIAL_END_DATE = datetime(2026, 8, 27)  # 27 серпня 2026
TRIAL_WARNING_SENT_FILE = "trial_warning_sent.txt"

# ============ НАЛАШТУВАННЯ ============
TELEGRAM_TOKEN = "8922149830:AAGz1K4NO7LCd33WR-ywHbMYOZJQdhh-S4M"
CHAT_ID = "460586760"

# Інтервал перевірки (секунди)
CHECK_INTERVAL = 600  # 10 хвилин

# Файл для збереження вже відправлених оголошень
SEEN_ADS_FILE = "seen_ads.json"

# ============ URL-адреси для моніторингу ============
URLS = {
    # OLX - Оренда квартир Дніпро
    "OLX Оренда": "https://www.olx.ua/uk/nedvizhimost/kvartiry/dolgosrochnaya-arenda-kvartir/dnepropetrovsk/",
    # OLX - Продаж квартир Дніпро
    "OLX Продаж": "https://www.olx.ua/uk/nedvizhimost/kvartiry/prodazha-kvartir/dnepropetrovsk/",
    # DOM.RIA - Оренда Дніпро
    "DOM.RIA Оренда": "https://dom.ria.com/uk/arenda-kvartir/dnepr/",
    # DOM.RIA - Продаж Дніпро
    "DOM.RIA Продаж": "https://dom.ria.com/uk/prodazha-kvartir/dnepr/",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "uk-UA,uk;q=0.9,en-US;q=0.8,en;q=0.7",
}


def load_seen_ads():
    """Завантажити список вже переглянутих оголошень"""
    if os.path.exists(SEEN_ADS_FILE):
        with open(SEEN_ADS_FILE, "r") as f:
            return json.load(f)
    return []


def save_seen_ads(seen_ads):
    """Зберегти список переглянутих оголошень"""
    # Зберігаємо тільки останні 1000 записів
    with open(SEEN_ADS_FILE, "w") as f:
        json.dump(seen_ads[-1000:], f)


def get_ad_hash(title, price, url):
    """Створити унікальний хеш для оголошення"""
    text = f"{title}{price}{url}"
    return hashlib.md5(text.encode()).hexdigest()


def send_telegram_message(message):
    """Надіслати повідомлення в Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    data = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": False
    }
    try:
        response = requests.post(url, data=data, timeout=10)
        return response.status_code == 200
    except Exception as e:
        print(f"Помилка відправки в Telegram: {e}")
        return False


def parse_olx(url, source_name):
    """Парсити оголошення з OLX"""
    ads = []
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Шукаємо всі посилання на оголошення
        all_links = soup.find_all("a", href=True)
        
        for link_tag in all_links:
            try:
                href = link_tag.get("href", "")
                
                # Оголошення мають URL типу /d/uk/obyavlenie/... або /d/obyavlenie/...
                if "/d/" not in href or "obyavlenie" not in href.lower() and "оголошення" not in href.lower():
                    if "/d/uk/" not in href:
                        continue
                
                title = link_tag.get_text(strip=True)
                
                # Пропускаємо порожні або короткі заголовки
                if len(title) < 5 or len(title) > 200:
                    continue
                
                # Пропускаємо службові тексти
                skip_words = ["дивитись", "показати", "більше", "меню", "увійти"]
                if any(w in title.lower() for w in skip_words):
                    continue
                
                link = href if href.startswith("http") else "https://www.olx.ua" + href
                
                # Шукаємо ціну поруч
                price = "Ціна не вказана"
                parent = link_tag.find_parent()
                if parent:
                    price_tag = parent.find("p", {"data-testid": "ad-price"})
                    if price_tag:
                        price = price_tag.get_text(strip=True)
                    else:
                        # Шукаємо будь-який текст з "грн"
                        for p in parent.find_all(["p", "span"]):
                            text = p.get_text(strip=True)
                            if "грн" in text and len(text) < 30:
                                price = text
                                break
                
                ads.append({
                    "source": source_name,
                    "title": title,
                    "price": price,
                    "url": link
                })
                
                if len(ads) >= 15:
                    break
                    
            except Exception as e:
                continue
                
    except Exception as e:
        print(f"Помилка парсингу {source_name}: {e}")
    
    print(f"  {source_name}: знайдено {len(ads)} оголошень")
    return ads


def parse_domria(url, source_name):
    """Парсити оголошення з DOM.RIA"""
    ads = []
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Шукаємо всі посилання на оголошення
        all_links = soup.find_all("a", href=True)
        
        for link_tag in all_links:
            try:
                href = link_tag.get("href", "")
                
                # Оголошення DOM.RIA мають URL з /realty/ або /arenda-/ /prodazha-/
                if "/realty-" not in href and "/uk/" not in href:
                    continue
                
                # Має бути числовий ID в кінці
                if not any(c.isdigit() for c in href.split("/")[-1]):
                    continue
                
                title = link_tag.get_text(strip=True)
                
                # Пропускаємо порожні або короткі заголовки
                if len(title) < 10 or len(title) > 200:
                    continue
                
                # Пропускаємо службові тексти
                skip_words = ["дивитись", "показати", "фільтр", "пошук", "увійти", "реєстрація"]
                if any(w in title.lower() for w in skip_words):
                    continue
                
                link = href if href.startswith("http") else "https://dom.ria.com" + href
                
                # Шукаємо ціну
                price = "Ціна не вказана"
                parent = link_tag.find_parent()
                if parent:
                    for elem in parent.find_all(["b", "span", "div"]):
                        text = elem.get_text(strip=True)
                        if "грн" in text or "$" in text or "€" in text:
                            if len(text) < 40:
                                price = text
                                break
                
                ads.append({
                    "source": source_name,
                    "title": title[:150],
                    "price": price,
                    "url": link
                })
                
                if len(ads) >= 15:
                    break
                    
            except Exception as e:
                continue
                
    except Exception as e:
        print(f"Помилка парсингу {source_name}: {e}")
    
    print(f"  {source_name}: знайдено {len(ads)} оголошень")
    return ads


def format_message(ad):
    """Форматувати повідомлення для Telegram"""
    return f"""
🏠 <b>Нове оголошення!</b>

📍 <b>Джерело:</b> {ad['source']}
📝 <b>Назва:</b> {ad['title'][:100]}
💰 <b>Ціна:</b> {ad['price']}

🔗 <a href="{ad['url']}">Переглянути</a>
"""


def check_trial_expiry():
    """Перевірити чи наближається закінчення trial"""
    days_left = (TRIAL_END_DATE - datetime.now()).days
    
    if days_left <= 5 and days_left > 0:
        # Перевіряємо чи вже надсилали попередження
        if os.path.exists(TRIAL_WARNING_SENT_FILE):
            return
        
        message = f"""
⚠️ <b>Нагадування!</b>

Railway trial закінчується через <b>{days_left} днів</b> (27 серпня).

Після цього бот перестане працювати.

<b>Варіанти:</b>
1. Оплатити Railway — $5/міс
2. Перенести бота на безкоштовний сервіс

Напиши мені (Kiro) якщо потрібна допомога з переносом!
"""
        if send_telegram_message(message):
            with open(TRIAL_WARNING_SENT_FILE, "w") as f:
                f.write(str(datetime.now()))
    
    elif days_left <= 0:
        send_telegram_message("❌ <b>Railway trial закінчився!</b>\n\nБот скоро перестане працювати. Потрібно оплатити або перенести на інший сервіс.")


def check_new_ads():
    """Перевірити нові оголошення"""
    seen_ads = load_seen_ads()
    new_ads_count = 0
    
    all_ads = []
    
    # Парсимо OLX
    for name, url in URLS.items():
        if "OLX" in name:
            ads = parse_olx(url, name)
        else:
            ads = parse_domria(url, name)
        all_ads.extend(ads)
        time.sleep(2)  # Пауза між запитами
    
    # Перевіряємо на нові
    for ad in all_ads:
        ad_hash = get_ad_hash(ad["title"], ad["price"], ad["url"])
        
        if ad_hash not in seen_ads:
            seen_ads.append(ad_hash)
            message = format_message(ad)
            
            if send_telegram_message(message):
                new_ads_count += 1
                print(f"✅ Надіслано: {ad['title'][:50]}...")
            
            time.sleep(1)  # Пауза між повідомленнями
    
    save_seen_ads(seen_ads)
    return new_ads_count


def main():
    """Головна функція"""
    print("🏠 Бот моніторингу нерухомості запущено!")
    print(f"📍 Місто: Дніпро")
    print(f"⏰ Інтервал перевірки: {CHECK_INTERVAL // 60} хвилин")
    print("-" * 40)
    
    # Надсилаємо тестове повідомлення
    send_telegram_message("🤖 <b>Бот моніторингу нерухомості запущено!</b>\n\n📍 Місто: Дніпро\n🔍 Відстежую: OLX, DOM.RIA\n⏰ Перевірка кожні 10 хвилин")
    
    while True:
        try:
            # Перевірка trial
            check_trial_expiry()
            
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Перевірка нових оголошень...")
            new_count = check_new_ads()
            print(f"Знайдено нових оголошень: {new_count}")
            
        except Exception as e:
            print(f"Помилка: {e}")
        
        print(f"Наступна перевірка через {CHECK_INTERVAL // 60} хвилин...")
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
