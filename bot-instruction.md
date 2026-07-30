# Інструкція: Створення Telegram бота для моніторингу

## Загальна схема

```
[Сайти для моніторингу] → [Python скрипт] → [Telegram Bot] → [Твій телефон]
                              ↑
                         [Railway.app]
                      (працює 24/7 безкоштовно)
```

---

## Крок 1: Створення Telegram бота

1. Відкрий **@BotFather** в Telegram
2. Напиши `/newbot`
3. Введи назву бота (наприклад: `Мій Моніторинг`)
4. Введи username (наприклад: `my_monitor_bot`) — має закінчуватись на `_bot`
5. **Збережи токен** — виглядає як: `1234567890:AAHxxxxxxxxxxxxxxxxxxxxx`

### Отримання Chat ID

1. Напиши боту `/start`
2. Відкрий **@userinfobot** в Telegram
3. Натисни Start — він покаже твій **Id** (наприклад: `460586760`)
4. **Збережи Chat ID**

---

## Крок 2: Створення Python скрипта

### Структура проекту (3 файли):

```
my-bot/
├── bot.py           # Основний код
├── requirements.txt # Залежності
└── Procfile         # Команда запуску
```

### Файл `requirements.txt`:
```
requests>=2.28.0
beautifulsoup4>=4.11.0
lxml>=4.9.0
```

### Файл `Procfile`:
```
worker: python bot.py
```

### Файл `bot.py` (шаблон):

```python
#!/usr/bin/env python3
"""
Бот для моніторингу [НАЗВА]
"""

import requests
from bs4 import BeautifulSoup
import json
import time
import hashlib
import os
from datetime import datetime

# ============ НАЛАШТУВАННЯ ============
TELEGRAM_TOKEN = "ТВІЙ_ТОКЕН_ВІД_BOTFATHER"
CHAT_ID = "ТВІЙ_CHAT_ID"

# Інтервал перевірки (секунди)
CHECK_INTERVAL = 600  # 10 хвилин

# Файл для збереження вже відправлених записів
SEEN_FILE = "seen_items.json"

# ============ URL для моніторингу ============
URLS = [
    {"name": "Джерело 1", "url": "https://example.com/page1"},
    {"name": "Джерело 2", "url": "https://example.com/page2"},
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Language": "uk-UA,uk;q=0.9",
}


def load_seen():
    """Завантажити список вже переглянутих записів"""
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r") as f:
            return json.load(f)
    return []


def save_seen(seen):
    """Зберегти список"""
    with open(SEEN_FILE, "w") as f:
        json.dump(seen[-1000:], f)


def get_hash(text):
    """Створити унікальний хеш"""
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
        print(f"Помилка: {e}")
        return False


def parse_site(url, source_name):
    """Парсити сайт — АДАПТУЙ ПІД СВІЙ САЙТ"""
    items = []
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(response.text, "html.parser")
        
        # ===== АДАПТУЙ ЦЮ ЧАСТИНУ =====
        # Знайди елементи на сторінці через Inspect Element в браузері
        
        listings = soup.find_all("div", class_="item-class")  # Заміни на реальний клас
        
        for item in listings[:10]:
            title = item.find("h2").get_text(strip=True)
            link = item.find("a").get("href")
            price = item.find("span", class_="price").get_text(strip=True)
            
            items.append({
                "source": source_name,
                "title": title,
                "price": price,
                "url": link
            })
        # ================================
        
    except Exception as e:
        print(f"Помилка парсингу {source_name}: {e}")
    
    return items


def format_message(item):
    """Форматувати повідомлення"""
    return f"""
🔔 <b>Нове!</b>

📋 <b>Назва:</b> {item['title']}
💰 <b>Ціна:</b> {item['price']}
🌐 <b>Джерело:</b> {item['source']}

🔗 <a href="{item['url']}">Переглянути</a>
"""


def check_new_items():
    """Перевірити нові записи"""
    seen = load_seen()
    new_count = 0
    
    all_items = []
    
    for source in URLS:
        items = parse_site(source["url"], source["name"])
        all_items.extend(items)
        time.sleep(2)
    
    for item in all_items:
        item_hash = get_hash(f"{item['title']}{item['url']}")
        
        if item_hash not in seen:
            seen.append(item_hash)
            message = format_message(item)
            
            if send_telegram_message(message):
                new_count += 1
                print(f"✅ Надіслано: {item['title'][:50]}...")
            
            time.sleep(1)
    
    save_seen(seen)
    return new_count


def main():
    """Головна функція"""
    print("🤖 Бот запущено!")
    print(f"⏰ Перевірка кожні {CHECK_INTERVAL // 60} хвилин")
    
    send_telegram_message("🤖 <b>Бот запущено!</b>")
    
    while True:
        try:
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Перевірка...")
            new_count = check_new_items()
            print(f"Знайдено нових: {new_count}")
        except Exception as e:
            print(f"Помилка: {e}")
        
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
```

---

## Крок 3: Завантаження на GitHub

1. Зайди на https://github.com/new
2. Repository name: `my-bot`
3. Вибери **Private** (приватний — щоб токен не світився!)
4. Натисни **Create repository**
5. Натисни **"uploading an existing file"**
6. Завантаж 3 файли: `bot.py`, `requirements.txt`, `Procfile`
7. Натисни **Commit changes**

---

## Крок 4: Деплой на Railway

1. Зайди на https://railway.app
2. Увійди через GitHub
3. Натисни **"+ New"** → **"Deploy from GitHub repo"**
4. Якщо не бачиш репозиторій — натисни **"Configure GitHub App"** → дозволь доступ
5. Вибери свій репозиторій `my-bot`
6. Railway автоматично:
   - Встановить залежності
   - Запустить бота

### Перевірка статусу:
- Статус **"Online"** = бот працює
- Вкладка **"Logs"** = логи роботи

---

## Корисні поради

### Як знайти CSS селектори для парсингу:

1. Відкрий сайт у Chrome
2. Натисни F12 (DevTools)
3. Натисни на іконку вибору елемента (стрілка)
4. Наведи на потрібний елемент
5. Побачиш HTML структуру — знайди class або id

### Налаштування інтервалу:

```python
CHECK_INTERVAL = 300   # 5 хвилин
CHECK_INTERVAL = 600   # 10 хвилин
CHECK_INTERVAL = 1800  # 30 хвилин
CHECK_INTERVAL = 3600  # 1 година
```

### Безпека токена:

Краще використовувати змінні середовища в Railway:
1. В Railway → Settings → Variables
2. Додай: `TELEGRAM_TOKEN` і `CHAT_ID`
3. В коді:
```python
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
```

---

## Ліміти Railway

- **Trial**: 30 днів або $5 безкоштовно
- **Потім**: $5/міс або перенести на інший сервіс

### Альтернативи:
- **Render.com** — безкоштовно (засинає через 15 хв)
- **Fly.io** — безкоштовно для малих проектів
- **PythonAnywhere** — безкоштовно 1 задача/день

---

## Приклади ботів

### Моніторинг OLX:
- URL: `https://www.olx.ua/uk/nedvizhimost/kvartiry/dnepropetrovsk/`
- Селектор: `div[data-cy="l-card"]`

### Моніторинг Work.ua:
- URL: `https://www.work.ua/jobs-kyiv/?search=python`
- Селектор: `div.card`

### Моніторинг DOM.RIA:
- URL: `https://dom.ria.com/uk/arenda-kvartir/dnepr/`
- Селектор: `section.ticket-clear`

---

## Команди для перевірки

### Локальний тест (перед деплоєм):
```bash
cd my-bot
pip install -r requirements.txt
python bot.py
```

### Зупинити бота в Railway:
- Settings → Danger Zone → Delete Service

---

## Чеклист

- [ ] Створено Telegram бота (@BotFather)
- [ ] Отримано токен і Chat ID
- [ ] Написано Python скрипт
- [ ] Створено requirements.txt
- [ ] Створено Procfile
- [ ] Завантажено на GitHub (Private!)
- [ ] Задеплоєно на Railway
- [ ] Перевірено статус "Online"
- [ ] Отримано тестове повідомлення в Telegram

---

## Контакти для допомоги

Якщо щось не працює — пиши, розберемось! 🤖
