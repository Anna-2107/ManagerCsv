#!/usr/bin/env python3
"""
HR Бот для пошуку лікарів-терапевтів
Використовує Jooble API (безкоштовний) для пошуку вакансій
Міста: Дніпро, Одеса, Київ
Надсилає нові вакансії в Telegram
"""

import requests
import json
import time
import hashlib
import os
import re
import random
from datetime import datetime, timedelta

# Дата закінчення trial Railway
TRIAL_END_DATE = datetime(2026, 8, 27)
TRIAL_WARNING_SENT_FILE = "trial_warning_sent.txt"

# ============ НАЛАШТУВАННЯ ============
TELEGRAM_TOKEN = "8891694611:AAEoVzUt0mEQOJDSkBZdprZ5Coj4REJLDTc"
CHAT_ID = "460586760"

# Jooble API ключ (безкоштовний)
JOOBLE_API_KEY = "179e8757-69ab-444b-bf1f-231b460f36a2"

# Інтервал перевірки (секунди)
CHECK_INTERVAL = 1800  # 30 хвилин

# Файл для збереження вже відправлених вакансій
SEEN_JOBS_FILE = "seen_jobs.json"

# ============ ПОШУКОВІ ЗАПИТИ ============
SEARCH_KEYWORDS = ["терапевт", "лікар терапевт", "врач терапевт", "сімейний лікар"]

# Міста для Jooble
CITIES_JOOBLE = ["Дніпро", "Одеса", "Київ"]

# ============ HEADERS для Work.ua (ротація) ============
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
]

def get_headers():
    """Отримати випадкові headers"""
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept-Language": "uk-UA,uk;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Cache-Control": "max-age=0",
        "Upgrade-Insecure-Requests": "1",
    }


def load_seen_jobs():
    """Завантажити список вже переглянутих вакансій"""
    if os.path.exists(SEEN_JOBS_FILE):
        with open(SEEN_JOBS_FILE, "r") as f:
            return json.load(f)
    return []


def save_seen_jobs(seen_jobs):
    """Зберегти список переглянутих вакансій"""
    with open(SEEN_JOBS_FILE, "w") as f:
        json.dump(seen_jobs[-2000:], f)


def get_job_hash(title, company, url):
    """Створити унікальний хеш для вакансії"""
    text = f"{title}{company}{url}"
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


def search_jooble(keyword, city):
    """Пошук вакансій через Jooble API (безкоштовний)"""
    jobs = []
    
    if not JOOBLE_API_KEY:
        print(f"  ⚠️ Jooble API ключ не налаштований")
        return jobs
    
    try:
        url = f"https://ua.jooble.org/api/{JOOBLE_API_KEY}"
        payload = {
            "keywords": keyword,
            "location": city,
            "radius": "40",
            "page": "1"
        }
        
        response = requests.post(url, json=payload, timeout=15)
        
        if response.status_code == 200:
            data = response.json()
            total = data.get("totalCount", 0)
            print(f"  Jooble {city} '{keyword}': знайдено {total} вакансій")
            
            for job in data.get("jobs", [])[:15]:
                jobs.append({
                    "source": f"Jooble ({city})",
                    "title": job.get("title", "")[:150],
                    "company": job.get("company", "Невідомо"),
                    "salary": job.get("salary", ""),
                    "location": job.get("location", city),
                    "url": job.get("link", ""),
                    "job_type": job.get("type", "")
                })
        else:
            print(f"  ⚠️ Jooble API помилка: {response.status_code}")
            
    except Exception as e:
        print(f"  ⚠️ Jooble помилка: {e}")
    
    return jobs


def search_work_ua_api(keyword, city_code):
    """Пошук через Work.ua з прямим URL пошуку"""
    jobs = []
    
    # Маппінг міст
    city_map = {
        "Дніпро": "dnipro",
        "Одеса": "odesa", 
        "Київ": "kyiv"
    }
    
    city_slug = city_map.get(city_code, "ukraine")
    
    # URL для прямого пошуку терапевта
    search_url = f"https://www.work.ua/jobs-{city_slug}-терапевт/"
    
    try:
        headers = get_headers()
        response = requests.get(search_url, headers=headers, timeout=20, allow_redirects=True)
        
        print(f"  Work.ua {city_code}: status={response.status_code}, url={response.url}")
        
        if response.status_code == 200:
            # Шукаємо посилання на вакансії через regex
            # Формат: /jobs/1234567/
            pattern = r'href="(/jobs/\d+/)"[^>]*>([^<]+)</a>'
            matches = re.findall(pattern, response.text)
            
            seen_urls = set()
            for href, title in matches:
                if href in seen_urls:
                    continue
                seen_urls.add(href)
                
                title = title.strip()
                if len(title) < 5:
                    continue
                
                # Фільтруємо тільки релевантні
                title_lower = title.lower()
                if not any(kw in title_lower for kw in ["терапевт", "лікар", "врач", "сімейн"]):
                    continue
                
                link = "https://www.work.ua" + href
                
                jobs.append({
                    "source": f"Work.ua ({city_code})",
                    "title": title[:150],
                    "company": "Дивись за посиланням",
                    "salary": "",
                    "location": city_code,
                    "url": link
                })
                
                if len(jobs) >= 10:
                    break
                    
            print(f"  Work.ua {city_code}: знайдено {len(jobs)} вакансій терапевтів")
            
    except Exception as e:
        print(f"  Work.ua помилка: {e}")
    
    return jobs


def search_rabota_ua(keyword, city):
    """Пошук на Robota.ua"""
    jobs = []
    
    city_map = {
        "Дніпро": "dnipro",
        "Одеса": "odessa",
        "Київ": "kyiv"
    }
    
    city_slug = city_map.get(city, "ukraine")
    
    # Пошук терапевтів
    search_url = f"https://robota.ua/{city_slug}/терапевт"
    
    try:
        headers = get_headers()
        response = requests.get(search_url, headers=headers, timeout=20)
        
        if response.status_code == 200:
            # Шукаємо посилання на вакансії
            pattern = r'href="([^"]*vacancy[^"]*)"[^>]*>([^<]{10,})</a>'
            matches = re.findall(pattern, response.text, re.IGNORECASE)
            
            for href, title in matches[:10]:
                title = title.strip()
                link = href if href.startswith("http") else "https://robota.ua" + href
                
                jobs.append({
                    "source": f"Robota.ua ({city})",
                    "title": title[:150],
                    "company": "Дивись за посиланням",
                    "salary": "",
                    "location": city,
                    "url": link
                })
                
        print(f"  Robota.ua {city}: знайдено {len(jobs)} вакансій")
        
    except Exception as e:
        print(f"  Robota.ua помилка: {e}")
    
    return jobs


def format_message(job):
    """Форматувати повідомлення для Telegram"""
    salary_line = f"\n💰 <b>Зарплата:</b> {job['salary']}" if job.get('salary') else ""
    location_line = f"\n📍 <b>Локація:</b> {job['location']}" if job.get('location') else ""
    job_type = f"\n🕐 <b>Тип:</b> {job['job_type']}" if job.get('job_type') else ""
    
    return f"""
👨‍⚕️ <b>Нова вакансія терапевта!</b>

📋 <b>Посада:</b> {job['title'][:100]}
🏥 <b>Компанія:</b> {job['company']}{salary_line}{location_line}{job_type}
🌐 <b>Джерело:</b> {job['source']}

🔗 <a href="{job['url']}">Переглянути вакансію</a>
"""


def check_trial_expiry():
    """Перевірити чи наближається закінчення trial"""
    days_left = (TRIAL_END_DATE - datetime.now()).days
    
    if days_left <= 5 and days_left > 0:
        if os.path.exists(TRIAL_WARNING_SENT_FILE):
            return
        
        message = f"""
⚠️ <b>Нагадування!</b>

Railway trial закінчується через <b>{days_left} днів</b>.

Після цього бот перестане працювати.
"""
        if send_telegram_message(message):
            with open(TRIAL_WARNING_SENT_FILE, "w") as f:
                f.write(str(datetime.now()))


def check_new_jobs():
    """Перевірити нові вакансії"""
    seen_jobs = load_seen_jobs()
    new_jobs_count = 0
    
    all_jobs = []
    
    print("🔍 Пошук вакансій терапевтів...")
    
    # 1. Jooble API (якщо є ключ)
    if JOOBLE_API_KEY:
        for city in CITIES_JOOBLE:
            for keyword in ["терапевт", "сімейний лікар"]:
                jobs = search_jooble(keyword, city)
                all_jobs.extend(jobs)
                time.sleep(1)
    
    # 2. Work.ua - пряме посилання на пошук
    for city in CITIES_JOOBLE:
        jobs = search_work_ua_api("терапевт", city)
        all_jobs.extend(jobs)
        time.sleep(2 + random.random() * 2)  # Випадкова затримка
    
    # 3. Robota.ua
    for city in CITIES_JOOBLE:
        jobs = search_rabota_ua("терапевт", city)
        all_jobs.extend(jobs)
        time.sleep(2)
    
    # Видаляємо дублікати за URL
    unique_jobs = {}
    for job in all_jobs:
        if job["url"] and job["url"] not in unique_jobs:
            unique_jobs[job["url"]] = job
    
    print(f"📊 Всього унікальних вакансій: {len(unique_jobs)}")
    
    # Перевіряємо на нові
    for job in unique_jobs.values():
        job_hash = get_job_hash(job["title"], job["company"], job["url"])
        
        if job_hash not in seen_jobs:
            seen_jobs.append(job_hash)
            message = format_message(job)
            
            if send_telegram_message(message):
                new_jobs_count += 1
                print(f"✅ Надіслано: {job['title'][:50]}...")
            
            time.sleep(1)
    
    save_seen_jobs(seen_jobs)
    return new_jobs_count


def main():
    """Головна функція"""
    print("👨‍⚕️ HR Бот пошуку лікарів-терапевтів запущено!")
    print(f"📍 Міста: Дніпро, Одеса, Київ")
    print(f"⏰ Інтервал перевірки: {CHECK_INTERVAL // 60} хвилин")
    
    if not JOOBLE_API_KEY:
        print("⚠️ Jooble API ключ не налаштований!")
        print("   Отримати безкоштовно: https://jooble.org/api/about")
    
    print("-" * 40)
    
    # Надсилаємо стартове повідомлення
    api_status = "✅ Jooble API" if JOOBLE_API_KEY else "⚠️ Jooble API не налаштований"
    send_telegram_message(f"""🤖 <b>HR Бот пошуку терапевтів запущено!</b>

📍 Міста: Дніпро, Одеса, Київ
🔍 Сайти: Work.ua, Robota.ua
{api_status}
⏰ Перевірка кожні 30 хвилин

Шукаю вакансії лікарів-терапевтів...""")
    
    while True:
        try:
            check_trial_expiry()
            
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Перевірка нових вакансій...")
            new_count = check_new_jobs()
            print(f"Надіслано нових вакансій: {new_count}")
            
        except Exception as e:
            print(f"Помилка: {e}")
            import traceback
            traceback.print_exc()
        
        print(f"Наступна перевірка через {CHECK_INTERVAL // 60} хвилин...")
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
