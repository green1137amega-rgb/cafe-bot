import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import socket
from datetime import datetime
import time
import os
import requests

# ===== НАСТРОЙКИ =====
BOT_TOKEN = os.environ.get('BOT_TOKEN')  # Токен из переменных окружения
SERVICE_FEE_PERCENT = 10

# Принтер (будет недоступен на Render)
PRINTER_IP = "192.168.0.109"  # Не будет работать на Render
PRINTER_PORT = 9100

# Валюта
CURRENCY = "somoni"
CURRENCY_SYMBOL = "som"

# Poster (если есть)
USE_POSTER = False
# =====================

# Хранилища
carts = {}
user_tables = {}

bot = telebot.TeleBot(BOT_TOKEN)

def to_translit(text):
    mapping = {
        'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd',
        'е': 'e', 'ё': 'yo', 'ж': 'zh', 'з': 'z', 'и': 'i',
        'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n',
        'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't',
        'у': 'u', 'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch',
        'ш': 'sh', 'щ': 'sch', 'ъ': '', 'ы': 'y', 'ь': '',
        'э': 'e', 'ю': 'yu', 'я': 'ya',
        'А': 'A', 'Б': 'B', 'В': 'V', 'Г': 'G', 'Д': 'D',
        'Е': 'E', 'Ё': 'Yo', 'Ж': 'Zh', 'З': 'Z', 'И': 'I',
        'Й': 'Y', 'К': 'K', 'Л': 'L', 'М': 'M', 'Н': 'N',
        'О': 'O', 'П': 'P', 'Р': 'R', 'С': 'S', 'Т': 'T',
        'У': 'U', 'Ф': 'F', 'Х': 'H', 'Ц': 'Ts', 'Ч': 'Ch',
        'Ш': 'Sh', 'Щ': 'Sch', 'Ъ': '', 'Ы': 'Y', 'Ь': '',
        'Э': 'E', 'Ю': 'Yu', 'Я': 'Ya'
    }
    result = ''
    for char in text:
        result += mapping.get(char, char)
    return result

def print_to_printer(order_text, table_number):
    """Печать на принтере (на Render не работает)"""
    print(f"Заказ для столика {table_number}: {order_text}")
    return True  # Имитируем успех

# Меню (такое же как раньше)
MENU = {
    "🥣 СУПЫ": {
        "Тыквенный крем-суп": {"price": 28, "weight": "250/70г", "code": "soup1"},
        "Грибной крем-суп": {"price": 39, "weight": "250/70г", "code": "soup2"},
        "Рисовый суп с фрикадельками": {"price": 23, "weight": "250г", "code": "soup3"},
        "Куриный суп с лапшой": {"price": 20, "weight": "250г", "code": "soup4"},
        "Том ям": {"price": 78, "weight": "250г", "code": "soup5"}
    },
    "🍖 ГОРЯЧЕЕ": {
        "Корейка из баранины": {"price": 66, "weight": "200г", "code": "hot1"},
        "Запечённая курица": {"price": 39, "weight": "330г", "code": "hot2"},
        "Бефстроганов с говядиной": {"price": 48, "weight": "350/70г", "code": "hot3"},
        "Бефстроганов с курицей": {"price": 42, "weight": "350/70г", "code": "hot4"},
        "Шницель говяжий": {"price": 55, "weight": "200/50/30г", "code": "hot5"},
        "Шницель куриный": {"price": 46, "weight": "260/50/30г", "code": "hot6"},
        "Стейк из куриного бедра": {"price": 45, "weight": "200/50г", "code": "hot7"},
        "Цыплёнок табака": {"price": 55, "weight": "", "code": "hot8"},
        "Цыплёнок в орехо-сливочном соусе": {"price": 69, "weight": "", "code": "hot9"},
        "Стейк из форели": {"price": 65, "weight": "200/50/30г", "code": "hot10"},
        "Стейк из лосося": {"price": 77, "weight": "150/50/30г", "code": "hot11"},
        "Телятина с грибами": {"price": 68, "weight": "300г", "code": "hot12"},
        "Стейк миньон": {"price": 35, "weight": "100г", "code": "hot13"}
    },
    "🥗 САЛАТЫ": {
        "Греческий": {"price": 35, "weight": "250г", "code": "sal1"},
        "Цезарь с курицей": {"price": 38, "weight": "385г", "code": "sal2"},
        "Цезарь с креветками": {"price": 40, "weight": "385г", "code": "sal3"},
        "Тайский": {"price": 40, "weight": "352г", "code": "sal4"},
        "Хрустящие баклажаны": {"price": 40, "weight": "385г", "code": "sal5"},
        "Капрезе": {"price": 42, "weight": "285г", "code": "sal6"}
    },
    "🍝 ПАСТА": {
        "Спагетти болоньезе": {"price": 52, "weight": "370г", "code": "pasta1"},
        "Альфредо с курицей": {"price": 55, "weight": "350г", "code": "pasta2"},
        "Карбонара с креветками": {"price": 48, "weight": "270г", "code": "pasta3"},
        "Спагетти с белыми грибами": {"price": 35, "weight": "270г", "code": "pasta4"}
    },
    "🍔 БУРГЕРЫ": {
        "Бургер Мускат": {"price": 65, "weight": "480г", "code": "burg1"},
        "Бургер куриный": {"price": 55, "weight": "480г", "code": "burg2"},
        "Мини-бургеры": {"price": 35, "weight": "380г", "code": "burg3"}
    },
    "🍟 ЗАКУСКИ": {
        "Картошка фри": {"price": 20, "weight": "200г", "code": "snack1"},
        "Картофель по-деревенски": {"price": 20, "weight": "200г", "code": "snack2"},
        "Овощи гриль": {"price": 25, "weight": "200г", "code": "snack3"},
        "Рис с овощами": {"price": 15, "weight": "180г", "code": "snack4"},
        "Картофельное пюре": {"price": 15, "weight": "150г", "code": "snack5"},
        "Наггетсы": {"price": 20, "weight": "120г", "code": "snack6"},
        "Сырные палочки": {"price": 20, "weight": "170г", "code": "snack7"},
        "Баклажаны пармеджано": {"price": 32, "weight": "280г", "code": "snack8"}
    },
    "🥫 СОУСЫ": {
        "Кетчуп": {"price": 6, "weight": "50г", "code": "sauce1"},
        "Сырный": {"price": 6, "weight": "50г", "code": "sauce2"},
        "Чесночный": {"price": 6, "weight": "50г", "code": "sauce3"},
        "Сацебели": {"price": 6, "weight": "50г", "code": "sauce4"},
        "Тартар": {"price": 6, "weight": "50г", "code": "sauce5"}
    },
    "🍳 ЗАВТРАКИ": {
        "Английский завтрак": {"price": 40, "weight": "400г", "code": "break1"},
        "Сырники": {"price": 35, "weight": "450г", "code": "break2"},
        "Скрэмбл": {"price": 32, "weight": "350г", "code": "break3"},
        "Шакшука": {"price": 29, "weight": "600г", "code": "break4"},
        "Блинчики со сметаной": {"price": 13, "weight": "380г", "code": "break5"},
        "Блинчики с нутеллой": {"price": 13, "weight": "380г", "code": "break6"},
        "Каша овсяная": {"price": 23, "weight": "500г", "code": "break7"},
        "Каша рисовая": {"price": 28, "weight": "400г", "code": "break8"}
    }
}

ITEM_BY_CODE = {}
for cat, items in MENU.items():
    for name, data in items.items():
        ITEM_BY_CODE[data['code']] = {
            "name": name,
            "category": cat,
            "price": data["price"],
            "weight": data["weight"]
        }

def get_main_keyboard():
    keyboard = InlineKeyboardMarkup(row_width=2)
    buttons = []
    for category in MENU.keys():
        cat_code = f"cat_{category[:10].replace(' ', '_')}"
        buttons.append(InlineKeyboardButton(category, callback_data=cat_code))
    keyboard.add(*buttons)
    keyboard.add(InlineKeyboardButton("🛒 Корзина", callback_data="cart"))
    keyboard.add(InlineKeyboardButton("📋 Оформить", callback_data="checkout"))
    return keyboard

def get_items_keyboard(category):
    keyboard = InlineKeyboardMarkup(row_width=1)
    buttons = []
    for name, data in MENU[category].items():
        button_text = f"{name} - {data['price']} {CURRENCY_SYMBOL} ({data['weight']})"
        buttons.append(InlineKeyboardButton(button_text, callback_data=f"add_{data['code']}"))
    keyboard.add(*buttons)
    keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data="back"))
    return keyboard

def get_cart_keyboard():
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(InlineKeyboardButton("🗑 Очистить", callback_data="clear_cart"))
    keyboard.add(InlineKeyboardButton("📋 Оформить", callback_data="checkout"))
    keyboard.add(InlineKeyboardButton("◀️ Меню", callback_data="back"))
    return keyboard

@bot.message_handler(commands=['start'])
def start(message):
    text = """
🍽️ <b>Добро пожаловать в кафе Мускат!</b>

📋 <b>Как сделать заказ:</b>
1. Выберите блюда из меню
2. Добавьте их в корзину
3. Нажмите "Оформить заказ"

💰 <b>Оплата:</b>
- Заказ + 10% сервисный сбор
- Валюта: somoni
- Оплата в кафе после получения

Приятного аппетита! 🍴
"""
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=get_main_keyboard())

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    user_id = call.from_user.id
    data = call.data
    
    if data == "back":
        bot.edit_message_text("📋 Меню:", call.message.chat.id, call.message.message_id, reply_markup=get_main_keyboard())
    
    elif data == "cart":
        show_cart(call)
    
    elif data == "clear_cart":
        carts[user_id] = []
        bot.answer_callback_query(call.id, "Корзина очищена!")
        show_cart(call)
    
    elif data == "checkout":
        checkout(call)
    
    elif data.startswith("cat_"):
        for category in MENU.keys():
            cat_code = f"cat_{category[:10].replace(' ', '_')}"
            if cat_code == data:
                bot.edit_message_text(f"📋 {category}\nВыберите блюдо:", call.message.chat.id, call.message.message_id, reply_markup=get_items_keyboard(category))
                break
    
    elif data.startswith("add_"):
        code = data[4:]
        if code in ITEM_BY_CODE:
            item = ITEM_BY_CODE[code]
            if user_id not in carts:
                carts[user_id] = []
            carts[user_id].append(item)
            total_items = len(carts[user_id])
            bot.answer_callback_query(call.id, f"✅ {item['name']} добавлен! (Всего: {total_items})")

def show_cart(call):
    user_id = call.from_user.id
    cart = carts.get(user_id, [])
    
    if not cart:
        bot.edit_message_text("🛒 Корзина пуста!\nДобавьте блюда из меню.", call.message.chat.id, call.message.message_id, reply_markup=get_main_keyboard())
        return
    
    total = sum(item["price"] for item in cart)
    service_fee = int(total * SERVICE_FEE_PERCENT / 100)
    final_total = total + service_fee
    
    text = "🛒 <b>ВАША КОРЗИНА</b>\n\n"
    for i, item in enumerate(cart, 1):
        text += f"{i}. {item['name']} - {item['price']} {CURRENCY_SYMBOL}\n"
    
    text += f"\n{'─'*30}\n"
    text += f"💰 Сумма: {total} {CURRENCY_SYMBOL}\n"
    text += f"🧾 Сервисный сбор (10%): {service_fee} {CURRENCY_SYMBOL}\n"
    text += f"💵 <b>ИТОГО: {final_total} {CURRENCY_SYMBOL}</b>"
    
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode="HTML", reply_markup=get_cart_keyboard())

def checkout(call):
    user_id = call.from_user.id
    cart = carts.get(user_id, [])
    
    if not cart:
        bot.answer_callback_query(call.id, "Корзина пуста!")
        return
    
    total = sum(item["price"] for item in cart)
    service_fee = int(total * SERVICE_FEE_PERCENT / 100)
    final_total = total + service_fee
    
    order_text = f"ЗАКАЗ ОТ @{call.from_user.username or call.from_user.first_name}\n\n"
    for item in cart:
        order_text += f"• {item['name']} - {item['price']} {CURRENCY_SYMBOL}\n"
    order_text += f"\nСумма: {total} {CURRENCY_SYMBOL}\nСбор 10%: {service_fee} {CURRENCY_SYMBOL}\nИТОГО: {final_total} {CURRENCY_SYMBOL}"
    
    # Отправляем в Telegram и логируем
    print(f"НОВЫЙ ЗАКАЗ: {order_text}")
    
    bot.send_message(call.message.chat.id, f"✅ <b>ЗАКАЗ ПРИНЯТ!</b>\n\n{order_text}\n\nСкоро приступим к приготовлению. Приятного аппетита! 🍽️", parse_mode="HTML")
    carts[user_id] = []

@bot.message_handler(func=lambda message: True)
def unknown(message):
    bot.send_message(message.chat.id, "Используйте кнопки меню для заказа.", reply_markup=get_main_keyboard())

if __name__ == "__main__":
    print("Бот запущен!")
    bot.infinity_polling()