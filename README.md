# Telegram Shop & Exchange Bot 🛒💱

[🇷🇺 Русский](#русский) | [🇬🇧 English](#english)

---

<a id="русский"></a>
## 🇷🇺 Русский

Telegram-бот для магазина: каталог товаров, обмен валют, система внутреннего баланса с автоматическим пополнением, админ-панель и панель обменщика.

### 🔥 Возможности
- ✅ **Каталог товаров:** Категории и товары с фото, описанием и ценой.
- 💳 **Внутренний баланс и платежи:** Пополнение баланса через **CryptoBot** и **YooKassa**.
- 🛒 **Автоматическая покупка:** Если баланс достаточен, товар оплачивается автоматически (списывается с баланса), и администратор получает уведомление. Если цена договорная, заказ оформляется через менеджера.
- 💱 **Обмен валют (USD ↔ RUB):** Калькулятор обмена и заявки с настраиваемыми курсами по диапазонам сумм.
- 🛠 **Админ-панель:** Управление товарами, категориями, текстами правил/поддержки, загрузка баннеров и история заказов.
- 📈 **Панель обменщика:** Ручная настройка курсов обмена, просмотр истории.

### ⚙️ Деплой на Ubuntu / Linux (Через systemd)

1. **Клонируйте репозиторий:**
   ```bash
   git clone https://github.com/Shel0309/Shop-EXchange-bot.git
   cd Shop-EXchange-bot
   ```

2. **Создайте виртуальное окружение и установите зависимости:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Настройте `.env` файл:**
   ```bash
   cp .env.example .env
   nano .env
   ```
   *Укажите ваши токены: `BOT_TOKEN`, `CRYPTOBOT_TOKEN` (из @CryptoBot), `YOOKASSA_SHOP_ID`, `YOOKASSA_SECRET_KEY` и ID админов.*

4. **Создайте Systemd-сервис для фоновой работы (автозапуск):**
   ```bash
   sudo nano /etc/systemd/system/shopbot.service
   ```
   Вставьте конфигурацию (замените `/path/to/Shop-EXchange-bot` на реальный путь):
   ```ini
   [Unit]
   Description=Telegram Shop Bot
   After=network.target

   [Service]
   User=root
   WorkingDirectory=/path/to/Shop-EXchange-bot
   ExecStart=/path/to/Shop-EXchange-bot/.venv/bin/python bot.py
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```
5. **Запустите сервис:**
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable shopbot
   sudo systemctl start shopbot
   ```
   *Просмотр логов: `sudo journalctl -u shopbot -f`*

---

<a id="english"></a>
## 🇬🇧 English

A versatile Telegram bot for an online shop featuring a product catalog, currency exchange, internal balance system with automatic top-ups, and dedicated admin & exchanger panels.

### 🔥 Features
- ✅ **Product Catalog:** Categories and products with photos, descriptions, and dynamic pricing.
- 💳 **Internal Balance & Payments:** Users can top up their balance automatically using **CryptoBot** and **YooKassa**.
- 🛒 **Automatic Purchases:** If the user has sufficient balance, the product is purchased seamlessly. For "negotiable" prices, the bot redirects the user to the manager.
- 💱 **Currency Exchange (USD ↔ RUB):** Exchange calculator and requests with customizable rates based on amount ranges.
- 🛠 **Admin Panel:** Fully manage products, categories, UI texts, banners, and view order history.
- 📈 **Exchanger Panel:** Manually adjust exchange rates and track history.

### ⚙️ Deployment on Ubuntu / Linux (via systemd)

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Shel0309/Shop-EXchange-bot.git
   cd Shop-EXchange-bot
   ```

2. **Create a virtual environment and install dependencies:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure the `.env` file:**
   ```bash
   cp .env.example .env
   nano .env
   ```
   *Provide your tokens: `BOT_TOKEN`, `CRYPTOBOT_TOKEN` (from @CryptoBot), `YOOKASSA_SHOP_ID`, `YOOKASSA_SECRET_KEY`, and admin IDs.*

4. **Create a Systemd service for background execution:**
   ```bash
   sudo nano /etc/systemd/system/shopbot.service
   ```
   Insert the following (replace `/path/to/Shop-EXchange-bot` with the actual path):
   ```ini
   [Unit]
   Description=Telegram Shop Bot
   After=network.target

   [Service]
   User=root
   WorkingDirectory=/path/to/Shop-EXchange-bot
   ExecStart=/path/to/Shop-EXchange-bot/.venv/bin/python bot.py
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```
5. **Start the service:**
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable shopbot
   sudo systemctl start shopbot
   ```
   *View logs: `sudo journalctl -u shopbot -f`*
