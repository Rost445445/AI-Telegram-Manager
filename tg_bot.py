import os
import time
import json
import random
import requests
import urllib.parse
from google import genai
from dotenv import load_dotenv
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

# --- НАЛАШТУВАННЯ ---
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHANNEL_USERNAME = "@rinfauna_ua" # Назва твого каналу

# --- ФАЙЛ ПАМ'ЯТІ ---
HISTORY_FILE = "facts_history.txt"
HISTORY_LIMIT = 300 

client = genai.Client(api_key=GEMINI_API_KEY)

# --- РОБОТА З ПАМ'ЯТТЮ ---
def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip()]
    return []

def save_to_history(item_id):
    history = load_history()
    if item_id not in history:
        history.append(item_id)
        if len(history) > HISTORY_LIMIT:
            history = history[-HISTORY_LIMIT:]
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            for item in history:
                f.write(item + "\n")

# --- ДЖЕРЕЛО 1: REDDIT (ОСНОВНЕ) ---
def get_reddit_fact():
    # Налаштовуємо шанси випадіння (ваги)
    subreddits = ["Awwducational", "AIDKE", "natureisfuckinglit", "AnimalsBeingDerps"]
    weights = [0.80, 0.07, 0.07, 0.06]
    subreddit = random.choices(subreddits, weights=weights, k=1)[0]
    
    print(f"🌍 Шукаю контент на Reddit у спільноті: r/{subreddit}...")
    
    # Беремо найкращі пости за останній місяць (щоб не брати дуже старе)
    url = f"https://www.reddit.com/r/{subreddit}/top.json?t=all&limit=60"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) RinFaunaBot/3.0'}
    
    try:
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            print(f"❌ Помилка Reddit API: {response.status_code}")
            return None, None, None, None

        data = response.json()
        history = load_history()

        for post in data['data']['children']:
            post_data = post['data']
            post_id = post_data['id']
            title = post_data['title']
            image_url = post_data.get('url', '')

            if post_id in history:
                continue

            # Жорсткий фільтр на картинки
            is_image = image_url.endswith(('.jpg', '.jpeg', '.png')) or post_data.get('post_hint') == 'image'
            if is_image:
                print(f"✅ Знайдено новий пост з картинкою! ID: {post_id}")
                return post_id, title, image_url, subreddit
                
        print("⚠️ У цьому сабреддіті не знайдено нових постів із картинками.")
        return None, None, None, None
    except Exception as e:
        print(f"❌ Помилка підключення до Reddit: {e}")
        return None, None, None, None

# --- ГЕНЕРАЦІЯ ТЕКСТУ З REDDIT (GEMINI) ЗАЛЕЖНО ВІД САБРЕДДІТА ---
def translate_and_rewrite_reddit(english_title, subreddit):
    
    if subreddit == "Awwducational":
        prompt = f"""
        Ти — експерт-зоолог та креативний автор Telegram-каналу про тварин. 
        Ось цікавий науковий факт про тварину англійською мовою з Reddit: "{english_title}"
        Переклади цей факт українською та перефразуй його так, щоб він звучав захоплююче.
        Зроби з нього повноцінний короткий пост (2-3 речення) + 1-2 емодзі. Без markdown.
        """
    elif subreddit == "AIDKE":
        prompt = f"""
        Ти — експерт-зоолог. Користувач знайшов фото дуже дивної і рідкісної тварини. 
        Ось як вона підписана: "{english_title}"
        Твоє завдання: зрозуміти з опису, що це за тварина, і написати 1 вражаючий науковий факт про неї українською.
        Почни пост з інтриги (наприклад "Ви колись бачили таку істоту? Це..."). Об'єм: 2-3 речення, 1-2 емодзі. Без markdown.
        """
    else: # natureisfuckinglit або AnimalsBeingDerps
        prompt = f"""
        Ти — креативний автор розважального Telegram-каналу про тварин. 
        Ось опис кумедного або епічного моменту з твариною: "{english_title}"
        Напиши короткий, дотепний або захоплюючий коментар українською мовою до цієї ситуації. 
        Не вигадуй складних фактів, просто зроби так, щоб це було цікаво читати разом з фотографією.
        Об'єм: 1-2 речення, 1-2 емодзі. Без markdown.
        """

    try:
        response = client.models.generate_content(model='gemini-2.5-flash', contents=prompt)
        return response.text.strip()
    except Exception as e:
        print(f"❌ Помилка перекладу Gemini: {e}")
        return None

# --- ДЖЕРЕЛО 2: ВІКІПЕДІЯ (ЗАПАСНЕ) ---
def generate_animal_post_wiki():
    history = load_history()
    history_str = "\n- ".join(history[-40:]) if history else "Ще немає записів."

    prompt = f"""
    Ти — експерт-зоолог. Згенеруй один дуже цікавий, маловідомий факт про РЕАЛЬНУ тварину.
    ОСЬ СПИСОК ТВАРИН, ПРО ЯКИХ ТИ ВЖЕ ПИСАВ (НЕ ПОВТОРЮЙ ЇХ!):
    - {history_str}

    Твоя відповідь має складатися РІВНО З ТРЬОХ ЧАСТИН (кожна з нового рядка):
    Рядок 1: ТІЛЬКИ англійська назва тварини (наприклад: Barn owl).
    Рядок 2: Коротка назва тварини українською для пам'яті (наприклад: Сипуха).
    Рядок 3 і далі: Сам пост для Telegram українською мовою (3-4 захоплюючих речення, 1-2 емодзі, без markdown).
    """
    try:
        response = client.models.generate_content(model='gemini-2.5-flash', contents=prompt)
        parts = response.text.strip().split('\n', 2)
        if len(parts) >= 3:
            return parts[0].strip(), parts[1].strip(), parts[2].strip()
    except Exception as e:
        print(f"❌ Помилка генерації Вікіпедії: {e}")
    return None, None, None

def get_real_animal_image_wiki(animal_name):
    print(f"📸 Шукаю справжнє фото '{animal_name}' на Вікіпедії...")
    headers = {"User-Agent": "RinFaunaBot/3.0"}
    try:
        search_url = f"https://en.wikipedia.org/w/api.php?action=opensearch&search={urllib.parse.quote(animal_name)}&limit=1&format=json"
        search_res = requests.get(search_url, headers=headers).json()
        
        if len(search_res) > 1 and search_res[1]:
            exact_title = search_res[1][0]
            summary_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(exact_title)}"
            summary_res = requests.get(summary_url, headers=headers).json()
            
            if "originalimage" in summary_res:
                return summary_res["originalimage"]["source"]
            elif "thumbnail" in summary_res:
                return summary_res["thumbnail"]["source"]
    except Exception as e:
        print(f"❌ Помилка Вікіпедії: {e}")
    return None

# --- ЗАВАНТАЖЕННЯ І ВІДПРАВКА ---
def download_image(url):
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        res = requests.get(url, headers=headers)
        if res.status_code == 200:
            temp_filename = "temp_animal.jpg"
            with open(temp_filename, "wb") as f:
                f.write(res.content)
            return temp_filename
    except Exception as e:
        print(f"❌ Помилка завантаження фото: {e}")
    return None

def send_to_telegram(text, image_path):
    base_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"
    url = f"{base_url}/sendPhoto"
    
    with open(image_path, 'rb') as photo_file:
        files = {"photo": photo_file}
        payload = {"chat_id": CHANNEL_USERNAME, "caption": text}
        response = requests.post(url, data=payload, files=files)
        if response.status_code == 200:
            print("✅ Пост із фото опубліковано!")
            return True
        else:
            print(f"❌ Помилка Telegram: {response.text}")
            return False

# --- ОСНОВНА ЛОГІКА ТА СЕРВЕР ---
def main_logic():
    print("🌿 Починаю цикл генерації поста...")
    
    # 1. СПРОБА ВЗЯТИ З REDDIT
    post_id, eng_title, img_url, subreddit = get_reddit_fact()
    
    if post_id and img_url:
        print(f"Обробляю пост з r/{subreddit} через Gemini...")
        post_text = translate_and_rewrite_reddit(eng_title, subreddit)
        
        if post_text:
            img_path = download_image(img_url)
            if img_path:
                if send_to_telegram(post_text, img_path):
                    save_to_history(post_id) 
                os.remove(img_path)
                return 
            
    # 2. ЯКЩО REDDIT НЕ ЗНАЙШОВ НІЧОГО — ЗАПАСНА ВІКІПЕДІЯ
    print("🔄 Reddit не спрацював. Запускаю пошук через Вікіпедію...")
    for _ in range(5):
        eng_name, ukr_name, post_text = generate_animal_post_wiki()
        if eng_name and post_text:
            img_url = get_real_animal_image_wiki(eng_name)
            if img_url:
                img_path = download_image(img_url)
                if img_path:
                    if send_to_telegram(post_text, img_path):
                        save_to_history(ukr_name)
                    os.remove(img_path)
                    return 
            else:
                print("⚠️ Вікіпедія не дала фото. Спроба забракована, шукаю іншу тварину...")
                
    print("❌ Цикл пропущено. Не вдалося знайти контент із картинкою ні на Reddit, ні у Вікіпедії.")

class SimpleServer(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/plain; charset=utf-8')
        self.end_headers()
        self.wfile.write(b"RinFauna V7.0 (Smart AI & Reddit) is ALIVE!")

def run_web_server():
    port = int(os.getenv("PORT", 8080))
    httpd = HTTPServer(('0.0.0.0', port), SimpleServer)
    httpd.serve_forever()

def keep_alive():
    t = Thread(target=run_web_server)
    t.daemon = True
    t.start()

def run_bot():
    print("🤖 Бот-Зоолог V7.0 запущено! (Розумні промпти + Reddit + Вікіпедія)")
    keep_alive()
    
    # Запускаємо перший раз відразу
    main_logic()
    
    while True:
        # Інтервал 4 години (14400 секунд)
        print("⏳ Засинаю на 4 години...\n")
        time.sleep(14400)
        try:
            main_logic()
        except Exception as e:
            print(f"Критична помилка: {e}")

if __name__ == "__main__":
    run_bot()