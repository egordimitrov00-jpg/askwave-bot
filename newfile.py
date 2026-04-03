import requests
import time
import json
import os
import random
import string
from datetime import datetime, timedelta

# ===== НАСТРОЙКИ =====
BOT_USERNAME = "@first_tg_egor_2026_bot"
TOKEN = "8762982982:AAFqy-Ft9sDzXTT808XhtZJzQ-qwYjDHVJg"
OPENROUTER_KEY = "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"  # Вставь свой ключ от OpenRouter
ADMIN_ID = 8008693838  # ЗАМЕНИ НА СВОЙ ID (напиши @userinfobot)
# ====================

print(f"🌊 {BOT_USERNAME} ЗАПУЩЕН")
last_id = 0

DATA_FILE = "askwave_data.json"
PROMO_FILE = "promocodes.json"

waiting_for_question = {}
admin_state = {}

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def load_promos():
    if os.path.exists(PROMO_FILE):
        with open(PROMO_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_promos(promos):
    with open(PROMO_FILE, "w", encoding="utf-8") as f:
        json.dump(promos, f, indent=2, ensure_ascii=False)

users = load_data()
promocodes = load_promos()

def is_admin(uid):
    return int(uid) == int(ADMIN_ID)

def get_user(uid):
    uid = str(uid)
    if uid not in users:
        users[uid] = {
            "crystals": 10,
            "total": 0,
            "bonus": True,
            "used_promos": [],
            "msg_count": 0,
            "referred_by": None,
            "referrals": [],
            "subscription": {"type": None, "expires": None, "daily_given": 0}
        }
        save_data(users)
    return users[uid]

def update_user(uid, key, val):
    uid = str(uid)
    if uid not in users:
        get_user(uid)
    users[uid][key] = val
    save_data(users)

def send_msg(cid, text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = {"chat_id": cid, "text": text}
    try:
        requests.post(url, json=data, timeout=10)
    except Exception as e:
        print(f"Ошибка отправки: {e}")

def send_action(cid, action):
    url = f"https://api.telegram.org/bot{TOKEN}/sendChatAction"
    data = {"chat_id": cid, "action": action}
    try:
        requests.post(url, json=data, timeout=5)
    except:
        pass

def check_subscription(uid):
    """Проверяет активна ли подписка и начисляет ежедневные бонусы"""
    user = get_user(uid)
    sub = user.get("subscription", {})
    if not sub.get("expires"):
        return None
    
    expires = datetime.fromisoformat(sub["expires"])
    if expires < datetime.now():
        update_user(uid, "subscription", {"type": None, "expires": None, "daily_given": 0})
        return None
    
    # Ежедневный бонус для месячной подписки
    if sub["type"] == "monthly":
        today = datetime.now().date()
        last_given = sub.get("daily_given", 0)
        if last_given != today.toordinal():
            update_user(uid, "crystals", user["crystals"] + 500)
            update_user(uid, "subscription", {
                "type": "monthly",
                "expires": sub["expires"],
                "daily_given": today.toordinal()
            })
            send_msg(int(uid), "💎 Ежедневный бонус подписки: +500 кристаллов!")
    
    return sub["type"]

def has_unlimited(uid):
    """Проверяет, есть ли у пользователя безлимит"""
    sub_type = check_subscription(uid)
    return sub_type in ["day", "week", "vip"]

def use_question(uid):
    """Списывает кристалл или безлимит"""
    user = get_user(uid)
    if has_unlimited(uid):
        update_user(uid, "total", user["total"] + 1)
        return True
    if user["crystals"] > 0:
        update_user(uid, "crystals", user["crystals"] - 1)
        update_user(uid, "total", user["total"] + 1)
        return True
    return False

def get_referral_link(uid):
    """Генерирует реферальную ссылку"""
    return f"https://t.me/first_tg_egor_2026_bot?start=ref_{uid}"

def add_referral(uid, referrer_id):
    """Добавляет реферала"""
    uid = str(uid)
    referrer_id = str(referrer_id)
    if uid == referrer_id:
        return
    user = get_user(uid)
    if user.get("referred_by"):
        return
    
    update_user(uid, "referred_by", referrer_id)
    
    referrer = get_user(referrer_id)
    new_crystals = referrer.get("crystals", 0) + 50
    update_user(referrer_id, "crystals", new_crystals)
    
    referrals = referrer.get("referrals", [])
    referrals.append(uid)
    update_user(referrer_id, "referrals", referrals)
    
    send_msg(int(referrer_id), f"🎉 Новый реферал!\n👤 Пользователь присоединился по твоей ссылке\n💎 Ты получил 50 кристаллов!")

def send_invoice(cid, stars, crystals, title, desc, payload_data=None):
    """Отправляет счёт на оплату"""
    url = f"https://api.telegram.org/bot{TOKEN}/sendInvoice"
    if payload_data is None:
        payload_data = {"crystals": crystals}
    payload = json.dumps(payload_data)
    data = {
        "chat_id": cid,
        "title": title,
        "description": desc,
        "payload": payload,
        "provider_token": "",
        "currency": "XTR",
        "prices": [{"label": title, "amount": stars}],
        "start_parameter": f"buy_{crystals}"
    }
    try:
        response = requests.post(url, json=data, timeout=15)
        return response.json().get("ok", False)
    except:
        return False

def main_menu(cid):
    kb = {
        "keyboard": [
            ["👤 Профиль", "✨ Задать вопрос"],
            ["🛒 Магазин", "🎁 Промокод"],
            ["👥 Рефералы", "❓ Помощь"]
        ],
        "resize_keyboard": True
    }
    if is_admin(cid):
        kb["keyboard"].append(["👑 Админ панель"])
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = {
        "chat_id": cid,
        "text": f"🌊 {BOT_USERNAME}\n\n🏠 Главное меню\n\nВыбери действие:",
        "reply_markup": kb
    }
    try:
        requests.post(url, json=data, timeout=5)
    except:
        pass

def admin_panel(cid):
    if not is_admin(cid):
        send_msg(cid, "❌ У тебя нет доступа")
        return
    kb = {
        "keyboard": [
            ["🎟 Создать промокод", "📊 Статистика"],
            ["📋 Список промокодов", "🗑 Удалить промокод"],
            ["🔙 Назад в меню"]
        ],
        "resize_keyboard": True
    }
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = {
        "chat_id": cid,
        "text": "👑 АДМИН ПАНЕЛЬ\n\nТы можешь создавать и удалять промокоды",
        "reply_markup": kb
    }
    try:
        requests.post(url, json=data, timeout=5)
    except:
        pass

def generate_promo_code():
    letters = string.ascii_uppercase + string.digits
    return ''.join(random.choices(letters, k=8))

def create_promo(crystals, uses_limit):
    code = generate_promo_code()
    promocodes[code] = {
        "crystals": crystals,
        "uses_left": uses_limit,
        "used_by": []
    }
    save_promos(promocodes)
    return code

def use_promo(uid, code):
    uid = str(uid)
    code = code.upper().strip()
    if code not in promocodes:
        return "❌ Промокод не найден"
    promo = promocodes[code]
    if promo["uses_left"] <= 0:
        return "❌ Промокод уже использован"
    if uid in promo["used_by"]:
        return "❌ Ты уже использовал этот промокод"
    user = get_user(uid)
    update_user(uid, "crystals", user["crystals"] + promo["crystals"])
    promo["uses_left"] -= 1
    promo["used_by"].append(uid)
    save_promos(promocodes)
    return f"✅ Промокод активирован!\n🎁 Ты получил {promo['crystals']} кристаллов"

def delete_promo(code):
    code = code.upper().strip()
    if code in promocodes:
        del promocodes[code]
        save_promos(promocodes)
        return True
    return False

def get_stats():
    total_users = len(users)
    total_crystals = sum(u["crystals"] for u in users.values())
    total_requests = sum(u["total"] for u in users.values())
    return total_users, total_crystals, total_requests

def shop_menu(cid):
    kb = {
        "inline_keyboard": [
            [{"text": "💎 10 кристаллов (1⭐)", "callback_data": "buy_10"}],
            [{"text": "💎 50 кристаллов (4⭐)", "callback_data": "buy_50"}],
            [{"text": "💎 100 кристаллов (7⭐)", "callback_data": "buy_100"}],
            [{"text": "💎 500 кристаллов (30⭐)", "callback_data": "buy_500"}],
            [{"text": "⭐ День безлимит (5⭐)", "callback_data": "sub_day"}],
            [{"text": "⭐ Неделя безлимит (30⭐)", "callback_data": "sub_week"}],
            [{"text": "⭐ Месяц (+500 кристаллов/день) (100⭐)", "callback_data": "sub_month"}],
            [{"text": "👑 VIP безлимит всё (300⭐)", "callback_data": "sub_vip"}]
        ]
    }
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = {
        "chat_id": cid,
        "text": "🛒 МАГАЗИН\n\n💰 Кристаллы:\n• 10 кристаллов — 1⭐\n• 50 кристаллов — 4⭐\n• 100 кристаллов — 7⭐\n• 500 кристаллов — 30⭐\n\n⭐ ПОДПИСКИ:\n• День безлимит — 5⭐\n• Неделя безлимит — 30⭐\n• Месяц (+500 кристаллов/день) — 100⭐\n• VIP (полный безлимит) — 300⭐\n\nНажми на кнопку для покупки:",
        "reply_markup": kb
    }
    try:
        requests.post(url, json=data, timeout=5)
    except:
        pass

def profile(cid, name):
    u = get_user(cid)
    check_subscription(cid)
    
    sub = u.get("subscription", {})
    sub_type = sub.get("type", "Нет")
    sub_expires = sub.get("expires", "—")
    if sub_expires != "—":
        sub_expires = datetime.fromisoformat(sub_expires).strftime("%d.%m.%Y")
    
    unlimited = "Да" if has_unlimited(cid) else "Нет"
    
    text = f"👤 ПРОФИЛЬ\n\nИмя: {name}\n💎 Кристаллов: {u['crystals']}\n📊 Запросов: {u['total']}\n🔓 Безлимит: {unlimited}\n⭐ Подписка: {sub_type}\n📅 До: {sub_expires}\n👥 Рефералов: {len(u.get('referrals', []))}"
    
    kb = {
        "keyboard": [["🔗 Реферальная система", "🔙 Назад в меню"]],
        "resize_keyboard": True
    }
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = {
        "chat_id": cid,
        "text": text,
        "reply_markup": kb
    }
    try:
        requests.post(url, json=data, timeout=5)
    except:
        pass

def referral_system(cid):
    u = get_user(cid)
    link = get_referral_link(cid)
    referrals_count = len(u.get("referrals", []))
    
    text = f"""🔗 РЕФЕРАЛЬНАЯ СИСТЕМА

👉 Как это работает:
1. Пригласи друга по своей ссылке
2. Друг переходит по ссылке и нажимает /start
3. Ты получаешь 50 кристаллов

💰 Награда: 50 кристаллов за каждого друга

👥 Твои рефералы: {referrals_count}

🔗 Твоя ссылка:
{link}

📤 Отправь ссылку друзьям и получай кристаллы!"""
    
    kb = {
        "keyboard": [
            ["📤 Пригласить друга", "🔙 Назад в меню"]
        ],
        "resize_keyboard": True
    }
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = {
        "chat_id": cid,
        "text": text,
        "reply_markup": kb
    }
    try:
        requests.post(url, json=data, timeout=5)
    except:
        pass

def invite_friend(cid):
    link = get_referral_link(cid)
    text = f"""🌊 ASKWAVE — твой умный помощник с нейросетью!

🎁 Присоединяйся и получи бонус!

💎 Что ты получишь:
• 10 кристаллов в подарок
• Возможность задавать вопросы нейросети
• Доступ к магазину и подпискам

🔗 Ссылка для приглашения:
{link}

👥 За каждого приглашённого друга ты получишь 50 кристаллов!"""
    
    kb = {
        "inline_keyboard": [
            [{"text": "📤 Поделиться ссылкой", "url": f"https://t.me/share/url?url={link}&text=🌊 Присоединяйся к ASKWAVE! Получи 10 кристаллов в подарок!"}]
        ]
    }
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = {
        "chat_id": cid,
        "text": text,
        "reply_markup": kb
    }
    try:
        requests.post(url, json=data, timeout=5)
    except:
        pass

def add_crystals(uid, amount):
    u = get_user(uid)
    new = u["crystals"] + amount
    update_user(uid, "crystals", new)
    return new

def activate_subscription(uid, sub_type, duration_days, price_stars):
    """Активирует подписку"""
    u = get_user(uid)
    expires = datetime.now() + timedelta(days=duration_days)
    
    if sub_type == "vip":
        update_user(uid, "crystals", u["crystals"] + 5000)
    
    update_user(uid, "subscription", {
        "type": sub_type,
        "expires": expires.isoformat(),
        "daily_given": 0
    })
    
    return expires

def ask_ai(question, uid):
    u = get_user(uid)
    
    if not has_unlimited(uid) and u["crystals"] <= 0:
        return "❌ Нет кристаллов и нет активной подписки\n\nПополни баланс в магазине 🛒 или купи подписку на безлимит"
    
    try:
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {OPENROUTER_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "openai/gpt-3.5-turbo",
            "messages": [{"role": "user", "content": question}]
        }
        r = requests.post(url, headers=headers, json=data, timeout=40)
        
        if r.status_code == 200:
            result = r.json()
            ans = result["choices"][0]["message"]["content"]
            use_question(uid)
            return ans
        else:
            return f"❌ Ошибка API: {r.status_code}"
    except Exception as e:
        return f"❌ Ошибка: {str(e)[:100]}"

print(f"✅ {BOT_USERNAME} бот работает")

while True:
    url = f"https://api.telegram.org/bot{TOKEN}/getUpdates?offset={last_id+1}&timeout=25"
    try:
        r = requests.get(url, timeout=30)
        data = r.json()
        if data["ok"] and data["result"]:
            for upd in data["result"]:
                last_id = upd["update_id"]
                
                # Обработка callback-кнопок (оплата)
                if "callback_query" in upd:
                    cb = upd["callback_query"]
                    cid = cb["message"]["chat"]["id"]
                    cb_id = cb["id"]
                    cb_data = cb["data"]
                    requests.post(f"https://api.telegram.org/bot{TOKEN}/answerCallbackQuery", json={"callback_query_id": cb_id})
                    
                    if cb_data == "buy_10":
                        send_invoice(cid, 1, 10, "10 кристаллов", "Пополнение баланса")
                    elif cb_data == "buy_50":
                        send_invoice(cid, 4, 50, "50 кристаллов", "Пополнение баланса")
                    elif cb_data == "buy_100":
                        send_invoice(cid, 7, 100, "100 кристаллов", "Пополнение баланса")
                    elif cb_data == "buy_500":
                        send_invoice(cid, 30, 500, "500 кристаллов", "Пополнение баланса")
                    elif cb_data == "sub_day":
                        send_invoice(cid, 5, 0, "День безлимита", "Безлимитные вопросы на 24 часа", {"sub_type": "day", "days": 1})
                    elif cb_data == "sub_week":
                        send_invoice(cid, 30, 0, "Неделя безлимита", "Безлимитные вопросы на 7 дней", {"sub_type": "week", "days": 7})
                    elif cb_data == "sub_month":
                        send_invoice(cid, 100, 0, "Месяц подписки", "Безлимит + 500 кристаллов каждый день", {"sub_type": "monthly", "days": 30})
                    elif cb_data == "sub_vip":
                        send_invoice(cid, 300, 0, "VIP подписка", "Полный безлимит + 5000 кристаллов сразу", {"sub_type": "vip", "days": 365})
                    continue
                
                # Обработка успешных платежей
                if "message" in upd and "successful_payment" in upd["message"]:
                    cid = upd["message"]["chat"]["id"]
                    payment = upd["message"]["successful_payment"]
                    payload = json.loads(payment["invoice_payload"])
                    
                    if "sub_type" in payload:
                        sub_type = payload["sub_type"]
                        days = payload.get("days", 1)
                        expires = activate_subscription(cid, sub_type, days, payment["total_amount"] // 100)
                        send_msg(cid, f"✅ Подписка активирована!\n\n⭐ Тип: {sub_type}\n📅 Действует до: {expires.strftime('%d.%m.%Y')}\n\nТеперь у тебя безлимитные вопросы!")
                    else:
                        crystals = payload.get("crystals", 0)
                        new_balance = add_crystals(cid, crystals)
                        send_msg(cid, f"✅ Оплата прошла успешно!\n\n✨ +{crystals} кристаллов\n💎 Баланс: {new_balance}")
                    continue
                
                # Обработка сообщений
                if "message" in upd and "text" in upd["message"]:
                    cid = upd["message"]["chat"]["id"]
                    text = upd["message"]["text"]
                    name = upd["message"]["from"].get("first_name", "Друг")
                    print(f"📨 {name}: {text}")

                    # Обработка реферальной ссылки
                    if text.startswith("/start"):
                        ref_id = None
                        parts = text.split()
                        if len(parts) > 1:
                            ref_part = parts[1]
                            if ref_part.startswith("ref_"):
                                ref_id = ref_part[4:]
                        if ref_id and ref_id.isdigit() and int(ref_id) != cid:
                            add_referral(cid, ref_id)
                        
                        u = get_user(cid)
                        send_msg(cid, f"🌊 {BOT_USERNAME}\n\nПривет, {name}! 👋\n💎 Твой баланс: {u['crystals']} кристаллов\n🎁 За каждого приглашённого друга ты получишь 50 кристаллов!\n\nВыбери действие в меню:")
                        main_menu(cid)
                    
                    elif text == "👤 Профиль":
                        profile(cid, name)
                    
                    elif text == "🛒 Магазин":
                        shop_menu(cid)
                    
                    elif text == "✨ Задать вопрос":
                        waiting_for_question[cid] = True
                        send_msg(cid, "✍️ Напиши свой вопрос:\n\n(1 вопрос = 1 кристалл, при подписке — безлимит)")
                    
                    elif text == "🎁 Промокод":
                        send_msg(cid, "🎁 Введи промокод\n\nНапиши код (например, ABC12345):")
                        waiting_for_question[cid] = False
                    
                    elif text == "👥 Рефералы":
                        referral_system(cid)
                    
                    elif text == "🔗 Реферальная система":
                        referral_system(cid)
                    
                    elif text == "📤 Пригласить друга":
                        invite_friend(cid)
                    
                    elif text == "❓ Помощь":
                        send_msg(cid, "📋 ПОМОЩЬ\n\n• 👤 Профиль — баланс и подписка\n• 🛒 Магазин — купить кристаллы или подписку\n• 🎁 Промокод — активировать бонус\n• 👥 Рефералы — приглашай друзей и получай 50 кристаллов\n• ✨ Задать вопрос — спросить у нейросети\n\nПодписки дают безлимит на вопросы!")
                    
                    elif text == "👑 Админ панель" and is_admin(cid):
                        admin_panel(cid)
                        waiting_for_question[cid] = False
                    
                    elif text == "🎟 Создать промокод" and is_admin(cid):
                        send_msg(cid, "🎟 Создание промокода\n\nВведи количество кристаллов (например: 50):")
                        admin_state[cid] = "awaiting_crystals"
                        waiting_for_question[cid] = False
                    
                    elif text == "📊 Статистика" and is_admin(cid):
                        total_users, total_crystals, total_requests = get_stats()
                        send_msg(cid, f"📊 СТАТИСТИКА\n\n👥 Пользователей: {total_users}\n💎 Всего кристаллов: {total_crystals}\n📝 Запросов: {total_requests}")
                        waiting_for_question[cid] = False
                    
                    elif text == "📋 Список промокодов" and is_admin(cid):
                        if not promocodes:
                            send_msg(cid, "📭 Нет активных промокодов")
                        else:
                            msg = "📋 Активные промокоды:\n\n"
                            for code, data in promocodes.items():
                                used = len(data["used_by"])
                                total = used + data["uses_left"]
                                msg += f"{code} — {data['crystals']} кристаллов (осталось: {data['uses_left']}/{total})\n"
                            send_msg(cid, msg)
                        waiting_for_question[cid] = False
                    
                    elif text == "🗑 Удалить промокод" and is_admin(cid):
                        send_msg(cid, "🗑 Удаление промокода\n\nВведи код промокода для удаления:")
                        admin_state[cid] = "awaiting_delete"
                        waiting_for_question[cid] = False
                    
                    elif text == "🔙 Назад в меню":
                        waiting_for_question[cid] = False
                        main_menu(cid)
                    
                    elif cid in admin_state:
                        if admin_state[cid] == "awaiting_crystals":
                            try:
                                crystals = int(text)
                                if crystals > 0:
                                    admin_state[cid] = {"step": "awaiting_limit", "crystals": crystals}
                                    send_msg(cid, "🎟 Лимит использований\n\nСколько человек смогут активировать этот промокод?\n\nНапример: 200")
                                else:
                                    send_msg(cid, "❌ Количество кристаллов должно быть больше 0")
                                    admin_state.pop(cid, None)
                            except:
                                send_msg(cid, "❌ Введи число (например: 50)")
                                admin_state.pop(cid, None)
                            continue
                        
                        elif isinstance(admin_state[cid], dict) and admin_state[cid].get("step") == "awaiting_limit":
                            try:
                                limit = int(text)
                                if limit > 0:
                                    crystals = admin_state[cid]["crystals"]
                                    code = create_promo(crystals, limit)
                                    send_msg(cid, f"✅ Промокод создан!\n\nКод: {code}\nКристаллов: {crystals}\nЛимит использований: {limit}\n\nОтправь этот код пользователям!")
                                else:
                                    send_msg(cid, "❌ Лимит должен быть больше 0")
                            except:
                                send_msg(cid, "❌ Введи число (например: 200)")
                            admin_state.pop(cid, None)
                            continue
                        
                        elif admin_state[cid] == "awaiting_delete":
                            if delete_promo(text):
                                send_msg(cid, f"✅ Промокод {text} удалён")
                            else:
                                send_msg(cid, f"❌ Промокод {text} не найден")
                            admin_state.pop(cid, None)
                            continue
                    
                    elif cid in waiting_for_question and waiting_for_question[cid]:
                        waiting_for_question[cid] = False
                        send_action(cid, "typing")
                        time.sleep(1)
                        answer = ask_ai(text, cid)
                        send_msg(cid, answer)
                        
                        user = get_user(cid)
                        if not has_unlimited(cid):
                            new_count = user.get("msg_count", 0) + 1
                            update_user(cid, "msg_count", new_count)
                            if new_count % 5 == 0:
                                send_msg(cid, f"💎 Напоминание: у тебя {user['crystals']} кристаллов\n1 вопрос = 1 кристалл")
                        continue
                    
                    elif text and not text.startswith("/") and text not in ["👤 Профиль", "🛒 Магазин", "✨ Задать вопрос", "🎁 Промокод", "👥 Рефералы", "🔗 Реферальная система", "📤 Пригласить друга", "❓ Помощь", "👑 Админ панель", "🎟 Создать промокод", "📊 Статистика", "📋 Список промокодов", "🗑 Удалить промокод", "🔙 Назад в меню"]:
                        if len(text) == 8 and text.upper().isalnum():
                            result = use_promo(cid, text)
                            send_msg(cid, result)
                        else:
                            if cid not in waiting_for_question or not waiting_for_question[cid]:
                                send_action(cid, "typing")
                                time.sleep(1)
                                answer = ask_ai(text, cid)
                                send_msg(cid, answer)
                                
                                user = get_user(cid)
                                if not has_unlimited(cid):
                                    new_count = user.get("msg_count", 0) + 1
                                    update_user(cid, "msg_count", new_count)
                                    if new_count % 5 == 0:
                                        send_msg(cid, f"💎 Напоминание: у тебя {user['crystals']} кристаллов\n1 вопрос = 1 кристалл")

    except Exception as e:
        print(f"Ошибка: {e}")
    time.sleep(0.3)