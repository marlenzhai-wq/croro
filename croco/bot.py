# -*- coding: utf-8 -*-
import json
import os
import random
from threading import Timer  # Таймер үшін қажетті класс

import telebot
from telebot import types

from kiyin_sozder import KIYIN_SOZDER
from termin_sozder import TERMIN_SOZDER
from memleket_sozder import MEMLEKET_SOZDER


def _unique_preserve_order(items):
    """Рет сақтай отырып қайталанбастарды алып тастайды (регистр ескерілмейді)."""
    seen = set()
    out = []
    for w in items:
        if not isinstance(w, str):
            continue
        s = w.strip()
        if not s:
            continue
        key = s.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(s)
    return out


def _resolve_bot_token():
    """1) TELEGRAM_BOT_TOKEN орта айнымалысы 2) жоба қалтасындағы .env 3) telegram_token.txt"""
    token = (os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip()
    if token:
        return token

    base = os.path.dirname(os.path.abspath(__file__))

    env_path = os.path.join(base, ".env")
    if os.path.isfile(env_path):
        with open(env_path, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if key in ("TELEGRAM_BOT_TOKEN", "BOT_TOKEN", "TOKEN") and val:
                    return val

    token_file = os.path.join(base, "telegram_token.txt")
    if os.path.isfile(token_file):
        with open(token_file, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if line and not line.startswith("#"):
                    return line

    return None


TOKEN = _resolve_bot_token()
if not TOKEN:
    raise SystemExit(
        "Токен табылмады. Төмендегілердің біреуін жасаңыз:\n"
        "• Орта айнымалы: TELEGRAM_BOT_TOKEN (Python іске қосылған терминалда орнатылған болуы керек)\n"
        "• Немесе жоба қалтасында .env файлы: TELEGRAM_BOT_TOKEN=сіздің_токеніңіз\n"
        "• Немесе telegram_token.txt — бір жолға тек токенді жазыңыз"
    )

bot = telebot.TeleBot(TOKEN)

# Негізгі сөздік: алдымен sozder_data.py, болмаса words_base.txt
try:
    from sozder_data import SOZDER as _BASE_SOZDER
except Exception:
    _BASE_SOZDER = []
    _wf = os.path.join(os.path.dirname(__file__), "words_base.txt")
    if os.path.isfile(_wf):
        with open(_wf, encoding="utf-8") as _f:
            _BASE_SOZDER = [ln.strip() for ln in _f if ln.strip() and not ln.strip().startswith("#")]

SOZDER = _unique_preserve_order(
    list(_BASE_SOZDER)
    + list(KIYIN_SOZDER)
    + list(TERMIN_SOZDER)
    + list(MEMLEKET_SOZDER)
)

SCORE_FILE = "croc_scores.json"


def load_scores():
    if os.path.exists(SCORE_FILE):
        with open(SCORE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_scores():
    global upaidar
    with open(SCORE_FILE, "w", encoding="utf-8") as f:
        json.dump(upaidar, f, ensure_ascii=False, indent=2)


upaidar = load_scores()
oyyn_basyldy = {}
sozdik = {}
adam = {}
timers = {}


def уакыт_бытты(group_id):
    """10 минут ішінде сөз табылмаса, ойынды автоматты түрде аяқтайтын функция"""
    if oyyn_basyldy.get(group_id):
        oyyn_basyldy[group_id] = False
        жасырылған_сөз = sozdik.get(group_id, "белгісіз")
        try:
            bot.send_message(
                group_id, 
                f"⏰ <b>Уақыт бітті! (10 минут)</b>\n"
                f"Ешкім сөзді таба алмады. Жасырылған сөз: <b>{жасырылған_сөз}</b> 🐊\n"
                f"Жаңа ойын бастау үшін /play деп жазыңыз.",
                parse_mode="HTML"
            )
        except Exception as e:
            print(f"Хабарлама жіберу қатесі: {e}")


def таймерді_қосу(group_id):
    """Ескі таймер болса өшіріп, жаңа 10 минуттық таймерді іске қосады"""
    if group_id in timers:
        timers[group_id].cancel()
    
    # 600 секунд = 10 минут
    t = Timer(600.0, уакыт_бытты, args=[group_id])
    timers[group_id] = t
    t.start()


@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "🐊 Сәлем! Бұл — 'Қолтырауын' ойыны!\n"
        "/play деп жаз да ойынды баста 🎯",
    )


@bot.message_handler(commands=["play"])
def play(message):
    group_id = str(message.chat.id)

    if oyyn_basyldy.get(group_id):
        bot.send_message(group_id, "Ойын қазір жүріп жатыр 😅")
        return

    player = message.from_user
    oyyn_basyldy[group_id] = True
    adam[group_id] = player.id
    soz = random.choice(SOZDER)
    sozdik[group_id] = soz

    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("🟩 Сөзді көру", callback_data=f"show_{group_id}"),
        types.InlineKeyboardButton("🔁 Ауыстыру", callback_data=f"change_{group_id}"),
    )

    profile_link = f'<a href="tg://user?id={player.id}">{player.first_name}</a>'
    bot.send_message(group_id, f"🐊 {profile_link} қолтырауын!\n⏱ Сөзді түсіндіруге 10 минут бар!", parse_mode="HTML", reply_markup=markup)
    
    # Ойын басталғанда таймерді іске қосамыз
    таймерді_қосу(group_id)


@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    try:
        data = call.data
        user_id = call.from_user.id

        if "show_" in data:
            group_id = data.split("_")[1]
            if adam.get(group_id) == user_id:
                word = sozdik[group_id]
                bot.answer_callback_query(call.id, f"🟩 Сөз: {word}", show_alert=True)
            else:
                bot.answer_callback_query(call.id, "Бұл сенің ойының емес 😅", show_alert=True)

        elif "change_" in data:
            group_id = data.split("_")[1]
            if adam.get(group_id) == user_id:
                new_word = random.choice(SOZDER)
                sozdik[group_id] = new_word
                bot.answer_callback_query(call.id, f"🔁 Жаңа сөз: {new_word}", show_alert=True)
            else:
                bot.answer_callback_query(call.id, "Сен қолтырауын емессің 😅", show_alert=True)

    except Exception as e:
        print("⚠️ Callback қатесі:", e)


@bot.message_handler(commands=["stop"])
def stop(message):
    group_id = str(message.chat.id)
    if not oyyn_basyldy.get(group_id):
        bot.send_message(group_id, "Қазір ойын жоқ 😅")
        return
    oyyn_basyldy[group_id] = False
    if group_id in timers:
        timers[group_id].cancel()
    bot.send_message(group_id, "Ойын тоқтатылды 🛑 \n жаңа ойын бастау үшін /play деп жаз")


@bot.message_handler(commands=["stats"])
def stats(message):
    group_id = str(message.chat.id)
    if group_id not in upaidar or len(upaidar[group_id]) == 0:
        bot.send_message(group_id, "Әзірге ешкім ұпай жинаған жоқ 😅")
        return
    scores = sorted(upaidar[group_id].items(), key=lambda x: x[1], reverse=True)
    text = "🏆 <b>Ұпайлар:</b>\n\n"
    for i, (name, score) in enumerate(scores, start=1):
        text += f"{i}. {name} — {score} ұпай\n"
    bot.send_message(group_id, text, parse_mode="HTML")


@bot.message_handler(func=lambda msg: True)
def guess(message):
    group_id = str(message.chat.id)
    if not oyyn_basyldy.get(group_id):
        return

    if group_id not in sozdik:
        return

    soz = sozdik[group_id]
    text = message.text.lower().strip()

    if message.from_user.id == adam[group_id] and text == soz.lower():
        oyyn_basyldy[group_id] = False
        if group_id in timers:
            timers[group_id].cancel()
        name = f'<a href="tg://user?id={message.from_user.id}">{message.from_user.first_name}</a>'
        bot.send_message(
            group_id,
            f"🐊 {name} сөзді айтып қойды!\n❌ Ойын тоқтады 🛑",
            parse_mode="HTML",
        )
        return

    if message.from_user.id != adam[group_id] and text == soz.lower():
        winner = message.from_user
        name = f'<a href="tg://user?id={winner.id}">{winner.first_name}</a>'
        bot.send_message(
            group_id,
            f"🎉 {name} дұрыс тапты!\nСөз: <b>{soz}</b>",
            parse_mode="HTML",
        )

        if group_id not in upaidar:
            upaidar[group_id] = {}
        if winner.first_name not in upaidar[group_id]:
            upaidar[group_id][winner.first_name] = 0
        upaidar[group_id][winner.first_name] += 1
        save_scores()

        # Біреу сөзді тапқанда ескі таймерді тоқтатамыз
        if group_id in timers:
            timers[group_id].cancel()

        adam[group_id] = winner.id
        sozdik[group_id] = random.choice(SOZDER)

        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("🟩 Сөзді көру", callback_data=f"show_{group_id}"),
            types.InlineKeyboardButton("🔁 Ауыстыру", callback_data=f"change_{group_id}"),
        )

        bot.send_message(
            group_id,
            f"🐊 Енді жаңа қолтырауын — {name}!\n⏱ Жаңа 10 минуттық таймер басталды!",
            parse_mode="HTML",
            reply_markup=markup,
        )
        
        # Келесі адам үшін жаңа таймер қосамыз
        # (Егер жаңа адамға көшкенде таймердің басынан басталғанын қаласаңыз)
        таймерді_қосу(group_id)


if __name__ == "__main__":
    bot.infinity_polling(skip_pending=True)
