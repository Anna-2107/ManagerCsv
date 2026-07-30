# 🏠 Бот моніторингу нерухомості в Дніпрі

Telegram бот, який відстежує нові оголошення на OLX та DOM.RIA і надсилає сповіщення.

## Встановлення

### 1. Встанови залежності:
```bash
cd /home/DN210793PAJ/ManagerCsv/realty-monitor
pip install -r requirements.txt
```

### 2. Запусти бота:
```bash
python realty_bot.py
```

## Запуск у фоновому режимі

### Варіант 1: nohup
```bash
nohup python realty_bot.py > bot.log 2>&1 &
```

### Варіант 2: screen
```bash
screen -S realty_bot
python realty_bot.py
# Ctrl+A, D - відключитися від screen
# screen -r realty_bot - повернутися
```

### Варіант 3: systemd (для сервера)
Створи файл `/etc/systemd/system/realty-bot.service`:
```ini
[Unit]
Description=Realty Monitor Bot
After=network.target

[Service]
Type=simple
User=DN210793PAJ
WorkingDirectory=/home/DN210793PAJ/ManagerCsv/realty-monitor
ExecStart=/usr/bin/python3 realty_bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Потім:
```bash
sudo systemctl enable realty-bot
sudo systemctl start realty-bot
```

## Налаштування

В файлі `realty_bot.py` можна змінити:
- `CHECK_INTERVAL` — інтервал перевірки (за замовчуванням 600 секунд = 10 хвилин)
- `URLS` — список сайтів для моніторингу

## Що відстежується

- ✅ OLX — оренда квартир Дніпро
- ✅ OLX — продаж квартир Дніпро  
- ✅ DOM.RIA — оренда квартир Дніпро
- ✅ DOM.RIA — продаж квартир Дніпро

## Зупинити бота

```bash
# Знайти процес
ps aux | grep realty_bot

# Зупинити
kill <PID>
```
