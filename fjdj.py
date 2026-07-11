# bot_telebot.py - ПОЛНАЯ ВЕРСИЯ (ЧАСТЬ 1/2)

import sys
import os
import re
import time
import threading
import asyncio
import json
import random
import hashlib
import sqlite3
import requests
import aiohttp
import urllib.parse
import concurrent.futures
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Optional, Any, List, Dict
from io import BytesIO

import telebot
from telebot import types

# ================== КОНФИГ ==================
BOT_TOKEN = "8957966549:AAGVVjSaA57r5vPRL38ov2pyp6DPi8K7IaA"
OWNER_ID = int(os.environ.get("OWNER_ID", "8408746678"))
ADMIN_IDS = [int(x) for x in os.environ.get("ADMIN_IDS", "8408746678").split(",") if x]

# API ключи
BLACKEYE_TOKEN = os.environ.get("BLACKEYE_TOKEN", "R5dxhMW1AyqJkjAPyWVkjA")
BLACKEYE_URL = "https://blackeyebot.duckdns.org/api/v1"
REASON_API_KEY = os.environ.get("REASON_API_KEY", "jupit-6369a9ee7ac97336c92a4297b2")
DEPSEARCH_TOKEN = os.environ.get("DEPSEARCH_TOKEN", "XV1rGjJyryowCyGMKqfJ72ozJtF0bhoF")
DEPSEARCH_BACKUP_TOKEN = os.environ.get("DEPSEARCH_BACKUP_TOKEN", "w8wxpMncT84SyYSDobV6zSFdZGqcnAoJ")
IPGEO_API_KEY = os.environ.get("IPGEO_API_KEY", "73d99145d2e948779263360bfeb67ecc")
SHODAN_KEY = os.environ.get("SHODAN_KEY", "i7SlTEgdEoz3aNPKn6tH7aHFKwqmPrPF")
HUNTER_API_KEY = os.environ.get("HUNTER_API_KEY", "c750a854258bf1a9c264f6166ca7e34f0a3c783d")
SMSC_LOGIN = os.environ.get("SMSC_LOGIN", "kirahacker333")
SMSC_PSW = os.environ.get("SMSC_PSW", "Zangar5050!")
FUNSTAT_TOKEN = os.environ.get("FUNSTAT_TOKEN", "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1aWQiOiI3NjcyMDkyMDIzIiwianRpIjoiY2I4YWIzMjEtNGUwMi00NmM2LTkyODAtYjAyZGMzNjBlY2U3IiwiZXhwIjoxODEzMzQ4NzM0fQ.ZvbeqetyRiOTi9LM3pfRyr7mC6_lx4t46rVi7GWQQ0xkWmGPmJyxmo8R6DOF1s8Bne0W--LtzgP63R6uKNjFF9mpCmKQilPAwUvGWjjaDkDi9A9FZW2dTEmx2odeULFgQZTsc8FeC5D909IdvZCdiTbesvdFnGLsIi-DDOyj33U")
SNUSBASE_KEYS = os.environ.get("SNUSBASE_KEYS", "sb5029dec66mht55m78fx8bsw6tm8a,sbmeovhou6ecsn9fd9wcwnwwvsvwnc").split(",")
ABUSEIPDB_KEY = os.environ.get("ABUSEIPDB_KEY", "70bcb231c3ae0194917804f23f6f96843bffec2bf2304f09f24b327c3f340d2d769689af42c8790d")

# Face Search
FACE_API_BASE = "https://similarfaces.me"
FACE_MAX_FILE_SIZE = 5 * 1024 * 1024
FACE_DETECT_ENDPOINT = "/bff/detect-faces"
FACE_SEARCH_ENDPOINT = "/bff/search-faces"

# Временная почта
TEMPMAIL_DB_PATH = os.path.expanduser("~/.tempmail.db")
DB_PATH = "bot_data.db"

REQUIRED_CHANNEL_ID = -1003939172746
REQUIRED_CHANNEL_LINK = "https://t.me/+6mIvAkR24xQ5N2Jk"
BANNER_PATH = "/storage/emulated/0/Download/AyuGram/Telegram/IMG_20260703_173112_877.jpg"
SEARCH_TIMEOUT = 60
DAILY_LIMIT = 10
SIGNATURE = "\n\n🌊 WaveData Bot"

# ================== ЛОГГИРОВАНИЕ ==================
import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ================== ИНИЦИАЛИЗАЦИЯ ==================
bot = telebot.TeleBot(BOT_TOKEN)

user_requests = defaultdict(list)
banned_users = set()
search_cache = {}
face_results_cache = {}
fanstat_limits = {}
pending_prompt_msg = {}
last_menu_msg = {}
button_cooldowns = {}
BUTTON_COOLDOWN_SECONDS = 1
pending_sub_msg = {}

# ================== ВРЕМЕННАЯ ПОЧТА ==================
def init_tempmail_db():
    try:
        conn = sqlite3.connect(TEMPMAIL_DB_PATH)
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS mails (id INTEGER PRIMARY KEY AUTOINCREMENT, service TEXT, address TEXT, token TEXT, created_at TEXT)")
        cursor.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, created_at TEXT)")
        cursor.execute("CREATE TABLE IF NOT EXISTS stats (id INTEGER PRIMARY KEY AUTOINCREMENT, action TEXT, count INTEGER DEFAULT 0)")
        conn.commit()
        conn.close()
        logger.info("✅ TempMail DB инициализирована")
    except Exception as e:
        logger.error(f"Ошибка инициализации TempMail DB: {e}")

def save_mail(service: str, address: str, token: str):
    try:
        conn = sqlite3.connect(TEMPMAIL_DB_PATH)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO mails (service, address, token, created_at) VALUES (?,?,?,?)", 
                       (service, address, token, datetime.now().isoformat()))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"Ошибка сохранения почты: {e}")

def get_mails() -> List[Dict]:
    try:
        conn = sqlite3.connect(TEMPMAIL_DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT id, service, address, token FROM mails ORDER BY id DESC")
        rows = cursor.fetchall()
        conn.close()
        return [{"id": r[0], "service": r[1], "address": r[2], "token": r[3]} for r in rows]
    except Exception as e:
        logger.error(f"Ошибка получения почт: {e}")
        return []

def delete_mail(mail_id: int):
    try:
        conn = sqlite3.connect(TEMPMAIL_DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM mails WHERE id = ?", (mail_id,))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"Ошибка удаления почты: {e}")

def run_async(coro):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)

async def generate_mailtm() -> Optional[str]:
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://api.mail.tm/domains", timeout=5) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
                domain = data["hydra:member"][0]["domain"]
                username = ''.join(random.choices(string.ascii_lowercase + string.digits, k=10))
                address = f"{username}@{domain}"
                password = ''.join(random.choices(string.ascii_letters + string.digits, k=12))
                async with session.post("https://api.mail.tm/accounts", json={"address": address, "password": password}, timeout=5):
                    pass
                async with session.post("https://api.mail.tm/token", json={"address": address, "password": password}, timeout=5) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        token = data["token"]
                        return f"mailtm:{address}:{token}"
    except Exception as e:
        logger.error(f"Ошибка создания mailtm: {e}")
    return None

async def generate_guerrilla() -> Optional[str]:
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://api.guerrillamail.com/ajax.php?f=get_email_address&lang=ru", timeout=5) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    address = data.get("email_addr")
                    sid = data.get("sid_token")
                    if address and sid:
                        return f"guerrilla:{address}:{sid}"
    except Exception as e:
        logger.error(f"Ошибка создания guerrilla: {e}")
    return None

async def check_messages(mail_data: str) -> List[Dict]:
    try:
        parts = mail_data.split(":", 2)
        engine = parts[0]
        token = parts[2]
        if engine == "mailtm":
            headers = {"Authorization": f"Bearer {token}"}
            async with aiohttp.ClientSession() as session:
                async with session.get("https://api.mail.tm/messages", headers=headers, timeout=5) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        messages = data.get("hydra:member", [])
                        return [{"id": m["id"], "from": m["from"]["address"], "subject": m["subject"]} for m in messages]
        elif engine == "guerrilla":
            async with aiohttp.ClientSession() as session:
                async with session.get(f"https://api.guerrillamail.com/ajax.php?f=get_email_list&lang=ru&offset=0&sid_token={token}", timeout=5) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return [{"id": m["mail_id"], "from": m.get("mail_from", "Неизвестно"), "subject": m.get("mail_subject", "Без темы")} for m in data.get("list", [])]
    except Exception as e:
        logger.error(f"Ошибка проверки сообщений: {e}")
    return []

async def fetch_message(mail_data: str, msg_id: str) -> Optional[str]:
    try:
        parts = mail_data.split(":", 2)
        engine = parts[0]
        token = parts[2]
        if engine == "mailtm":
            headers = {"Authorization": f"Bearer {token}"}
            async with aiohttp.ClientSession() as session:
                async with session.get(f"https://api.mail.tm/messages/{msg_id}", headers=headers, timeout=5) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get("text", "Пустое письмо")
        elif engine == "guerrilla":
            async with aiohttp.ClientSession() as session:
                async with session.get(f"https://api.guerrillamail.com/ajax.php?f=fetch_email&lang=ru&email_id={msg_id}&sid_token={token}", timeout=5) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get("mail_body", "Пустое письмо")
    except Exception as e:
        logger.error(f"Ошибка получения письма: {e}")
    return None

# ================== БАЗА ДАННЫХ ==================
def get_db():
    try:
        conn = sqlite3.connect(DB_PATH, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error as e:
        logger.error(f"Ошибка БД: {e}")
        return None

def init_db():
    conn = get_db()
    if not conn:
        return
    try:
        conn.executescript('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                requests_total INTEGER DEFAULT 0,
                requests_balance INTEGER DEFAULT 10,
                daily_requests INTEGER DEFAULT 0,
                last_request_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_admin INTEGER DEFAULT 0,
                is_owner INTEGER DEFAULT 0,
                is_banned INTEGER DEFAULT 0,
                referred_by INTEGER,
                referral_count INTEGER DEFAULT 0,
                referral_code TEXT UNIQUE
            );
            CREATE TABLE IF NOT EXISTS promocodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                requests_amount INTEGER NOT NULL,
                created_by INTEGER,
                used_count INTEGER DEFAULT 0,
                max_uses INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS promo_usage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                promo_id INTEGER,
                used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS search_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                query TEXT,
                search_type TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS idx_users_telegram_id ON users(telegram_id);
            CREATE INDEX IF NOT EXISTS idx_search_history_user_id ON search_history(user_id);
            CREATE INDEX IF NOT EXISTS idx_promocodes_code ON promocodes(code);
        ''')
        conn.commit()
        logger.info("✅ БД инициализирована")
    except sqlite3.Error as e:
        logger.error(f"Ошибка инициализации БД: {e}")
    finally:
        conn.close()

def safe_db_operation(func):
    def wrapper(*args, **kwargs):
        max_retries = 3
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except sqlite3.OperationalError as e:
                if "database is locked" in str(e) and attempt < max_retries - 1:
                    logger.warning(f"БД заблокирована, попытка {attempt+1}/{max_retries}")
                    time.sleep(0.5)
                    continue
                logger.error(f"Ошибка БД: {e}")
                return None
            except Exception as e:
                logger.error(f"Ошибка БД: {e}")
                return None
        return None
    return wrapper

@safe_db_operation
def get_or_create_user(telegram_id, username=None, first_name=None, last_name=None):
    conn = get_db()
    if not conn:
        return None
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
    user = cursor.fetchone()
    if not user:
        ref_code = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
        is_owner = 1 if telegram_id == OWNER_ID else 0
        is_admin = 1 if telegram_id in ADMIN_IDS else 0
        cursor.execute('''
            INSERT INTO users (telegram_id, username, first_name, last_name, referral_code, is_owner, is_admin, requests_balance)
            VALUES (?, ?, ?, ?, ?, ?, ?, 10)
        ''', (telegram_id, username, first_name, last_name, ref_code, is_owner, is_admin))
        conn.commit()
        cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        user = cursor.fetchone()
    else:
        if telegram_id == OWNER_ID:
            cursor.execute("UPDATE users SET is_owner = 1 WHERE telegram_id = ?", (telegram_id,))
            conn.commit()
        if telegram_id in ADMIN_IDS:
            cursor.execute("UPDATE users SET is_admin = 1 WHERE telegram_id = ?", (telegram_id,))
            conn.commit()
        if username:
            cursor.execute("UPDATE users SET username = ? WHERE telegram_id = ?", (username, telegram_id))
        if first_name:
            cursor.execute("UPDATE users SET first_name = ? WHERE telegram_id = ?", (first_name, telegram_id))
        conn.commit()
    conn.close()
    return dict(user) if user else None

@safe_db_operation
def get_user_by_telegram_id(telegram_id):
    conn = get_db()
    if not conn:
        return None
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

@safe_db_operation
def deduct_request(telegram_id):
    conn = get_db()
    if not conn:
        return False
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
    user = cursor.fetchone()
    if not user:
        conn.close()
        return False
    user = dict(user)
    if user['is_banned']:
        conn.close()
        return False
    today = datetime.now().date()
    try:
        last_date = datetime.strptime(user['last_request_date'], '%Y-%m-%d %H:%M:%S.%f').date()
    except:
        try:
            last_date = datetime.strptime(user['last_request_date'], '%Y-%m-%d %H:%M:%S').date()
        except:
            last_date = today
    if last_date != today:
        cursor.execute("UPDATE users SET daily_requests = 0, last_request_date = CURRENT_TIMESTAMP WHERE telegram_id = ?", (telegram_id,))
        conn.commit()
        user['daily_requests'] = 0
    if user['daily_requests'] >= DAILY_LIMIT:
        conn.close()
        return False
    if user['requests_balance'] <= 0:
        conn.close()
        return False
    cursor.execute('''
        UPDATE users SET requests_balance = requests_balance - 1, daily_requests = daily_requests + 1, requests_total = requests_total + 1
        WHERE telegram_id = ?
    ''', (telegram_id,))
    conn.commit()
    conn.close()
    return True

@safe_db_operation
def get_all_users():
    conn = get_db()
    if not conn:
        return []
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users")
    conn.close()
    return [dict(row) for row in cursor.fetchall()]

@safe_db_operation
def get_user_search_history(user_id, limit=10):
    conn = get_db()
    if not conn:
        return []
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM search_history WHERE user_id = ? ORDER BY timestamp DESC LIMIT ?", (user_id, limit))
    conn.close()
    return [dict(row) for row in cursor.fetchall()]

@safe_db_operation
def save_search_history(user_id, query, search_type):
    conn = get_db()
    if not conn:
        return
    cursor = conn.cursor()
    cursor.execute("INSERT INTO search_history (user_id, query, search_type) VALUES (?, ?, ?)",
                  (user_id, query, search_type))
    conn.commit()
    conn.close()

# ================== КЛАВИАТУРЫ ==================
def get_main_menu(user_id=None):
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.row(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter"))
    markup.row(types.InlineKeyboardButton("⌕ Поиск", callback_data="menu_search"))
    markup.row(types.InlineKeyboardButton("♔ Профиль", callback_data="menu_profile"))
    markup.row(types.InlineKeyboardButton("⚝ Рефералы", callback_data="menu_referral"))
    markup.row(types.InlineKeyboardButton("✧ Промокод", callback_data="menu_promo"))
    if user_id and is_admin(user_id):
        markup.row(types.InlineKeyboardButton("⚙️ Админ панель", callback_data="menu_admin"))
    return markup

def get_search_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        ("📱 Телефон", "search_phone"), ("👤 ФИО", "search_fio"),
        ("📧 Email", "search_email"), ("🔢 ИНН", "search_inn"),
        ("🌐 IP", "search_ip"), ("🆔 СНИЛС", "search_snils"),
        ("📄 Паспорт", "search_passport"), ("🚗 VIN", "search_vin"),
        ("🔗 VK", "search_vk"), ("📱 Telegram ID", "search_tg_id"),
        ("🐙 GitHub", "search_github"), ("🔍 DNS", "search_dns"),
        ("📋 WHOIS", "search_whois"), ("🖼️ Поиск по фото", "search_photo"),
        ("🔍 Поиск (авто)", "search_auto"), ("🔐 Пароль", "search_password"),
        ("📍 Адрес", "search_address"), ("👤 Поиск по лицу", "search_face"),
        ("📱 Проверка соц.сетей", "search_social"), ("⬅️ Назад", "back_main")
    ]
    for text, callback in buttons:
        markup.add(types.InlineKeyboardButton(text, callback_data=callback))
    return markup

def get_admin_menu():
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.row(types.InlineKeyboardButton("📥 Выдать запросы", callback_data="admin_give"))
    markup.row(types.InlineKeyboardButton("📤 Забрать запросы", callback_data="admin_take"))
    markup.row(types.InlineKeyboardButton("👑 Выдать админа", callback_data="admin_give_admin"))
    markup.row(types.InlineKeyboardButton("👑 Забрать админа", callback_data="admin_take_admin"))
    markup.row(types.InlineKeyboardButton("🎟 Создать промокод", callback_data="admin_create_promo"))
    markup.row(types.InlineKeyboardButton("🚫 Забанить", callback_data="admin_ban"))
    markup.row(types.InlineKeyboardButton("📢 Рассылка", callback_data="admin_mail"))
    markup.row(types.InlineKeyboardButton("📋 Все пользователи", callback_data="admin_all_users"))
    markup.row(types.InlineKeyboardButton("🔍 Запросы пользователя", callback_data="admin_user_requests"))
    markup.row(types.InlineKeyboardButton("👤 Профиль пользователя", callback_data="admin_user_profile"))
    markup.row(types.InlineKeyboardButton("📊 Статистика", callback_data="admin_stats"))
    markup.row(types.InlineKeyboardButton("🔙 Назад", callback_data="back_main"))
    return markup

def is_admin(user_id):
    return user_id in ADMIN_IDS or user_id == OWNER_ID

# ================== БАННЕР ==================
def send_banner_with_menu(chat_id, user_id=None, status=None):
    if chat_id in last_menu_msg:
        try:
            bot.delete_message(chat_id, last_menu_msg[chat_id])
        except Exception:
            pass
        del last_menu_msg[chat_id]
    caption = "🌊 *WaveData*\n\n"
    if status:
        caption += f"{status}\n\n"
    caption += "Выберите действие:"
    try:
        if os.path.exists(BANNER_PATH):
            with open(BANNER_PATH, 'rb') as f:
                m = bot.send_photo(chat_id, f, caption=caption, parse_mode="Markdown", reply_markup=get_main_menu(user_id))
        else:
            m = bot.send_message(chat_id, caption, parse_mode="Markdown", reply_markup=get_main_menu(user_id))
        last_menu_msg[chat_id] = m.message_id
    except Exception as e:
        logger.error(f"Ошибка отправки баннера: {e}")
        m = bot.send_message(chat_id, caption, parse_mode="Markdown", reply_markup=get_main_menu(user_id))
        last_menu_msg[chat_id] = m.message_id

def send_search_banner(chat_id):
    caption = "🌊 *WaveData*\n\n⌕ *Выберите тип поиска:*"
    try:
        if os.path.exists(BANNER_PATH):
            with open(BANNER_PATH, 'rb') as f:
                m = bot.send_photo(chat_id, f, caption=caption, parse_mode="Markdown", reply_markup=get_search_menu())
        else:
            m = bot.send_message(chat_id, caption, parse_mode="Markdown", reply_markup=get_search_menu())
        last_menu_msg[chat_id] = m.message_id
    except Exception as e:
        logger.error(f"Ошибка отправки баннера поиска: {e}")
        m = bot.send_message(chat_id, caption, parse_mode="Markdown", reply_markup=get_search_menu())
        last_menu_msg[chat_id] = m.message_id

def safe_send(chat_id, text, reply_markup=None, parse_mode="Markdown"):
    if not text:
        return None
    if len(text) > 4096:
        text = text[:4096] + "\n\n...(обрезано)"
    try:
        if parse_mode:
            return bot.send_message(chat_id, text, parse_mode=parse_mode, reply_markup=reply_markup)
        else:
            return bot.send_message(chat_id, text, reply_markup=reply_markup)
    except Exception as e:
        if "can't parse entities" in str(e):
            clean_text = re.sub(r'[_*[\]()~`>#+\-=|{}.!]', '', text)
            try:
                return bot.send_message(chat_id, clean_text, reply_markup=reply_markup)
            except:
                return bot.send_message(chat_id, clean_text[:4000], reply_markup=reply_markup)
        else:
            logger.error(f"Ошибка отправки: {e}")
            return None

def safe_answer_callback(call, text="OK", show_alert=False):
    try:
        bot.answer_callback_query(call.id, text=text, show_alert=show_alert)
    except Exception as e:
        logger.warning(f"Не удалось ответить на callback: {e}")

# ================== ПОДПИСКА ==================
def check_subscription(user_id: int) -> bool:
    try:
        member = bot.get_chat_member(REQUIRED_CHANNEL_ID, user_id)
        return member.status in ['member', 'administrator', 'creator']
    except Exception:
        return False

def require_subscription(func):
    def wrapper(message, *args, **kwargs):
        user_id = message.from_user.id
        chat_id = message.chat.id
        user = get_user_by_telegram_id(user_id)
        if user and (user.get('is_owner') or user.get('is_admin')):
            return func(message, *args, **kwargs)
        if check_subscription(user_id):
            return func(message, *args, **kwargs)
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(types.InlineKeyboardButton("📢 Подписаться на канал", url=REQUIRED_CHANNEL_LINK))
        markup.add(types.InlineKeyboardButton("🔄 Проверить подписку", callback_data="check_sub"))
        msg = bot.send_message(chat_id, "⚠️ Для использования бота необходимо подписаться на наш канал!\nПосле подписки нажмите «Проверить подписку».", reply_markup=markup)
        pending_sub_msg[chat_id] = msg.message_id
        return
    return wrapper

# ================== ФОРМАТИРОВАНИЕ ==================
def clean_phone(phone):
    phone = re.sub(r'[\s\-\(\)\+]', '', phone)
    if phone.startswith('8') and len(phone) == 11:
        phone = '7' + phone[1:]
    if len(phone) == 10 and phone.startswith('9'):
        phone = '7' + phone
    return phone

def clean_email(email):
    pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    if pattern.match(email):
        return email.lower()
    return None

def clean_ip(ip):
    pattern = re.compile(r'^(\d{1,3}\.){3}\d{1,3}$')
    if pattern.match(ip):
        return ip
    return None

def format_date(date_str):
    try:
        if date_str:
            date_obj = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            return date_obj.strftime('%d.%m.%Y')
    except:
        pass
    return "Нет данных"

# ================== API АДАПТЕРЫ ==================
class SafeAPICall:
    @staticmethod
    def call(func, *args, max_retries=3, timeout=30, **kwargs):
        for attempt in range(max_retries):
            try:
                result = func(*args, timeout=timeout, **kwargs)
                return result
            except requests.exceptions.Timeout:
                logger.warning(f"Таймаут, попытка {attempt+1}/{max_retries}")
                if attempt == max_retries - 1:
                    return None
            except requests.exceptions.ConnectionError:
                logger.warning(f"Ошибка соединения, попытка {attempt+1}/{max_retries}")
                if attempt == max_retries - 1:
                    return None
            except Exception as e:
                logger.error(f"Ошибка API: {e}")
                return None
            time.sleep(1)
        return None

class BlackEyeAdapter:
    BASE_URL = BLACKEYE_URL
    TYPES = ["phone", "fio", "email", "tg", "ai_tg", "vk", "inn", "snils", "passport", "auto", "vin", "ip"]
    def _request(self, method: str, endpoint: str, data: dict = None, files: dict = None, params: dict = None) -> Dict[str, Any]:
        headers = {"Authorization": f"Bearer {BLACKEYE_TOKEN}", "Content-Type": "application/json"}
        url = f"{self.BASE_URL}/{endpoint}"
        for attempt in range(3):
            try:
                if method == "GET":
                    response = requests.get(url, headers=headers, params=params, timeout=30)
                elif method == "POST" and files:
                    headers.pop("Content-Type")
                    response = requests.post(url, headers={"Authorization": f"Bearer {BLACKEYE_TOKEN}"}, files=files, timeout=60)
                elif method == "POST":
                    response = requests.post(url, headers=headers, json=data, timeout=30)
                else:
                    return {"error": "Unknown method"}
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 429:
                    logger.warning(f"BlackEye rate limit, attempt {attempt+1}/3")
                    time.sleep(2)
                    continue
                else:
                    return {"error": f"HTTP {response.status_code}", "text": response.text[:200]}
            except requests.exceptions.Timeout:
                logger.warning(f"BlackEye timeout, attempt {attempt+1}/3")
                time.sleep(1)
            except Exception as e:
                logger.error(f"BlackEye error: {e}")
                return {"error": str(e)}
        return {"error": "Max retries exceeded"}
    def search(self, search_type: str, query: str, limit: int = 50) -> Dict[str, Any]:
        if search_type not in self.TYPES:
            return {"error": f"Unsupported type: {search_type}"}
        if search_type in ["tg", "ai_tg"]:
            return self._request("POST", "geeklog", data={"query": query})
        return self._request("POST", "search", data={"type": search_type, "q": query, "limit": limit})
    def photo_search(self, photo_path: str) -> Dict[str, Any]:
        if not os.path.exists(photo_path):
            return {"error": "File not found"}
        with open(photo_path, 'rb') as f:
            files = {'file': f}
            return self._request("POST", "photo", files=files)
    def github_search(self, username: str) -> Dict[str, Any]:
        return self._request("POST", "github", data={"username": username})
    def ip_info(self, ip: str) -> Dict[str, Any]:
        return self._request("GET", "ipinfo", params={"ip": ip})
    def dns_lookup(self, domain: str) -> Dict[str, Any]:
        return self._request("GET", "dns", params={"domain": domain})
    def whois(self, domain: str) -> Dict[str, Any]:
        return self._request("GET", "whois", params={"domain": domain})

class ReasonAdapter:
    BASE_URL = "https://graph.maybebot.icu/japi/v1/search"
    TYPES = ["phone", "fio", "email", "inn", "ip", "nick", "passport", "vin", "vk"]
    def search(self, search_type: str, query: str) -> Dict[str, Any]:
        if not REASON_API_KEY:
            return {"error": "Reason API key not configured"}
        headers = {"access_token": REASON_API_KEY, "Content-Type": "application/json"}
        payload = {"search_type": search_type, "query": query.strip()}
        try:
            response = SafeAPICall.call(requests.post, self.BASE_URL, headers=headers, json=payload, max_retries=2, timeout=45)
            if response and response.status_code == 200:
                return response.json()
            return {"error": f"HTTP {response.status_code}" if response else "No response"}
        except Exception as e:
            return {"error": str(e)}

class DepsearchAdapter:
    BASE_URL = "https://api.depsearch.sbs"
    def search(self, query: str, lang: str = "ru") -> Dict[str, Any]:
        if not DEPSEARCH_TOKEN:
            return {"error": "Depsearch token not configured"}
        encoded = urllib.parse.quote(query)
        url = f"{self.BASE_URL}/quest={encoded}&token={DEPSEARCH_TOKEN}&lang={lang}"
        try:
            response = SafeAPICall.call(requests.get, url, max_retries=2, timeout=30)
            if response and response.status_code == 200:
                data = response.json()
                return data
            return {"error": f"HTTP {response.status_code}" if response else "No response"}
        except Exception as e:
            return {"error": str(e)}

class IPGeoAdapter:
    BASE_URL = "https://api.ipgeo.ru/v1"
    def get_ip_info(self, ip: str) -> Dict[str, Any]:
        url = f"{self.BASE_URL}?api_key={IPGEO_API_KEY}&ip={ip}"
        try:
            response = SafeAPICall.call(requests.get, url, max_retries=2, timeout=20)
            if response and response.status_code == 200:
                return response.json()
            return {"error": f"HTTP {response.status_code}" if response else "No response"}
        except Exception as e:
            return {"error": str(e)}

class ShodanAdapter:
    BASE_URL = "https://api.shodan.io"
    def search_ip(self, ip: str) -> Dict[str, Any]:
        url = f"{self.BASE_URL}/shodan/host/{ip}?key={SHODAN_KEY}"
        try:
            response = SafeAPICall.call(requests.get, url, max_retries=2, timeout=30)
            if response and response.status_code == 200:
                return response.json()
            return {"error": f"HTTP {response.status_code}" if response else "No response"}
        except Exception as e:
            return {"error": str(e)}

class HunterAdapter:
    BASE_URL = "https://api.hunter.io/v2"
    def search_email(self, email: str) -> Dict[str, Any]:
        url = f"{self.BASE_URL}/email-verifier?api_key={HUNTER_API_KEY}&email={email}"
        try:
            response = SafeAPICall.call(requests.get, url, max_retries=2, timeout=20)
            if response and response.status_code == 200:
                return response.json()
            return {"error": f"HTTP {response.status_code}" if response else "No response"}
        except Exception as e:
            return {"error": str(e)}

class SMSCAdapter:
    BASE_URL = "https://smsc.ru/sys/balance.php"
    def check_phone(self, phone: str) -> Dict[str, Any]:
        url = f"{self.BASE_URL}?login={SMSC_LOGIN}&psw={SMSC_PSW}&phone={phone}&fmt=json"
        try:
            response = SafeAPICall.call(requests.get, url, max_retries=2, timeout=15)
            if response and response.status_code == 200:
                try:
                    return response.json()
                except:
                    return {"status": "ok", "phone": phone, "data": response.text}
            return {"error": f"HTTP {response.status_code}" if response else "No response"}
        except Exception as e:
            return {"error": str(e)}

class SnusbaseAdapter:
    URL = "https://api.snusbase.com/data/search"
    def search(self, query: str, search_type: str = "email") -> Optional[Dict]:
        for key in SNUSBASE_KEYS:
            try:
                headers = {"Content-Type": "application/json", "Auth": key}
                payload = {"terms": [query], "types": [search_type], "wildcard": False}
                response = SafeAPICall.call(requests.post, self.URL, headers=headers, json=payload, max_retries=2, timeout=10)
                if response and response.status_code == 200:
                    try:
                        return response.json()
                    except:
                        return response.text
            except Exception as e:
                logger.error(f"Ошибка Snusbase: {e}")
                continue
        return None

class AbuseIPDBAdapter:
    URL = "https://api.abuseipdb.com/api/v2/check"
    def check(self, ip: str) -> Optional[Dict]:
        headers = {"Key": ABUSEIPDB_KEY, "Accept": "application/json"}
        params = {"ipAddress": ip, "maxAgeInDays": 90}
        try:
            response = SafeAPICall.call(requests.get, self.URL, headers=headers, params=params, max_retries=2, timeout=8)
            if response and response.status_code == 200:
                try:
                    return response.json()
                except:
                    return response.text
        except Exception as e:
            logger.error(f"Ошибка AbuseIPDB: {e}")
        return None

class FaceSearchAdapter:
    BASE_URL = FACE_API_BASE
    DETECT = FACE_DETECT_ENDPOINT
    SEARCH = FACE_SEARCH_ENDPOINT
    MAX_SIZE = FACE_MAX_FILE_SIZE
    def _generate_id(self) -> str:
        t = int(time.time() / 60)
        msg = f"{t}:detect-faces".encode()
        return hashlib.sha256(msg).hexdigest()
    def search(self, image_bytes: bytes) -> List[Dict]:
        if len(image_bytes) > self.MAX_SIZE:
            return []
        frontend_id = self._generate_id()
        data = {'image': ('face.jpg', image_bytes, 'image/jpeg')}
        headers = {'X-Frontend-ID': frontend_id}
        try:
            response = SafeAPICall.call(requests.post, f"{self.BASE_URL}{self.DETECT}", headers=headers, files=data, max_retries=2, timeout=30)
            if not response or response.status_code != 200:
                return []
            result = response.json()
            if not result.get("faces"):
                return []
            data = {'image': ('face.jpg', image_bytes, 'image/jpeg')}
            response = SafeAPICall.call(requests.post, f"{self.BASE_URL}{self.SEARCH}", headers=headers, files=data, max_retries=2, timeout=30)
            if not response or response.status_code != 200:
                return []
            result = response.json()
            return result.get("results", [])
        except Exception as e:
            logger.error(f"Ошибка Face Search: {e}")
            return []

class MessengerChecker:
    def check_whatsapp(self, phone: str) -> Dict:
        try:
            clean = re.sub(r'[^\d]', '', phone)
            url = f"https://api.whatsapp.com/send/?phone={clean}"
            return {"exists": True, "link": url}
        except:
            return {"exists": False, "link": ""}
    def check_telegram(self, phone: str) -> Dict:
        try:
            return {"exists": False, "link": ""}
        except:
            return {"exists": False, "link": ""}
    def check_all(self, phone: str) -> Dict:
        results = {}
        results["whatsapp"] = self.check_whatsapp(phone)
        results["telegram"] = self.check_telegram(phone)
        results["viber"] = {"exists": False, "link": ""}
        results["signal"] = {"exists": False, "link": ""}
        return results
    def format_results(self, results: Dict, phone: str) -> str:
        status_map = {True: "✅ есть", False: "❌ нет", None: "❓ неизвестно"}
        text = f"📱 *Мессенджеры для +{phone}*\n\n"
        for name in ['whatsapp', 'telegram', 'viber', 'signal']:
            if name in results:
                exists = results[name].get('exists', False)
                link = results[name].get('link', '')
                text += f"**{name.capitalize()}**: {status_map.get(exists, '❓')}"
                if link:
                    text += f" [🔗]({link})"
                text += "\n"
        return text

# ================== АГРЕГАТОР ==================
class Aggregator:
    def __init__(self):
        self.blackeye = BlackEyeAdapter()
        self.reason = ReasonAdapter()
        self.depsearch = DepsearchAdapter() if DEPSEARCH_TOKEN else None
        self.ipgeo = IPGeoAdapter()
        self.shodan = ShodanAdapter()
        self.hunter = HunterAdapter()
        self.smsc = SMSCAdapter()
        self.snusbase = SnusbaseAdapter()
        self.abuseipdb = AbuseIPDBAdapter()
        self.face_search = FaceSearchAdapter()
    def search_all(self, query: str, search_type: str = None, limit: int = 50) -> Dict[str, Any]:
        result = {"query": query, "search_type": search_type or "auto", "timestamp": datetime.now().isoformat(), "sources": {}}
        detected = search_type or self._detect_type(query)
        if detected in ReasonAdapter.TYPES:
            r_type = "nick" if detected == "nickname" else detected
            result["sources"]["reason"] = self.reason.search(r_type, query)
        else:
            result["sources"]["reason"] = self.reason.search("fio", query)
        if self.depsearch:
            result["sources"]["depsearch"] = self.depsearch.search(query)
        if detected in BlackEyeAdapter.TYPES:
            result["sources"]["blackeye"] = self.blackeye.search(detected, query, limit)
        else:
            result["sources"]["blackeye"] = self.blackeye.search("auto", query, limit)
        if detected == "ip" or re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', query):
            result["sources"]["ipgeo"] = self.ipgeo.get_ip_info(query)
            result["sources"]["shodan"] = self.shodan.search_ip(query)
            result["sources"]["blackeye_ip"] = self.blackeye.ip_info(query)
            result["sources"]["abuseipdb"] = self.abuseipdb.check(query)
        if detected == "email" and "@" in query:
            result["sources"]["hunter"] = self.hunter.search_email(query)
            result["sources"]["snusbase"] = self.snusbase.search(query, "email")
        if detected == "phone":
            phone = re.sub(r'[\s\-\(\)\+]', '', query)
            result["sources"]["smsc"] = self.smsc.check_phone(phone)
            result["sources"]["snusbase"] = self.snusbase.search(phone, "email")
        return result
    def _detect_type(self, query: str) -> str:
        if re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', query):
            return "ip"
        if "@" in query:
            return "email"
        if query.startswith("@") or query.startswith("t.me/"):
            return "tg"
        if query.startswith("github.com/"):
            return "github"
        phone = re.sub(r'[\s\-\(\)\+]', '', query)
        if phone.isdigit() and len(phone) >= 10:
            return "phone"
        vin = re.sub(r'[\s\-]', '', query)
        if len(vin) == 17 and re.search(r'[A-Z0-9]', vin):
            return "vin"
        if re.match(r'^[А-Яа-яЁё]+\s+[А-Яа-яЁё]+', query):
            return "fio"
        if re.match(r'^\d{10,12}$', query):
            return "inn"
        if re.match(r'^\d{11}$', query):
            return "snils"
        if re.match(r'^\d{10}$', query):
            return "passport"
        return "auto"

def extract_results_from_sources(sources: dict) -> list:
    all_results = []
    for source_name, source_data in sources.items():
        if not source_data:
            continue
        def collect_from_data(data):
            if isinstance(data, list):
                for item in data:
                    collect_from_data(item)
            elif isinstance(data, dict):
                result_keys = ["results", "data", "result", "items", "records", "list", "response", "body", "output"]
                for key in result_keys:
                    if key in data:
                        if isinstance(data[key], list):
                            all_results.extend(data[key])
                        elif isinstance(data[key], dict):
                            all_results.append(data[key])
                if "groups" in data and isinstance(data["groups"], dict):
                    for group_name, group_data in data["groups"].items():
                        if isinstance(group_data, list):
                            all_results.extend(group_data)
                        elif isinstance(group_data, dict):
                            all_results.append(group_data)
                if "data" in data:
                    if isinstance(data["data"], list):
                        all_results.extend(data["data"])
                    elif isinstance(data["data"], dict):
                        all_results.append(data["data"])
                if any(k in data for k in ["fio", "name", "phone", "email", "address"]):
                    all_results.append(data)
                for key, value in data.items():
                    if isinstance(value, (dict, list)) and key not in ["results", "data", "groups", "metadata", "info"]:
                        collect_from_data(value)
        collect_from_data(source_data)
    return all_results

# ================== ПОИСК ПО GOOGLE (БЕЗ BS4) ==================
def search_username_google(username: str) -> Optional[str]:
    try:
        search_url = f"https://www.google.com/search?q={urllib.parse.quote(username)}"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        response = requests.get(search_url, headers=headers, timeout=10)
        if response.status_code == 200:
            text = response.text
            links = re.findall(r'<a\s+href="([^"]+)"', text)
            titles = re.findall(r'<h3[^>]*>(.*?)</h3>', text)
            results = []
            for i, (title, link) in enumerate(zip(titles[:5], links[:5])):
                if link and title:
                    clean_title = re.sub(r'<[^>]+>', '', title)
                    clean_link = link.replace('/url?q=', '').split('&')[0]
                    if clean_link.startswith('http'):
                        results.append({'title': clean_title[:100], 'link': clean_link})
            if results:
                return json.dumps(results, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Ошибка Google поиска: {e}")
    return None

# ================== TELEGRAM ID ==================
def check_fanstat_limit(user_id: int) -> tuple:
    now = time.time()
    if user_id not in fanstat_limits:
        fanstat_limits[user_id] = {"count": 1, "first_request": now}
        return True, 6
    data = fanstat_limits[user_id]
    elapsed = now - data["first_request"]
    if elapsed >= 10 * 3600:
        data["count"] = 1
        data["first_request"] = now
        return True, 6
    if data["count"] >= 7:
        return False, 0
    data["count"] += 1
    remaining = 7 - data["count"]
    return True, remaining

async def search_telegram_user_id(user_id: str) -> dict:
    user_id = user_id.lower().replace('id', '').strip()
    if not user_id.isdigit():
        return {'success': False, 'error': 'Неверный ID'}
    headers = {"Authorization": f"Bearer {FUNSTAT_TOKEN}", "Accept": "application/json"}
    url_stats = f"https://funstat.info/api/v1/users/{user_id}/stats"
    url_names = f"https://funstat.info/api/v1/users/{user_id}/names"
    url_usernames = f"https://funstat.info/api/v1/users/{user_id}/usernames"
    async with aiohttp.ClientSession() as session:
        try:
            tasks = [
                session.get(url_stats, headers=headers, timeout=30),
                session.get(url_names, headers=headers, timeout=30),
                session.get(url_usernames, headers=headers, timeout=30)
            ]
            responses = await asyncio.gather(*tasks, return_exceptions=True)
            result_data = {'success': True, 'data': {'stats': None, 'names': [], 'usernames': []}}
            for i, resp in enumerate(responses):
                if isinstance(resp, Exception) or not hasattr(resp, 'status') or resp.status != 200:
                    continue
                try:
                    data = await resp.json()
                    if i == 0 and data.get('success'):
                        result_data['data']['stats'] = data.get('data')
                    elif i == 1 and data.get('success'):
                        result_data['data']['names'] = data.get('data', [])
                    elif i == 2 and data.get('success'):
                        result_data['data']['usernames'] = data.get('data', [])
                except:
                    pass
            return result_data
        except Exception as e:
            return {'success': False, 'error': str(e)}

def format_telegram_result(data: dict, query: str) -> str:
    result = ["🔍 <b>Информация о пользователе Telegram</b>", "=" * 30 + "\n"]
    stats = data.get('stats', {})
    if not stats:
        result.append("❌ <b>Пользователь не найден в базе данных!</b>")
        return "\n".join(result)
    result.append(f"🆔 ID: <code>{stats.get('id', '')}</code>")
    if stats.get('first_name'): result.append(f"👤 Имя: {stats.get('first_name')}")
    if stats.get('last_name'): result.append(f"📝 Фамилия: {stats.get('last_name')}")
    if stats.get('is_bot'): result.append(f"🤖 Бот: {'Да' if stats.get('is_bot') else 'Нет'}")
    if stats.get('is_active'): result.append(f"✅ Активен: {'Да' if stats.get('is_active') else 'Нет'}")
    if stats.get('first_msg_date'): result.append(f"📅 Первое сообщение: {format_date(stats.get('first_msg_date'))}")
    if stats.get('last_msg_date'): result.append(f"📅 Последнее сообщение: {format_date(stats.get('last_msg_date'))}")
    if stats.get('total_msg_count'): result.append(f"💬 Всего сообщений: {stats.get('total_msg_count')}")
    if stats.get('total_groups'): result.append(f"📊 Групп: {stats.get('total_groups')}")
    if stats.get('usernames_count'): result.append(f"📛 Username использовано: {stats.get('usernames_count')}")
    if stats.get('names_count'): result.append(f"📝 Имён использовано: {stats.get('names_count')}")
    if stats.get('adm_in_groups'): result.append(f"👑 Администратор в группах: {stats.get('adm_in_groups')}")
    if stats.get('is_premium'): result.append(f"⭐ Премиум: {'Да' if stats.get('is_premium') else 'Нет'}")
    if stats.get('is_verified'): result.append(f"✔️ Верифицирован: {'Да' if stats.get('is_verified') else 'Нет'}")
    result.append("")
    names = data.get('names', [])
    if names:
        result.append(f"📝 <b>История имен:</b> ({len(names)})")
        for i, item in enumerate(names, 1):
            name = item.get('name', 'Не указано')
            date = format_date(item.get('date_time', ''))
            result.append(f"{'└' if i == len(names) else '├'} {date} -> {name}")
    else:
        result.append("📝 <b>История имен:</b> Нет данных")
    result.append("")
    usernames = data.get('usernames', [])
    if usernames:
        result.append(f"📛 <b>История юзернеймов:</b> ({len(usernames)})")
        for i, item in enumerate(usernames, 1):
            name = item.get('name', '')
            date = format_date(item.get('date_time', ''))
            if name:
                result.append(f"{'└' if i == len(usernames) else '├'} {date} -> @{name}")
    else:
        result.append("📛 <b>История юзернеймов:</b> Нет данных")
    return "\n".join(result)

# ================== ФУНКЦИИ ФОРМАТИРОВАНИЯ РЕЗУЛЬТАТОВ ==================
def create_dossier(results: list) -> str:
    dossier = {
        "📞 Телефоны": set(), "📧 Email": set(), "👤 ФИО": set(),
        "🎂 Дата рождения": set(), "📍 Адрес": set(), "📄 Паспорт": set(),
        "🚗 Номер машины": set(), "🚗 VIN": set(), "📍 Место рождения": set(),
    }
    keys_map = {
        "📞 Телефоны": ["phone", "phone_number", "Телефон", "phones", "number", "mobile", "tel"],
        "📧 Email": ["email", "Email", "mail", "emails", "e-mail"],
        "👤 ФИО": ["fio", "name", "full_name", "ФИО", "names", "fullname"],
        "🎂 Дата рождения": ["birth_date", "dob", "date_of_birth", "birthday", "Дата рождения"],
        "📍 Адрес": ["address", "Адрес", "addresses", "full_address"],
        "📄 Паспорт": ["passport", "passport_number", "Паспорт"],
        "🚗 Номер машины": ["car_number", "plate", "Номер машины"],
        "🚗 VIN": ["vin", "VIN"],
        "📍 Место рождения": ["birth_place", "place_of_birth", "Место рождения"]
    }
    def extract_value(obj, keys):
        if not isinstance(obj, dict):
            return None
        for key in keys:
            if key in obj and obj[key] and str(obj[key]).strip() and str(obj[key]).strip() not in ["-", "None", "null", ""]:
                return str(obj[key]).strip()
        return None
    def collect_values(data):
        if isinstance(data, list):
            for item in data:
                collect_values(item)
        elif isinstance(data, dict):
            for category, keys in keys_map.items():
                val = extract_value(data, keys)
                if val:
                    if category == "👤 ФИО":
                        words = val.split()
                        if len(words) > 3:
                            val = " ".join(words[:3])
                    if category == "🎂 Дата рождения":
                        val = format_date(val)
                    if len(val) > 100:
                        val = val[:100] + "..."
                    dossier[category].add(val)
            for key, value in data.items():
                if isinstance(value, (dict, list)):
                    collect_values(value)
    for item in results:
        collect_values(item)
    lines = ["📋 ДОСЬЕ", "═" * 30, ""]
    has_data = False
    for category in ["👤 ФИО", "📞 Телефоны", "📧 Email", "📍 Адрес", "📄 Паспорт", "🎂 Дата рождения", "📍 Место рождения", "🚗 Номер машины", "🚗 VIN"]:
        values = dossier.get(category, set())
        if values:
            sorted_values = sorted(list(values))[:3]
            if len(sorted_values) == 1:
                lines.append(f"{category}: {sorted_values[0]}")
            else:
                lines.append(f"{category}:")
                for i, val in enumerate(sorted_values, 1):
                    lines.append(f"  {i}. {val}")
                if len(values) > 3:
                    lines.append(f"  ... и еще {len(values) - 3}")
            lines.append("")
            has_data = True
    if not has_data:
        lines.append("ℹ️ Нет данных для отображения")
    return "\n".join(lines)

def format_result_item(item: dict, index: int) -> str:
    lines = [f"#{index}", "═" * 30]
    fields = [
        ("👤 ФИО", ["fio", "name", "full_name", "ФИО"]),
        ("📞 Телефон", ["phone", "phone_number", "Телефон"]),
        ("📧 Email", ["email", "Email", "mail"]),
        ("📍 Адрес", ["address", "Адрес"]),
        ("📄 Паспорт", ["passport", "passport_number", "Паспорт"]),
        ("🎂 Дата рождения", ["birth_date", "dob", "date_of_birth", "birthday", "Дата рождения"]),
        ("📍 Место рождения", ["birth_place", "place_of_birth", "Место рождения"]),
        ("🚗 Номер машины", ["car_number", "plate", "Номер машины"]),
        ("🚗 VIN", ["vin", "VIN"]),
        ("🏫 Источник", ["source", "Источник"])
    ]
    found = False
    for label, keys in fields:
        for key in keys:
            if key in item and item[key] and str(item[key]).strip():
                val = str(item[key]).strip()
                if label == "🎂 Дата рождения":
                    val = format_date(val)
                if label == "👤 ФИО":
                    words = val.split()
                    if len(words) > 3:
                        val = " ".join(words[:3])
                if len(val) > 200:
                    val = val[:200] + "..."
                lines.append(f"{label}: {val}")
                found = True
                break
    if not found:
        lines.append("ℹ️ Нет данных")
    return "\n".join(lines)

def generate_html_report(results: list, query: str) -> str:
    total = len(results)
    timestamp = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    fios = set(); phones = set(); emails = set(); addresses = set(); passports = set(); snils_list = set(); birth_dates = set(); sources = set()
    all_fields = {}
    for item in results[:100]:
        if isinstance(item, dict):
            for key, value in item.items():
                val = str(value).strip() if value else ""
                if not val or val in ["-", "None", "null", ""]:
                    continue
                key_lower = key.lower()
                if any(k in key_lower for k in ["fio", "name", "full_name", "фио", "fullname"]):
                    fios.add(val[:50])
                    if "ФИО" not in all_fields:
                        all_fields["ФИО"] = []
                    if val not in all_fields["ФИО"]:
                        all_fields["ФИО"].append(val)
                elif any(k in key_lower for k in ["phone", "phone_number", "телефон", "tel", "mobile"]):
                    phones.add(val[:20])
                    if "Телефон" not in all_fields:
                        all_fields["Телефон"] = []
                    if val not in all_fields["Телефон"]:
                        all_fields["Телефон"].append(val)
                elif any(k in key_lower for k in ["email", "mail", "e-mail"]):
                    emails.add(val[:50])
                    if "Email" not in all_fields:
                        all_fields["Email"] = []
                    if val not in all_fields["Email"]:
                        all_fields["Email"].append(val)
                elif any(k in key_lower for k in ["address", "адрес", "location"]):
                    addresses.add(val[:100])
                    if "Адрес" not in all_fields:
                        all_fields["Адрес"] = []
                    if val not in all_fields["Адрес"]:
                        all_fields["Адрес"].append(val)
                elif any(k in key_lower for k in ["passport", "паспорт", "passport_number"]):
                    passports.add(val[:30])
                    if "Паспорт" not in all_fields:
                        all_fields["Паспорт"] = []
                    if val not in all_fields["Паспорт"]:
                        all_fields["Паспорт"].append(val)
                elif any(k in key_lower for k in ["snils", "снилс"]):
                    snils_list.add(val[:20])
                    if "СНИЛС" not in all_fields:
                        all_fields["СНИЛС"] = []
                    if val not in all_fields["СНИЛС"]:
                        all_fields["СНИЛС"].append(val)
                elif any(k in key_lower for k in ["birth_date", "dob", "bdate", "дата рождения"]):
                    birth_dates.add(val[:20])
                    if "Дата рождения" not in all_fields:
                        all_fields["Дата рождения"] = []
                    if val not in all_fields["Дата рождения"]:
                        all_fields["Дата рождения"].append(val)
                elif any(k in key_lower for k in ["source", "источник"]):
                    sources.add(val[:30])
                    if "Источник" not in all_fields:
                        all_fields["Источник"] = []
                    if val not in all_fields["Источник"]:
                        all_fields["Источник"].append(val)
    html = f'''<!DOCTYPE html>
<html lang="ru"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>WaveData — Отчет по запросу</title>
<style>
* {{ margin:0;padding:0;box-sizing:border-box; }}
body {{ font-family:-apple-system,'Segoe UI',Roboto,system-ui,sans-serif;background:#0a1628;color:#c8d8f0;min-height:100vh;padding:16px; }}
.container {{ max-width:480px;margin:0 auto; }}
.header {{ background:linear-gradient(135deg,#0d1a30,#1a2a4a);border-radius:16px;padding:20px 24px;margin-bottom:16px;border:1px solid #2a3a4a; }}
.header h1 {{ font-size:22px;font-weight:700;color:#6ab0ff;letter-spacing:.5px; }}
.header .sub {{ font-size:13px;color:#5a7a9a;margin-top:4px; }}
.stats-grid {{ display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin-bottom:16px; }}
.stat-card {{ background:#0d1a30;border-radius:12px;padding:12px 8px;text-align:center;border:1px solid #1a2a4a; }}
.stat-card .num {{ font-size:24px;font-weight:700;color:#6ab0ff; }}
.stat-card .label {{ font-size:9px;color:#4a6a8a;text-transform:uppercase;letter-spacing:.5px;margin-top:2px; }}
.info-card {{ background:#0d1a30;border-radius:16px;padding:20px 24px;margin-bottom:16px;border:1px solid #1a2a4a; }}
.info-card .title {{ font-size:14px;font-weight:600;color:#6ab0ff;margin-bottom:12px;letter-spacing:.5px; }}
.info-item {{ display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid #0a1628; }}
.info-item:last-child {{ border-bottom:none; }}
.info-item .label {{ color:#4a7aaa;font-size:12px;font-weight:500; }}
.info-item .value {{ color:#c8d8f0;font-size:12px;text-align:right;word-break:break-word;max-width:60%; }}
.section-title {{ font-size:14px;font-weight:600;color:#6ab0ff;margin:16px 0 12px 0;padding-bottom:8px;border-bottom:1px solid #1a2a4a; }}
.result-item {{ background:#0d1a30;border-radius:12px;padding:14px 18px;margin-bottom:8px;border:1px solid #1a2a4a; }}
.result-item .field {{ display:flex;justify-content:space-between;padding:3px 0; }}
.result-item .field .label {{ color:#4a7aaa;font-size:12px; }}
.result-item .field .value {{ color:#c8d8f0;font-size:12px;text-align:right;word-break:break-word;max-width:60%; }}
.result-item .source-tag {{ font-size:10px;color:#4a8aba;margin-top:6px;text-align:right; }}
.footer {{ text-align:center;padding:16px;font-size:11px;color:#3a5a7a;border-top:1px solid #0d1a30;margin-top:16px; }}
@media (max-width:400px){{ .stats-grid{{grid-template-columns:repeat(2,1fr);}} }}
</style></head><body><div class="container">
<div class="header"><h1>🌊 WaveData</h1><div class="sub">Отчет по запросу: {query[:50]}</div><div class="sub" style="font-size:11px;color:#3a5a7a;">{timestamp}</div></div>
<div class="stats-grid">
<div class="stat-card"><div class="num">{total}</div><div class="label">Всего записей</div></div>
<div class="stat-card"><div class="num">{len(sources) if sources else 1}</div><div class="label">Баз данных</div></div>
<div class="stat-card"><div class="num">{len(fios)}</div><div class="label">Найдено ФИО</div></div>
<div class="stat-card"><div class="num">{len(phones)}</div><div class="label">Номеров тел.</div></div>
</div>
<div class="info-card"><div class="title">📋 ИНФОРМАЦИЯ О НОМЕРЕ</div>'''
    field_order = ["ФИО", "СНИЛС", "Адрес", "Телефон", "Паспорт", "Дата рождения", "Email", "Источник"]
    for field_name in field_order:
        if field_name in all_fields and all_fields[field_name]:
            html += f'<div class="info-item"><span class="label">{field_name.upper()}</span><span class="value">{all_fields[field_name][0]}</span></div>'
    html += f'''</div>
<div class="section-title">📊 НАЙДЕНО ИСТОЧНИКОВ ({len(sources) if sources else 1})</div>'''
    for idx, item in enumerate(results[:5], 1):
        if isinstance(item, dict):
            html += f'<div class="result-item">'
            fields_to_show = [
                ("ФИО", ["fio", "name", "full_name", "ФИО", "fullname"]),
                ("Телефон", ["phone", "phone_number", "Телефон"]),
                ("Email", ["email", "Email", "mail"]),
                ("Адрес", ["address", "Адрес"]),
                ("Паспорт", ["passport", "passport_number", "Паспорт"]),
                ("Дата рождения", ["birth_date", "dob", "birthday", "Дата рождения"]),
                ("СНИЛС", ["snils", "СНИЛС"]),
                ("Источник", ["source", "Источник"])
            ]
            found = False
            for label, keys in fields_to_show:
                for key in keys:
                    if key in item and item[key] and str(item[key]).strip() not in ["-", "None", "null", ""]:
                        val = str(item[key]).strip()[:100]
                        html += f'<div class="field"><span class="label">{label}</span><span class="value">{val}</span></div>'
                        found = True
                        break
            if not found:
                html += '<div style="color:#3a5a7a;text-align:center;padding:4px 0;font-size:12px;">Нет данных</div>'
            html += f'<div class="source-tag">Источник: {item.get("source", "Не указан")}</div></div>'
    if len(results) > 5:
        html += f'<div style="text-align:center;color:#3a5a7a;padding:12px 0;font-size:13px;">... и еще {len(results)-5} записей</div>'
    html += f'<div class="footer">WaveData OSINT • {timestamp}<br><span style="color:#2a4a6a;">🌊 Волна информации</span></div></div></body></html>'
    return html
# bot_telebot.py - ПОЛНАЯ ВЕРСИЯ (ЧАСТЬ 2/2)

# ================== ОСНОВНЫЕ ХЕНДЛЕРЫ ==================
@bot.message_handler(commands=['start'])
@require_subscription
def send_welcome(message):
    user_id = message.from_user.id
    user = get_or_create_user(user_id, message.from_user.username, message.from_user.first_name, message.from_user.last_name)
    if not user:
        safe_send(message.chat.id, "❌ Ошибка создания пользователя")
        return
    if user.get('is_banned'):
        safe_send(message.chat.id, "🚫 Вы забанены")
        return
    if message.text and "ref_" in message.text:
        ref_code = message.text.split("ref_")[1]
        conn = get_db()
        if conn:
            cursor = conn.cursor()
            referrer = cursor.execute("SELECT * FROM users WHERE referral_code = ?", (ref_code,)).fetchone()
            if referrer and referrer['telegram_id'] != user_id:
                if not user.get('referred_by'):
                    cursor.execute("UPDATE users SET referred_by = ?, requests_balance = requests_balance + 1 WHERE telegram_id = ?",
                                  (referrer['telegram_id'], user_id))
                    cursor.execute("UPDATE users SET referral_count = referral_count + 1, requests_balance = requests_balance + 1 WHERE telegram_id = ?",
                                  (referrer['telegram_id'],))
                    conn.commit()
                    safe_send(message.chat.id, "🎁 +1 запрос вам и рефереру!")
            conn.close()
    send_banner_with_menu(message.chat.id, user_id=user_id)

@bot.callback_query_handler(func=lambda call: call.data == "check_sub")
def handle_check_subscription(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    if check_subscription(user_id):
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except Exception:
            pass
        if chat_id in pending_sub_msg:
            del pending_sub_msg[chat_id]
        send_banner_with_menu(chat_id, user_id=user_id)
        safe_answer_callback(call, "✅ Подписка подтверждена!")
    else:
        safe_answer_callback(call, "❌ Вы ещё не подписались на канал!", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data == "menu_enter")
def handle_menu_enter(call):
    chat_id = call.message.chat.id
    user_id = call.from_user.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    send_banner_with_menu(chat_id, user_id=user_id)

@bot.callback_query_handler(func=lambda call: call.data == "back_main")
def handle_back_main(call):
    chat_id = call.message.chat.id
    user_id = call.from_user.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    if chat_id in pending_prompt_msg:
        try:
            bot.delete_message(chat_id, pending_prompt_msg[chat_id])
        except:
            pass
        del pending_prompt_msg[chat_id]
    send_banner_with_menu(chat_id, user_id=user_id)

@bot.callback_query_handler(func=lambda call: call.data == "menu_search")
def handle_menu_search(call):
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    send_search_banner(chat_id)

@bot.callback_query_handler(func=lambda call: call.data == "menu_profile")
def handle_menu_profile(call):
    chat_id = call.message.chat.id
    user_id = call.from_user.id
    user = get_user_by_telegram_id(user_id)
    if not user:
        safe_send(chat_id, "❌ Ошибка")
        return
    role = "👑 Владелец" if user.get('is_owner') else "⚙️ Админ" if user.get('is_admin') else "👤 Пользователь"
    text = (
        "♔ *Ваш профиль*\n\n"
        f"🆔 ID: {user.get('telegram_id')}\n"
        f"👤 Имя: {user.get('first_name', 'N/A')}\n"
        f"👑 Статус: {role}\n"
        f"⌕ Запросов всего: {user.get('requests_total', 0)}\n"
        f"⌕ Осталось: {user.get('requests_balance', 0)}\n"
        f"⚝ Рефералов: {user.get('referral_count', 0)}\n"
        f"📅 Регистрация: {user.get('registered_at', 'N/A')}"
    )
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    m = safe_send(chat_id, text, reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter")))
    if m:
        last_menu_msg[chat_id] = m.message_id

@bot.callback_query_handler(func=lambda call: call.data == "menu_referral")
def handle_menu_referral(call):
    chat_id = call.message.chat.id
    user_id = call.from_user.id
    user = get_user_by_telegram_id(user_id)
    if not user:
        safe_send(chat_id, "❌ Ошибка")
        return
    bot_info = bot.get_me()
    text = (
        "⚝ *Рефералы*\n\n"
        f"⚝ Ваших рефералов: {user.get('referral_count', 0)}\n"
        f"🔗 Ваша ссылка:\n"
        f"`https://t.me/{bot_info.username}?start=ref_{user.get('referral_code', '')}`\n\n"
        "💡 За каждого приглашённого вы получаете +1 запрос!"
    )
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    m = safe_send(chat_id, text, reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter")))
    if m:
        last_menu_msg[chat_id] = m.message_id

@bot.callback_query_handler(func=lambda call: call.data == "menu_promo")
def handle_menu_promo(call):
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    m = safe_send(chat_id, "✧ *Введите промокод:*", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter")))
    if m:
        pending_prompt_msg[chat_id] = m.message_id
        bot.register_next_step_handler(m, process_promo)

def process_promo(message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    code = message.text.strip().upper()
    if chat_id in pending_prompt_msg:
        try:
            bot.delete_message(chat_id, pending_prompt_msg[chat_id])
        except:
            pass
        del pending_prompt_msg[chat_id]
    if code == "✧ Меню" or code == "🔙 Назад в меню":
        send_banner_with_menu(chat_id, user_id=user_id)
        return
    conn = get_db()
    if not conn:
        safe_send(chat_id, "❌ Ошибка БД")
        return
    cursor = conn.cursor()
    promo = cursor.execute("SELECT * FROM promocodes WHERE code = ? AND is_active = 1", (code,)).fetchone()
    if not promo:
        safe_send(chat_id, "❌ Промокод не найден или неактивен")
        conn.close()
        return
    used = cursor.execute("SELECT * FROM promo_usage WHERE user_id = ? AND promo_id = ?", (user_id, promo['id'])).fetchone()
    if used:
        safe_send(chat_id, "❌ Вы уже использовали этот промокод")
        conn.close()
        return
    if promo['used_count'] >= promo['max_uses']:
        safe_send(chat_id, f"❌ Промокод исчерпан (использован {promo['used_count']} из {promo['max_uses']} раз)")
        conn.close()
        return
    cursor.execute("INSERT INTO promo_usage (user_id, promo_id) VALUES (?, ?)", (user_id, promo['id']))
    cursor.execute("UPDATE users SET requests_balance = requests_balance + ? WHERE telegram_id = ?", (promo['requests_amount'], user_id))
    cursor.execute("UPDATE promocodes SET used_count = used_count + 1 WHERE id = ?", (promo['id'],))
    conn.commit()
    conn.close()
    safe_send(chat_id, f"✅ Промокод активирован!\n➕ +{promo['requests_amount']} запросов")
    send_banner_with_menu(chat_id, user_id=user_id)

@bot.callback_query_handler(func=lambda call: call.data == "menu_admin")
def handle_menu_admin(call):
    chat_id = call.message.chat.id
    user_id = call.from_user.id
    user = get_user_by_telegram_id(user_id)
    if not (user and (user.get('is_admin') or user.get('is_owner'))):
        safe_answer_callback(call, "🚫 У вас нет прав!", show_alert=True)
        return
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    m = safe_send(chat_id, "⚙️ *Админ панель*", reply_markup=get_admin_menu())
    if m:
        last_menu_msg[chat_id] = m.message_id

# ================== АДМИН ХЕНДЛЕРЫ ==================
@bot.callback_query_handler(func=lambda call: call.data == "admin_give")
def handle_admin_give(call):
    user_id = call.from_user.id
    user = get_user_by_telegram_id(user_id)
    if not (user and (user.get('is_admin') or user.get('is_owner'))):
        safe_answer_callback(call, "🚫 У вас нет прав!", show_alert=True)
        return
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    msg = safe_send(chat_id, "📥 *Введите ID пользователя и количество запросов через пробел:*\n\nПример: `123456789 10`", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="menu_admin")))
    bot.register_next_step_handler(msg, lambda m: admin_give_process(m, "give"))

@bot.callback_query_handler(func=lambda call: call.data == "admin_take")
def handle_admin_take(call):
    user_id = call.from_user.id
    user = get_user_by_telegram_id(user_id)
    if not (user and (user.get('is_admin') or user.get('is_owner'))):
        safe_answer_callback(call, "🚫 У вас нет прав!", show_alert=True)
        return
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    msg = safe_send(chat_id, "📤 *Введите ID пользователя и количество запросов через пробел:*\n\nПример: `123456789 5`", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="menu_admin")))
    bot.register_next_step_handler(msg, lambda m: admin_give_process(m, "take"))

def admin_give_process(message, action):
    chat_id = message.chat.id
    if message.text == "🔙 Назад в меню":
        send_banner_with_menu(chat_id)
        return
    try:
        parts = message.text.strip().split()
        target_id = int(parts[0])
        amount = int(parts[1])
        if amount <= 0:
            safe_send(chat_id, "❌ Количество должно быть больше 0")
            return
        conn = get_db()
        if not conn:
            safe_send(chat_id, "❌ Ошибка БД")
            return
        cursor = conn.cursor()
        target = cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (target_id,)).fetchone()
        if not target:
            safe_send(chat_id, "❌ Пользователь не найден")
            conn.close()
            return
        if action == "give":
            cursor.execute("UPDATE users SET requests_balance = requests_balance + ? WHERE telegram_id = ?", (amount, target_id))
            conn.commit()
            safe_send(chat_id, f"✅ +{amount} запросов пользователю {target_id}")
        else:
            if target['requests_balance'] >= amount:
                cursor.execute("UPDATE users SET requests_balance = requests_balance - ? WHERE telegram_id = ?", (amount, target_id))
                conn.commit()
                safe_send(chat_id, f"✅ -{amount} запросов у {target_id}")
            else:
                safe_send(chat_id, f"❌ Недостаточно запросов (доступно: {target['requests_balance']})")
        conn.close()
    except ValueError:
        safe_send(chat_id, "❌ Неверный формат. Используйте: ID и количество через пробел")
    except Exception as e:
        logger.error(f"Ошибка admin_give_process: {e}")
        safe_send(chat_id, f"❌ Ошибка: {str(e)}")

@bot.callback_query_handler(func=lambda call: call.data == "admin_give_admin")
def handle_admin_give_admin(call):
    user_id = call.from_user.id
    user = get_user_by_telegram_id(user_id)
    if not (user and user.get('is_owner')):
        safe_answer_callback(call, "🚫 Только владелец!", show_alert=True)
        return
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    msg = safe_send(chat_id, "👑 *Введите ID пользователя для выдачи админа:*", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="menu_admin")))
    bot.register_next_step_handler(msg, admin_give_admin_process)

def admin_give_admin_process(message):
    chat_id = message.chat.id
    if message.text == "🔙 Назад в меню":
        send_banner_with_menu(chat_id)
        return
    try:
        target_id = int(message.text.strip())
        conn = get_db()
        if not conn:
            safe_send(chat_id, "❌ Ошибка БД")
            return
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET is_admin = 1 WHERE telegram_id = ?", (target_id,))
        conn.commit()
        conn.close()
        safe_send(chat_id, f"✅ Пользователь {target_id} теперь админ!")
    except ValueError:
        safe_send(chat_id, "❌ Введите корректный ID")
    except Exception as e:
        logger.error(f"Ошибка admin_give_admin_process: {e}")
        safe_send(chat_id, f"❌ Ошибка: {str(e)}")

@bot.callback_query_handler(func=lambda call: call.data == "admin_take_admin")
def handle_admin_take_admin(call):
    user_id = call.from_user.id
    user = get_user_by_telegram_id(user_id)
    if not (user and user.get('is_owner')):
        safe_answer_callback(call, "🚫 Только владелец!", show_alert=True)
        return
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    msg = safe_send(chat_id, "👑 *Введите ID пользователя для забирания админа:*", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="menu_admin")))
    bot.register_next_step_handler(msg, admin_take_admin_process)

def admin_take_admin_process(message):
    chat_id = message.chat.id
    if message.text == "🔙 Назад в меню":
        send_banner_with_menu(chat_id)
        return
    try:
        target_id = int(message.text.strip())
        conn = get_db()
        if not conn:
            safe_send(chat_id, "❌ Ошибка БД")
            return
        cursor = conn.cursor()
        target = cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (target_id,)).fetchone()
        if not target:
            safe_send(chat_id, "❌ Пользователь не найден")
            conn.close()
            return
        if target['is_owner']:
            safe_send(chat_id, "❌ Нельзя забрать админку у владельца")
            conn.close()
            return
        cursor.execute("UPDATE users SET is_admin = 0 WHERE telegram_id = ?", (target_id,))
        conn.commit()
        conn.close()
        safe_send(chat_id, f"✅ У пользователя {target_id} забраны права админа!")
    except ValueError:
        safe_send(chat_id, "❌ Введите корректный ID")
    except Exception as e:
        logger.error(f"Ошибка admin_take_admin_process: {e}")
        safe_send(chat_id, f"❌ Ошибка: {str(e)}")

@bot.callback_query_handler(func=lambda call: call.data == "admin_create_promo")
def handle_admin_create_promo(call):
    user_id = call.from_user.id
    user = get_user_by_telegram_id(user_id)
    if not (user and (user.get('is_admin') or user.get('is_owner'))):
        safe_answer_callback(call, "🚫 У вас нет прав!", show_alert=True)
        return
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    msg = safe_send(chat_id, "🎟 *Введите название промокода:*", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="menu_admin")))
    bot.register_next_step_handler(msg, admin_promo_code_process)

def admin_promo_code_process(message):
    chat_id = message.chat.id
    if message.text == "🔙 Назад в меню":
        send_banner_with_menu(chat_id)
        return
    promo_code = message.text.strip().upper()
    if not promo_code or len(promo_code) > 20:
        safe_send(chat_id, "❌ Название должно быть от 1 до 20 символов")
        return
    msg = safe_send(chat_id, f"🎟 *Промокод: {promo_code}*\n\nВведите количество запросов:", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="menu_admin")))
    bot.register_next_step_handler(msg, lambda m: admin_promo_amount_process(m, promo_code))

def admin_promo_amount_process(message, promo_code):
    chat_id = message.chat.id
    if message.text == "🔙 Назад в меню":
        send_banner_with_menu(chat_id)
        return
    try:
        amount = int(message.text.strip())
        if amount <= 0:
            safe_send(chat_id, "❌ Количество должно быть больше 0")
            return
        msg = safe_send(chat_id, f"🎟 *Промокод: {promo_code}*\n➕ {amount} запросов\n\nВведите количество активаций:", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="menu_admin")))
        bot.register_next_step_handler(msg, lambda m: admin_promo_max_uses_process(m, promo_code, amount))
    except ValueError:
        safe_send(chat_id, "❌ Введите число")

def admin_promo_max_uses_process(message, promo_code, amount):
    chat_id = message.chat.id
    if message.text == "🔙 Назад в меню":
        send_banner_with_menu(chat_id)
        return
    try:
        max_uses = int(message.text.strip())
        if max_uses <= 0:
            safe_send(chat_id, "❌ Количество активаций должно быть больше 0")
            return
        conn = get_db()
        if not conn:
            safe_send(chat_id, "❌ Ошибка БД")
            return
        cursor = conn.cursor()
        cursor.execute("INSERT INTO promocodes (code, requests_amount, created_by, max_uses) VALUES (?, ?, ?, ?)",
                      (promo_code, amount, message.from_user.id, max_uses))
        conn.commit()
        conn.close()
        text = f"✅ *Промокод создан!*\n\n🎟 Код: `{promo_code}`\n➕ {amount} запросов\n🔄 Активаций: {max_uses}"
        safe_send(chat_id, text)
        send_banner_with_menu(chat_id)
    except ValueError:
        safe_send(chat_id, "❌ Введите число")
    except Exception as e:
        logger.error(f"Ошибка admin_promo_max_uses_process: {e}")
        safe_send(chat_id, f"❌ Ошибка: {str(e)}")

@bot.callback_query_handler(func=lambda call: call.data == "admin_ban")
def handle_admin_ban(call):
    user_id = call.from_user.id
    user = get_user_by_telegram_id(user_id)
    if not (user and (user.get('is_admin') or user.get('is_owner'))):
        safe_answer_callback(call, "🚫 У вас нет прав!", show_alert=True)
        return
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    msg = safe_send(chat_id, "🚫 *Введите ID пользователя для бана:*", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="menu_admin")))
    bot.register_next_step_handler(msg, admin_ban_process)

def admin_ban_process(message):
    chat_id = message.chat.id
    if message.text == "🔙 Назад в меню":
        send_banner_with_menu(chat_id)
        return
    try:
        target_id = int(message.text.strip())
        conn = get_db()
        if not conn:
            safe_send(chat_id, "❌ Ошибка БД")
            return
        cursor = conn.cursor()
        target = cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (target_id,)).fetchone()
        if not target:
            safe_send(chat_id, "❌ Пользователь не найден")
            conn.close()
            return
        if target['is_owner']:
            safe_send(chat_id, "❌ Нельзя забанить владельца")
            conn.close()
            return
        new_status = 0 if target['is_banned'] else 1
        cursor.execute("UPDATE users SET is_banned = ? WHERE telegram_id = ?", (new_status, target_id))
        conn.commit()
        conn.close()
        safe_send(chat_id, f"✅ Пользователь {target_id} {'забанен' if new_status else 'разбанен'}")
    except ValueError:
        safe_send(chat_id, "❌ Введите корректный ID")
    except Exception as e:
        logger.error(f"Ошибка admin_ban_process: {e}")
        safe_send(chat_id, f"❌ Ошибка: {str(e)}")

@bot.callback_query_handler(func=lambda call: call.data == "admin_mail")
def handle_admin_mail(call):
    user_id = call.from_user.id
    user = get_user_by_telegram_id(user_id)
    if not (user and (user.get('is_admin') or user.get('is_owner'))):
        safe_answer_callback(call, "🚫 У вас нет прав!", show_alert=True)
        return
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    msg = safe_send(chat_id, "📢 *Введите текст рассылки:*", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="menu_admin")))
    bot.register_next_step_handler(msg, admin_mail_process)

def admin_mail_process(message):
    chat_id = message.chat.id
    if message.text == "🔙 Назад в меню":
        send_banner_with_menu(chat_id)
        return
    text = message.text
    users = get_all_users()
    if not users:
        safe_send(chat_id, "❌ Нет пользователей для рассылки")
        return
    safe_send(chat_id, f"🔄 Рассылка {len(users)} пользователям...")
    sent = 0
    for user in users:
        try:
            safe_send(user['telegram_id'], f"📢 *Рассылка*\n\n{text}")
            sent += 1
            time.sleep(0.05)
        except:
            pass
    safe_send(chat_id, f"✅ Отправлено: {sent}")

@bot.callback_query_handler(func=lambda call: call.data == "admin_all_users")
def handle_admin_all_users(call):
    user_id = call.from_user.id
    user = get_user_by_telegram_id(user_id)
    if not (user and (user.get('is_admin') or user.get('is_owner'))):
        safe_answer_callback(call, "🚫 У вас нет прав!", show_alert=True)
        return
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    users = get_all_users()
    total = len(users)
    banned = sum(1 for u in users if u.get('is_banned'))
    admins = sum(1 for u in users if u.get('is_admin'))
    owners = sum(1 for u in users if u.get('is_owner'))
    text = (
        "📊 *Статистика пользователей*\n\n"
        f"👤 Всего: {total}\n"
        f"🚫 Забанено: {banned}\n"
        f"⚙️ Админов: {admins}\n"
        f"👑 Владельцев: {owners}\n"
        f"✅ Активных: {total - banned}"
    )
    m = safe_send(chat_id, text, reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="menu_admin")))
    if m:
        last_menu_msg[chat_id] = m.message_id

@bot.callback_query_handler(func=lambda call: call.data == "admin_user_requests")
def handle_admin_user_requests(call):
    user_id = call.from_user.id
    user = get_user_by_telegram_id(user_id)
    if not (user and (user.get('is_admin') or user.get('is_owner'))):
        safe_answer_callback(call, "🚫 У вас нет прав!", show_alert=True)
        return
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    msg = safe_send(chat_id, "🔍 *Введите ID пользователя:*", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="menu_admin")))
    bot.register_next_step_handler(msg, admin_user_requests_process)

def admin_user_requests_process(message):
    chat_id = message.chat.id
    if message.text == "🔙 Назад в меню":
        send_banner_with_menu(chat_id)
        return
    try:
        user_id = int(message.text.strip())
        history = get_user_search_history(user_id, 10)
        if not history:
            safe_send(chat_id, f"📭 У пользователя {user_id} нет запросов")
            return
        text = f"📋 *Последние запросы пользователя {user_id}:*\n\n"
        for h in history:
            text += f"🔹 {h['query']} [{h['search_type']}] — {h['timestamp']}\n"
        if len(text) > 4000:
            text = text[:4000] + "\n\n...(обрезано)"
        safe_send(chat_id, text)
    except ValueError:
        safe_send(chat_id, "❌ Введите корректный ID")

@bot.callback_query_handler(func=lambda call: call.data == "admin_user_profile")
def handle_admin_user_profile(call):
    user_id = call.from_user.id
    user = get_user_by_telegram_id(user_id)
    if not (user and (user.get('is_admin') or user.get('is_owner'))):
        safe_answer_callback(call, "🚫 У вас нет прав!", show_alert=True)
        return
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    msg = safe_send(chat_id, "👤 *Введите ID пользователя:*", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="menu_admin")))
    bot.register_next_step_handler(msg, admin_user_profile_process)

def admin_user_profile_process(message):
    chat_id = message.chat.id
    if message.text == "🔙 Назад в меню":
        send_banner_with_menu(chat_id)
        return
    try:
        user_id = int(message.text.strip())
        target = get_user_by_telegram_id(user_id)
        if not target:
            safe_send(chat_id, "❌ Пользователь не найден")
            return
        role = "👑 Владелец" if target.get('is_owner') else "⚙️ Админ" if target.get('is_admin') else "👤 Пользователь"
        text = (
            f"👤 *Профиль {user_id}*\n\n"
            f"🆔 ID: {target.get('telegram_id')}\n"
            f"👤 Имя: {target.get('first_name', 'N/A')}\n"
            f"👑 Статус: {role}\n"
            f"🚫 Бан: {'Да' if target.get('is_banned') else 'Нет'}\n"
            f"📊 Запросов: {target.get('requests_total', 0)}\n"
            f"📈 Осталось: {target.get('requests_balance', 0)}\n"
            f"🎁 Рефералов: {target.get('referral_count', 0)}\n"
            f"📅 Регистрация: {target.get('registered_at', 'N/A')}"
        )
        safe_send(chat_id, text)
    except ValueError:
        safe_send(chat_id, "❌ Введите корректный ID")

@bot.callback_query_handler(func=lambda call: call.data == "admin_stats")
def handle_admin_stats(call):
    user_id = call.from_user.id
    user = get_user_by_telegram_id(user_id)
    if not (user and (user.get('is_admin') or user.get('is_owner'))):
        safe_answer_callback(call, "🚫 У вас нет прав!", show_alert=True)
        return
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    users = get_all_users()
    total_users = len(users)
    total_searches = sum(u.get('requests_total', 0) for u in users)
    top_users = sorted(users, key=lambda x: x.get('requests_total', 0), reverse=True)[:5]
    text = "📊 *Статистика*\n\n"
    text += f"👤 Пользователей: {total_users}\n"
    text += f"🔍 Всего поисков: {total_searches}\n\n"
    text += "🏆 *Топ пользователей:*\n"
    for i, u in enumerate(top_users, 1):
        name = f"@{u['username']}" if u.get('username') else f"ID:{u['telegram_id']}"
        text += f"{i}. {name} — {u.get('requests_total', 0)} запросов\n"
    m = safe_send(chat_id, text, reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад", callback_data="menu_admin")))
    if m:
        last_menu_msg[chat_id] = m.message_id

# ================== ПОИСКОВЫЕ ХЕНДЛЕРЫ ==================
@bot.callback_query_handler(func=lambda call: call.data.startswith("search_"))
def handle_search_callbacks(call):
    chat_id = call.message.chat.id
    user_id = call.from_user.id
    search_type = call.data.replace("search_", "")
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    prompts = {
        "phone": "📱 *Введите номер телефона:*\n\nПример: 79281234567",
        "fio": "👤 *Введите ФИО:*\n\nПример: Иванов Иван Иванович",
        "email": "📧 *Введите Email:*\n\nПример: example@mail.ru",
        "inn": "🔢 *Введите ИНН:*\n\nПример: 123456789012",
        "ip": "🌐 *Введите IP адрес:*\n\nПример: 192.168.1.1",
        "snils": "🆔 *Введите СНИЛС:*\n\nПример: 12345678901",
        "passport": "📄 *Введите номер паспорта:*\n\nПример: 1234567890",
        "vin": "🚗 *Введите VIN код:*\n\nПример: XTA211440C6293738",
        "vk": "🔗 *Введите VK ID:*\n\nПример: 123456789",
        "tg_id": "📱 *Введите Telegram ID:*\n\nПример: 123456789",
        "github": "🐙 *Введите username GitHub:*",
        "dns": "🌐 *Введите домен для DNS:*\n\nПример: example.com",
        "whois": "📋 *Введите домен для WHOIS:*\n\nПример: example.com",
        "photo": "🖼️ *Отправьте фото (JPEG или PNG):*",
        "auto": "🔍 *Введите запрос для автоматического поиска:*",
        "password": "🔐 *Введите пароль для поиска:*",
        "address": "📍 *Введите адрес для поиска:*",
        "face": "👤 *Отправьте фото для поиска по лицу*\n\nПоддерживаются JPEG и PNG\nМаксимальный размер: 5 МБ",
        "social": "📱 *Введите номер телефона для проверки мессенджеров:*\n\nПример: 79281234567"
    }
    if search_type == "photo":
        msg = safe_send(chat_id, prompts.get(search_type, "Введите запрос:"), reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад в меню", callback_data="back_main")))
        bot.register_next_step_handler(msg, process_photo_search)
        return
    if search_type == "face":
        msg = safe_send(chat_id, prompts.get(search_type, "Введите запрос:"), reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад в меню", callback_data="back_main")))
        bot.register_next_step_handler(msg, process_face_search)
        return
    if search_type == "social":
        msg = safe_send(chat_id, prompts.get(search_type, "Введите запрос:"), reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад в меню", callback_data="back_main")))
        bot.register_next_step_handler(msg, process_social)
        return
    msg = safe_send(chat_id, prompts.get(search_type, "Введите запрос:"), reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Назад в меню", callback_data="back_main")))
    bot.register_next_step_handler(msg, lambda m: process_search(m, search_type))

def process_search(message, search_type):
    chat_id = message.chat.id
    user_id = message.from_user.id
    query = message.text.strip()
    if query == "🔙 Назад в меню":
        send_banner_with_menu(chat_id, user_id=user_id)
        return
    if not query:
        safe_send(chat_id, "❌ Введите запрос")
        return
    if not deduct_request(user_id):
        safe_send(chat_id, f"🚫 *Лимит запросов исчерпан!*\n\n📊 Ежедневный лимит: {DAILY_LIMIT} запросов")
        return
    save_search_history(user_id, query, search_type)
    if search_type == "tg_id":
        process_telegram_search(message, query)
        return
    if search_type == "github":
        process_github_search(message, query)
        return
    if search_type in ["dns", "whois"]:
        process_domain_search(message, query, search_type)
        return
    process_general_search(message, query, search_type)

def process_photo_search(message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    if message.text == "🔙 Назад в меню":
        send_banner_with_menu(chat_id, user_id=user_id)
        return
    if not message.photo:
        safe_send(chat_id, "❌ Отправьте фото (JPEG или PNG)")
        return
    if not deduct_request(user_id):
        safe_send(chat_id, f"🚫 *Лимит запросов исчерпан!*")
        return
    status_msg = safe_send(chat_id, "🔍 *Поиск по фото...*")
    try:
        file_id = message.photo[-1].file_id
        file_info = bot.get_file(file_id)
        file_data = bot.download_file(file_info.file_path)
        temp_path = f"temp_photo_{user_id}.jpg"
        with open(temp_path, 'wb') as f:
            f.write(file_data)
        agg = Aggregator()
        result = agg.blackeye.photo_search(temp_path)
        os.remove(temp_path)
        response = "🖼️ *Результаты поиска по фото*\n\n"
        if "error" in result:
            response += f"❌ Ошибка: {result['error']}"
        else:
            if "results" in result and result["results"]:
                results = result["results"]
                if isinstance(results, list):
                    response += f"📊 Найдено: {len(results)} совпадений\n\n"
                    for i, item in enumerate(results[:5], 1):
                        if isinstance(item, dict):
                            name = item.get("name") or item.get("fio") or item.get("username") or f"#{i}"
                            response += f"👤 {name}\n"
                            for key in ["phone", "email", "address", "source"]:
                                if key in item and item[key]:
                                    response += f"  {key}: {item[key]}\n"
                            response += "\n"
                        else:
                            response += f"{i}. {str(item)[:200]}\n"
                    if len(results) > 5:
                        response += f"... и еще {len(results)-5} записей\n"
                else:
                    response += "Нет результатов"
            else:
                response += "Нет результатов"
        safe_send(chat_id, response + SIGNATURE)
    except Exception as e:
        logger.error(f"Ошибка фото поиска: {e}")
        safe_send(chat_id, f"❌ Ошибка: {str(e)}")
    try:
        bot.delete_message(chat_id, status_msg.message_id)
    except:
        pass

def process_face_search(message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    if message.text == "🔙 Назад в меню":
        send_banner_with_menu(chat_id, user_id=user_id)
        return
    if not message.photo:
        safe_send(chat_id, "❌ Это не фото. Отправьте изображение.")
        return
    if not deduct_request(user_id):
        safe_send(chat_id, f"🚫 *Лимит запросов исчерпан!*")
        return
    file_id = message.photo[-1].file_id
    file_info = bot.get_file(file_id)
    image_bytes = bot.download_file(file_info.file_path)
    face_results_cache[chat_id] = {"image_bytes": image_bytes}
    status_msg = safe_send(chat_id, "👤 *Поиск по лицу...*\n\nЭто может занять несколько секунд.")
    def _do_search():
        try:
            face_search = FaceSearchAdapter()
            results = face_search.search(image_bytes)
            try:
                bot.delete_message(chat_id, status_msg.message_id)
            except:
                pass
            if not results:
                safe_send(chat_id, "❌ Лица не найдены или нет совпадений." + SIGNATURE)
                return
            face_results_cache[chat_id]["results"] = results
            face_results_cache[chat_id]["page"] = 0
            send_face_page(chat_id, 0)
        except Exception as e:
            try:
                bot.delete_message(chat_id, status_msg.message_id)
            except:
                pass
            safe_send(chat_id, f"❌ Ошибка: {e}")
    threading.Thread(target=_do_search, daemon=True).start()

def send_face_page(chat_id, page):
    data = face_results_cache.get(chat_id)
    if not data or "results" not in data:
        safe_send(chat_id, "❌ Результаты не найдены.")
        return
    results = data["results"]
    total = len(results)
    per_page = 3
    total_pages = (total + per_page - 1) // per_page
    if page < 0 or page >= total_pages:
        return
    start = page * per_page
    end = min(start + per_page, total)
    page_results = results[start:end]
    text = f"🔍 **Найдено {total} совпадений** (стр. {page+1}/{total_pages}):\n\n"
    for i, person in enumerate(page_results, start + 1):
        name = person.get('name', 'Неизвестно')
        similarity = person.get('similarity_rate', '0')
        city = person.get('city', 'Не указан')
        vk_id = person.get('vk_id', '')
        image_url = person.get('image_url', '')
        text += (
            f"{i}. **{name}** | {similarity}%\n"
            f"   📍 {city}\n"
            f"   🔗 [VK](https://vk.com/id{vk_id})\n"
            f"   🖼️ [Фото]({image_url})\n\n"
        )
    text += SIGNATURE
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = []
    if page > 0:
        buttons.append(types.InlineKeyboardButton("Назад", callback_data=f"face_page_{page-1}"))
    if page < total_pages - 1:
        buttons.append(types.InlineKeyboardButton("Вперед", callback_data=f"face_page_{page+1}"))
    if buttons:
        markup.add(*buttons)
    markup.add(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter"))
    msg = safe_send(chat_id, text, parse_mode="Markdown", reply_markup=markup)
    if msg:
        face_results_cache[chat_id]["last_msg_id"] = msg.message_id

@bot.callback_query_handler(func=lambda call: call.data.startswith("face_page_"))
def handle_face_page(call):
    page = int(call.data.replace("face_page_", ""))
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    send_face_page(chat_id, page)

def process_social(message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    if message.text == "🔙 Назад в меню":
        send_banner_with_menu(chat_id, user_id=user_id)
        return
    phone = re.sub(r'[\s\-\(\)\+]', '', message.text.strip())
    if len(phone) < 10:
        safe_send(chat_id, "❌ Неверный формат номера")
        return
    if not deduct_request(user_id):
        safe_send(chat_id, f"🚫 *Лимит запросов исчерпан!*")
        return
    status_msg = safe_send(chat_id, f"📱 *Проверка мессенджеров для +{phone}...*")
    try:
        checker = MessengerChecker()
        results = checker.check_all(phone)
        text = checker.format_results(results, phone)
        safe_send(chat_id, text + SIGNATURE)
    except Exception as e:
        logger.error(f"Ошибка проверки мессенджеров: {e}")
        safe_send(chat_id, f"❌ *Ошибка: {str(e)}*")
    try:
        bot.delete_message(chat_id, status_msg.message_id)
    except:
        pass

def process_telegram_search(message, query):
    chat_id = message.chat.id
    user_id = message.from_user.id
    status_msg = safe_send(chat_id, "🔍 *Поиск по Telegram ID...*\n\nЭто может занять несколько секунд.")
    try:
        clean_query = query.lower().replace('id', '').strip()
        result = run_async(search_telegram_user_id(clean_query))
        if not result['success']:
            safe_send(chat_id, "❌ *Ошибка при поиске, попробуйте позже!*")
            return
        stats = result['data'].get('stats')
        names = result['data'].get('names', [])
        usernames = result['data'].get('usernames', [])
        if not stats and not names and not usernames:
            safe_send(chat_id, f"❌ *Пользователь не найден в базе данных!*\n\n🆔 ID: `{clean_query}`")
            return
        formatted_result = format_telegram_result(result['data'], query)
        safe_send(chat_id, formatted_result + SIGNATURE)
    except Exception as e:
        logger.error(f"Ошибка поиска по Telegram: {e}")
        safe_send(chat_id, f"❌ *Ошибка: {str(e)}*")
    try:
        bot.delete_message(chat_id, status_msg.message_id)
    except:
        pass

def process_github_search(message, query):
    chat_id = message.chat.id
    user_id = message.from_user.id
    status_msg = safe_send(chat_id, "🐙 *Поиск GitHub...*")
    try:
        agg = Aggregator()
        result = agg.blackeye.github_search(query)
        response = f"🐙 *GitHub профиль: {query}*\n\n"
        if "error" in result:
            response += f"❌ Ошибка: {result['error']}"
        else:
            for key, value in result.items():
                if value and key not in ["status", "success"]:
                    if isinstance(value, list):
                        response += f"📊 {key}: {len(value)} записей\n"
                        for i, item in enumerate(value[:3], 1):
                            response += f"  {i}. {str(item)[:100]}\n"
                        if len(value) > 3:
                            response += f"  ... и еще {len(value)-3}\n"
                    elif isinstance(value, dict):
                        response += f"{key}:\n"
                        for k, v in list(value.items())[:5]:
                            response += f"  {k}: {str(v)[:100]}\n"
                    else:
                        response += f"{key}: {str(value)[:200]}\n"
        safe_send(chat_id, response + SIGNATURE)
        google_result = search_username_google(query)
        if google_result:
            safe_send(chat_id, f"🔍 *Результаты Google для {query}:*\n\n{google_result}")
    except Exception as e:
        logger.error(f"Ошибка GitHub: {e}")
        safe_send(chat_id, f"❌ *Ошибка: {str(e)}*")
    try:
        bot.delete_message(chat_id, status_msg.message_id)
    except:
        pass

def process_domain_search(message, query, search_type):
    chat_id = message.chat.id
    user_id = message.from_user.id
    status_msg = safe_send(chat_id, f"🔍 *{search_type.upper()} запрос...*")
    try:
        agg = Aggregator()
        if search_type == "dns":
            result = agg.blackeye.dns_lookup(query)
            title = "DNS Lookup"
        else:
            result = agg.blackeye.whois(query)
            title = "WHOIS"
        response = f"🌐 *{title}: {query}*\n\n"
        if "error" in result:
            response += f"❌ Ошибка: {result['error']}"
        else:
            for key, value in result.items():
                if value and key not in ["status", "success"]:
                    if isinstance(value, list):
                        response += f"📊 {key}: {', '.join([str(v)[:50] for v in value[:5]])}\n"
                        if len(value) > 5:
                            response += f"  ... и еще {len(value)-5}\n"
                    elif isinstance(value, dict):
                        response += f"{key}:\n"
                        for k, v in list(value.items())[:5]:
                            response += f"  {k}: {str(v)[:100]}\n"
                    else:
                        response += f"{key}: {str(value)[:200]}\n"
        safe_send(chat_id, response + SIGNATURE)
    except Exception as e:
        logger.error(f"Ошибка {search_type}: {e}")
        safe_send(chat_id, f"❌ *Ошибка: {str(e)}*")
    try:
        bot.delete_message(chat_id, status_msg.message_id)
    except:
        pass

def process_general_search(message, query, search_type):
    chat_id = message.chat.id
    user_id = message.from_user.id
    status_msg = safe_send(chat_id, "🔍 *Выполняется поиск...*\n\nЭто может занять несколько секунд.")
    try:
        def do_search():
            agg = Aggregator()
            return agg.search_all(query, search_type)
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(do_search)
            try:
                result = future.result(timeout=SEARCH_TIMEOUT)
            except concurrent.futures.TimeoutError:
                safe_send(chat_id, "⏱️ *Поиск занял слишком много времени. Попробуйте позже.*")
                return
        all_results = extract_results_from_sources(result.get("sources", {}))
        seen = set()
        unique_results = []
        for item in all_results:
            if isinstance(item, dict):
                item_key = json.dumps(item, sort_keys=True, ensure_ascii=False)
                if item_key not in seen:
                    seen.add(item_key)
                    unique_results.append(item)
            else:
                unique_results.append(item)
        if not unique_results:
            safe_send(chat_id, "❌ *Ничего не найдено*")
            return
        html_content = generate_html_report(unique_results, query)
        html_filename = f"report_{user_id}_{int(time.time())}.html"
        try:
            with open(html_filename, "w", encoding="utf-8") as f:
                f.write(html_content)
            with open(html_filename, "rb") as f:
                bot.send_document(chat_id, f, caption=f"🌊 WaveData — Отчет по запросу: {query}\n📊 Найдено: {len(unique_results)} записей")
            os.remove(html_filename)
        except Exception as e:
            logger.error(f"Ошибка отправки HTML-отчета: {e}")
            safe_send(chat_id, f"❌ Ошибка генерации отчёта: {str(e)}")
        dossier_text = create_dossier(unique_results)
        safe_send(chat_id, f"📋 *ДОСЬЕ*\n\n{dossier_text}")
        if unique_results:
            item = unique_results[0]
            text_result = f"🔍 *Результаты поиска (1/{len(unique_results)})*\n\n" + format_result_item(item, 1)
            safe_send(chat_id, text_result + SIGNATURE)
        if search_type == "auto" or search_type == "nick":
            google_result = search_username_google(query)
            if google_result:
                safe_send(chat_id, f"🔍 *Результаты Google для {query}:*\n\n{google_result}")
    except Exception as e:
        logger.error(f"Ошибка поиска: {e}")
        safe_send(chat_id, f"❌ *Ошибка: {str(e)}*")
    try:
        bot.delete_message(chat_id, status_msg.message_id)
    except:
        pass

# ================== ВРЕМЕННАЯ ПОЧТА ==================
@bot.callback_query_handler(func=lambda call: call.data == "menu_tempmail")
def handle_menu_tempmail(call):
    chat_id = call.message.chat.id
    try:
        bot.delete_message(chat_id, call.message.message_id)
    except:
        pass
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton("📧 Создать почту (Mail.tm)", callback_data="tm_mailtm"))
    markup.add(types.InlineKeyboardButton("📧 Создать почту (Guerrilla)", callback_data="tm_guerrilla"))
    markup.add(types.InlineKeyboardButton("📩 Проверить ящик", callback_data="tm_check"))
    markup.add(types.InlineKeyboardButton("📖 Прочитать письмо", callback_data="tm_read"))
    markup.add(types.InlineKeyboardButton("🗑️ Удалить почту", callback_data="tm_delete"))
    markup.add(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter"))
    m = safe_send(chat_id, "✉️ *Временная почта*\n\nВыберите действие:", reply_markup=markup)
    if m:
        last_menu_msg[chat_id] = m.message_id

@bot.callback_query_handler(func=lambda call: call.data.startswith("tm_"))
def handle_tempmail_callbacks(call):
    chat_id = call.message.chat.id
    user_id = call.from_user.id
    if call.data == "tm_mailtm":
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except:
            pass
        status_msg = safe_send(chat_id, "📧 *Создание почты Mail.tm...*")
        result = run_async(generate_mailtm())
        if result:
            parts = result.split(":")
            save_mail(parts[0], parts[1], parts[2])
            markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter"))
            safe_send(chat_id, f"✅ *Почта создана!*\n\n📧 Адрес: `{parts[1]}`", reply_markup=markup)
        else:
            safe_send(chat_id, "❌ *Ошибка создания почты.*")
        try:
            bot.delete_message(chat_id, status_msg.message_id)
        except:
            pass
    elif call.data == "tm_guerrilla":
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except:
            pass
        status_msg = safe_send(chat_id, "📧 *Создание почты Guerrilla...*")
        result = run_async(generate_guerrilla())
        if result:
            parts = result.split(":")
            save_mail(parts[0], parts[1], parts[2])
            markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter"))
            safe_send(chat_id, f"✅ *Почта создана!*\n\n📧 Адрес: `{parts[1]}`", reply_markup=markup)
        else:
            safe_send(chat_id, "❌ *Ошибка создания почты.*")
        try:
            bot.delete_message(chat_id, status_msg.message_id)
        except:
            pass
    elif call.data == "tm_check":
        mails = get_mails()
        if not mails:
            safe_answer_callback(call, "📭 Нет сохранённых почт!", show_alert=True)
            return
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except:
            pass
        markup = types.InlineKeyboardMarkup(row_width=1)
        for mail in mails:
            label = mail['address'][:25] + "..." if len(mail['address']) > 25 else mail['address']
            markup.add(types.InlineKeyboardButton(label, callback_data=f"tm_check_do_{mail['id']}"))
        markup.add(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter"))
        m = safe_send(chat_id, "📩 *Выберите почту для проверки:*", reply_markup=markup)
        if m:
            last_menu_msg[chat_id] = m.message_id
    elif call.data.startswith("tm_check_do_"):
        mail_id = int(call.data.split("_")[3])
        mails = get_mails()
        mail = next((m for m in mails if m["id"] == mail_id), None)
        if not mail:
            safe_answer_callback(call, "❌ Почта не найдена", show_alert=True)
            return
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except:
            pass
        status_msg = safe_send(chat_id, f"📩 *Проверка {mail['address']}...*")
        mail_data = f"{mail['service']}:{mail['address']}:{mail['token']}"
        messages = run_async(check_messages(mail_data))
        markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter"))
        if not messages:
            safe_send(chat_id, f"📭 *Нет писем для {mail['address']}*", reply_markup=markup)
        else:
            text = f"📨 *Входящие для {mail['address']}:*\n\n"
            for i, msg in enumerate(messages[:10], 1):
                text += f"{i}. От: {msg['from']}\n   Тема: {msg['subject']}\n   ID: `{msg['id']}`\n\n"
            if len(messages) > 10:
                text += f"... и ещё {len(messages)-10} писем."
            safe_send(chat_id, text, reply_markup=markup)
        try:
            bot.delete_message(chat_id, status_msg.message_id)
        except:
            pass
    elif call.data == "tm_read":
        mails = get_mails()
        if not mails:
            safe_answer_callback(call, "📭 Нет сохранённых почт!", show_alert=True)
            return
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except:
            pass
        markup = types.InlineKeyboardMarkup(row_width=1)
        for mail in mails:
            label = mail['address'][:25] + "..." if len(mail['address']) > 25 else mail['address']
            markup.add(types.InlineKeyboardButton(label, callback_data=f"tm_read_do_{mail['id']}"))
        markup.add(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter"))
        m = safe_send(chat_id, "📖 *Выберите почту и введите ID письма:*", reply_markup=markup)
        if m:
            last_menu_msg[chat_id] = m.message_id
    elif call.data.startswith("tm_read_do_"):
        mail_id = int(call.data.split("_")[3])
        mails = get_mails()
        mail = next((m for m in mails if m["id"] == mail_id), None)
        if not mail:
            safe_answer_callback(call, "❌ Почта не найдена", show_alert=True)
            return
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except:
            pass
        msg = safe_send(chat_id, f"📖 *Введите ID письма для {mail['address']}:*", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter")))
        bot.register_next_step_handler(msg, lambda m: process_tm_read(m, mail))
    elif call.data == "tm_delete":
        mails = get_mails()
        if not mails:
            safe_answer_callback(call, "📭 Нет почт для удаления", show_alert=True)
            return
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except:
            pass
        markup = types.InlineKeyboardMarkup(row_width=1)
        for mail in mails:
            label = mail['address'][:25] + "..." if len(mail['address']) > 25 else mail['address']
            markup.add(types.InlineKeyboardButton(f"🗑️ {label}", callback_data=f"tm_delete_do_{mail['id']}"))
        markup.add(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter"))
        m = safe_send(chat_id, "🗑️ *Выберите почту для удаления:*", reply_markup=markup)
        if m:
            last_menu_msg[chat_id] = m.message_id
    elif call.data.startswith("tm_delete_do_"):
        mail_id = int(call.data.split("_")[3])
        delete_mail(mail_id)
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except:
            pass
        markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter"))
        safe_send(chat_id, "✅ *Почта удалена!*", reply_markup=markup)

def process_tm_read(message, mail):
    chat_id = message.chat.id
    msg_id = message.text.strip()
    if not msg_id:
        safe_send(chat_id, "❌ Неверный ID.")
        return
    mail_data = f"{mail['service']}:{mail['address']}:{mail['token']}"
    status_msg = safe_send(chat_id, "📖 *Загрузка письма...*")
    content = run_async(fetch_message(mail_data, msg_id))
    markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("✧ Меню", callback_data="menu_enter"))
    if content:
        text = f"📄 *Письмо:*\n\n{content[:3500]}"
        if len(content) > 3500:
            text += "\n\n... (обрезано)"
        safe_send(chat_id, text, reply_markup=markup)
    else:
        safe_send(chat_id, "❌ *Не удалось прочитать письмо.*", reply_markup=markup)
    try:
        bot.delete_message(chat_id, status_msg.message_id)
    except:
        pass

# ================== ЗАПУСК ==================
if __name__ == "__main__":
    init_db()
    init_tempmail_db()
    logger.info("🌊 WaveData Bot запущен!")
    logger.info(f"👑 Владелец: {OWNER_ID}")
    logger.info(f"⚙️ Админы: {ADMIN_IDS}")
    logger.info(f"📊 Лимит запросов в день: {DAILY_LIMIT}")
    bot.infinity_polling()