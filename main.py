
import os
import re
import time
import subprocess
import datetime
import ctypes
from urllib.parse import quote_plus

import numpy as np
import sounddevice as sd
import speech_recognition as sr
import pyttsx3


# =============== НАСТРОЙКИ ===============

MICROPHONE_ID = 1
SAMPLE_RATE = 16000
BLOCK_SIZE = 1600

SILENCE_DURATION = 1.3
MAX_RECORD_SECONDS = 15
WAIT_FOR_SPEECH = 10

pending_action = None
sleep_mode = False

recognizer = sr.Recognizer()
engine = pyttsx3.init()
engine.setProperty("rate", 175)


# =============== ГОЛОС ===============

def speak(text):
    print("JARVIS:", text)
    engine.say(text)
    engine.runAndWait()


# =============== ЯНДЕКС БРАУЗЕР ===============

YANDEX_PATHS = [
    os.path.expandvars(
        r"%LOCALAPPDATA%\Yandex\YandexBrowser\Application\browser.exe"
    ),
    r"C:\Program Files\Yandex\YandexBrowser\Application\browser.exe",
    r"C:\Program Files (x86)\Yandex\YandexBrowser\Application\browser.exe"
]


def find_yandex():
    for path in YANDEX_PATHS:
        if os.path.isfile(path):
            return path
    return None


def open_site(url):
    browser = find_yandex()

    if browser:
        subprocess.Popen([browser, url])
    else:
        speak("Яндекс Браузер не найден.")


def open_yandex():
    open_site("https://ya.ru")
    speak("Открываю Яндекс.")


def open_chatgpt():
    open_site("https://chatgpt.com")
    speak("Открываю ChatGPT.")


# =============== ЯНДЕКС МУЗЫКА ===============

def find_music_shortcut():
    folders = [
        os.path.join(
            os.environ.get("APPDATA", ""),
            "Microsoft", "Windows", "Start Menu", "Programs"
        ),
        os.path.join(
            os.environ.get("PROGRAMDATA", ""),
            "Microsoft", "Windows", "Start Menu", "Programs"
        )
    ]

    for folder in folders:
        if not os.path.isdir(folder):
            continue

        for root, dirs, files in os.walk(folder):
            for file in files:
                name = file.lower()

                if file.endswith(".lnk") and (
                    "яндекс музыка" in name
                    or "yandex music" in name
                    or "yandexmusic" in name
                ):
                    return os.path.join(root, file)

    return None


def open_music():
    shortcut = find_music_shortcut()

    if shortcut:
        os.startfile(shortcut)
    else:
        open_site("https://music.yandex.ru")

    speak("Открываю Яндекс Музыку.")


# =============== УПРАВЛЕНИЕ МУЗЫКОЙ ===============

def media_key(key):
    try:
        KEYEVENTF_KEYUP = 0x0002

        ctypes.windll.user32.keybd_event(key, 0, 0, 0)
        time.sleep(0.08)
        ctypes.windll.user32.keybd_event(
            key, 0, KEYEVENTF_KEYUP, 0
        )

        return True

    except Exception as error:
        print("Ошибка управления музыкой:", error)
        return False


def music_play():
    media_key(0xB3)
    speak("Отправила команду воспроизведения.")


def music_pause():
    media_key(0xB3)
    speak("Отправила команду паузы.")


def music_next():
    media_key(0xB0)
    speak("Переключаю следующий трек.")


def music_previous():
    media_key(0xB1)
    speak("Переключаю предыдущий трек.")


# =============== TELEGRAM И DISCORD ===============

def open_telegram():
    try:
        os.startfile("tg://")
    except Exception:
        open_site("https://web.telegram.org")


def open_discord():
    try:
        os.startfile("discord://")
    except Exception:
        open_site("https://discord.com/app")


# =============== НОРМАЛИЗАЦИЯ ===============

def normalize(text):
    text = text.lower().replace("ё", "е")
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    text = re.sub(r"^джарвис\s*", "", text)
    text = re.sub(r"^jarvis\s*", "", text)

    replacements = {
        "телеграмм": "telegram",
        "телеграм": "telegram",
        "телега": "telegram",
        "дискорд": "discord",
        "дискорт": "discord",
        "ютуб": "youtube",
        "чат гпт": "chatgpt",
        "чатгпт": "chatgpt",
    }

    for old, new in replacements.items():
        text = re.sub(rf"\b{re.escape(old)}\b", new, text)

    return text.strip()


# =============== МИКРОФОН ===============

def listen():
    print("\nСлушаю...")

    try:
        audio_blocks = []
        silence_blocks = 0
        speech_started = False
        start_time = time.time()

        with sd.InputStream(
            device=MICROPHONE_ID,
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="int16",
            blocksize=BLOCK_SIZE
        ) as stream:

            noise_samples = []

            for _ in range(10):
                data, _ = stream.read(BLOCK_SIZE)
                noise_samples.append(np.abs(data).mean())

            noise_level = np.mean(noise_samples)
            threshold = max(noise_level * 2.0, 180)

            while True:
                data, _ = stream.read(BLOCK_SIZE)
                volume = np.abs(data).mean()

                audio_blocks.append(data.copy())

                if volume > threshold:
                    speech_started = True
                    silence_blocks = 0
                elif speech_started:
                    silence_blocks += 1

                if not speech_started and time.time() - start_time > WAIT_FOR_SPEECH:
                    return ""

                if speech_started and silence_blocks * (BLOCK_SIZE / SAMPLE_RATE) >= SILENCE_DURATION:
                    break

                if time.time() - start_time > MAX_RECORD_SECONDS:
                    break

        if not speech_started:
            return ""

        audio_data = np.concatenate(audio_blocks)
        audio = sr.AudioData(audio_data.tobytes(), SAMPLE_RATE, 2)

        try:
            text = recognizer.recognize_google(
                audio, language="ru-RU"
            )

            print("Ты:", text)
            result = normalize(text)
            print("Команда:", result)

            return result

        except sr.UnknownValueError:
            print("Речь не распознана.")
            return ""

        except sr.RequestError:
            speak("Нет соединения с сервисом распознавания.")
            return ""

    except Exception as error:
        print("Ошибка микрофона:", error)
        return ""


# =============== ЗАКРЫТИЕ ПРОГРАММ ===============

def close_process(process):
    try:
        subprocess.run(
            ["taskkill", "/IM", process, "/T"],
            capture_output=True,
            text=True
        )
    except Exception as error:
        print(error)


def close_telegram():
    close_process("Telegram.exe")
    close_process("TelegramDesktop.exe")
    speak("Закрываю Telegram.")


def close_notepad():
    close_process("notepad.exe")
    speak("Закрываю блокнот.")


def close_calculator():
    close_process("CalculatorApp.exe")
    close_process("Calculator.exe")
    speak("Закрываю калькулятор.")


# =============== ПОДТВЕРЖДЕНИЕ ===============

def confirm(action):
    global pending_action
    pending_action = action
    speak("Подтверди действие. Скажи да или нет.")


# =============== КОМАНДЫ ===============

def execute_command(command):
    global pending_action, sleep_mode

    if not command:
        return True

    # ПОДТВЕРЖДЕНИЕ
    if pending_action:

        if command in ["да", "подтверждаю"]:
            action = pending_action
            pending_action = None

            if action == "shutdown":
                speak("Компьютер выключится через 30 секунд.")
                subprocess.run(["shutdown", "/s", "/t", "30"])

            elif action == "restart":
                speak("Компьютер перезагрузится через 30 секунд.")
                subprocess.run(["shutdown", "/r", "/t", "30"])

            elif action == "close_browser":
                close_process("browser.exe")
                speak("Закрываю Яндекс Браузер.")

            return True

        if command in ["нет", "отмена", "отмени"]:
            pending_action = None
            speak("Действие отменено.")
            return True

        speak("Скажи да или нет.")
        return True

    # ОТМЕНА ВЫКЛЮЧЕНИЯ
    if "отмени выключение" in command or "отмени перезагрузку" in command:
        subprocess.run(["shutdown", "/a"])
        speak("Отменяю запланированное действие.")
        return True

    # РЕЖИМ СНА
    if command in ["спи", "пауза", "отключи микрофон"]:
        sleep_mode = True
        speak("Перехожу в режим сна. Нажми Enter для пробуждения.")
        return True

    # МУЗЫКА: ОТКРЫТЬ
    if command == "открой музыку":
        open_music()
        return True

    # МУЗЫКА: СЛЕДУЮЩИЙ ТРЕК
    if command in [
        "следующая",
        "следующий",
        "следующий трек",
        "следующая песня",
        "дальше",
        "переключи",
        "переключи песню"
    ]:
        music_next()
        return True

    # МУЗЫКА: ПРЕДЫДУЩИЙ ТРЕК
    if command in [
        "предыдущая",
        "предыдущий",
        "предыдущий трек",
        "предыдущая песня",
        "назад"
    ]:
        music_previous()
        return True

    # МУЗЫКА: ВКЛЮЧИТЬ
    if command in [
        "включи музыку",
        "ключи музыку",
        "включи",
        "ключи",
        "запусти музыку",
        "начни музыку"
    ]:
        music_play()
        return True

    # МУЗЫКА: ПАУЗА
    if command in [
        "выключи музыку",
        "выключи",
        "останови музыку",
        "поставь музыку на паузу",
        "пауза"
    ]:
        music_pause()
        return True

    # МУЗЫКА: ПРОДОЛЖИТЬ
    if command in [
        "продолжи музыку",
        "продолжай музыку",
        "продолжи"
    ]:
        music_play()
        return True

    # ПРИВЕТСТВИЕ
    if any(x in command for x in ["привет", "здравствуй", "доброе утро"]):
        speak("Здравствуйте. Чем могу помочь?")
        return True

    # ВРЕМЯ
    if "который час" in command or command == "время":
        speak("Сейчас " + datetime.datetime.now().strftime("%H:%M"))
        return True

    # CHATGPT
    if any(x in command for x in [
        "открой chatgpt",
        "запусти chatgpt",
        "открой чат",
        "запусти чат",
        "открой нейросеть",
        "запусти нейросеть",
        "открой помощника",
        "запусти помощника"
    ]):
        open_chatgpt()
        return True

    # TELEGRAM
    if any(x in command for x in [
        "открой telegram",
        "открой телеграм",
        "запусти telegram",
        "запусти телеграм"
    ]):
        open_telegram()
        speak("Открываю Telegram.")
        return True

    # DISCORD
    if any(x in command for x in ["открой discord", "запусти discord"]):
        open_discord()
        speak("Открываю Discord.")
        return True

    # YOUTUBE
    if any(x in command for x in ["открой youtube", "запусти youtube"]):
        open_site("https://www.youtube.com")
        speak("Открываю YouTube.")
        return True

    # ЯНДЕКС
    if any(x in command for x in [
        "открой яндекс",
        "запусти яндекс",
        "открой гугл",
        "открой браузер"
    ]):
        open_yandex()
        return True

    # БЛОКНОТ
    if any(x in command for x in ["открой блокнот", "запусти блокнот"]):
        subprocess.Popen(["notepad.exe"])
        speak("Открываю блокнот.")
        return True

    # КАЛЬКУЛЯТОР
    if any(x in command for x in ["открой калькулятор", "запусти калькулятор"]):
        subprocess.Popen(["calc.exe"])
        speak("Открываю калькулятор.")
        return True

    # ПРОВОДНИК
    if any(x in command for x in ["открой проводник", "запусти проводник"]):
        subprocess.Popen(["explorer.exe"])
        speak("Открываю проводник.")
        return True

    # GITHUB
    if any(x in command for x in ["открой github", "открой гитхаб"]):
        open_site("https://github.com")
        speak("Открываю GitHub.")
        return True

    # ПОЧТА
    if any(x in command for x in ["открой почту", "открой gmail"]):
        open_site("https://mail.google.com")
        speak("Открываю почту.")
        return True

    # НАСТРОЙКИ
    if "открой настройки" in command:
        os.startfile("ms-settings:")
        speak("Открываю настройки.")
        return True

    # ЗАКРЫТИЕ TELEGRAM
    if any(x in command for x in ["закрой telegram", "закрой телеграм"]):
        close_telegram()
        return True

    # ЗАКРЫТИЕ БЛОКНОТА
    if "закрой блокнот" in command:
        close_notepad()
        return True

    # ЗАКРЫТИЕ КАЛЬКУЛЯТОРА
    if "закрой калькулятор" in command:
        close_calculator()
        return True

    # ЗАКРЫТИЕ БРАУЗЕРА
    if "закрой браузер" in command:
        confirm("close_browser")
        return True

    # ВЫКЛЮЧЕНИЕ
    if "выключи компьютер" in command or "выключи пк" in command:
        confirm("shutdown")
        return True

    # ПЕРЕЗАГРУЗКА
    if "перезагрузи компьютер" in command or "перезагрузи пк" in command:
        confirm("restart")
        return True

    # ПОИСК В ЯНДЕКСЕ
    search_phrases = [
        "найди информацию о",
        "поищи информацию о",
        "найди в интернете",
        "найди",
        "поищи"
    ]

    for phrase in search_phrases:
        if command.startswith(phrase):
            query = command[len(phrase):].strip()

            if query:
                url = "https://yandex.ru/search/?text=" + quote_plus(query)
                open_site(url)
                speak("Ищу в Яндексе.")
                return True

    # ВЫХОД
    if any(x in command for x in ["завершить работу", "выключи jarvis", "пока"]):
        speak("До свидания.")
        return False

    speak("Команда не распознана.")
    return True


# =============== ЗАПУСК ===============

def main():
    global sleep_mode

    if find_yandex():
        print("Яндекс Браузер найден.")
    else:
        print("Яндекс Браузер не найден.")

    speak("Джарвис запущен и готов к работе.")

    while True:
        if sleep_mode:
            input("Режим сна. Нажми Enter для пробуждения...")
            sleep_mode = False
            speak("Я снова слушаю.")
            continue

        command = listen()

        if not execute_command(command):
            break


if __name__ == "__main__":
    main()