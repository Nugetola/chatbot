import os
import json
import time
import telebot
from dotenv import load_dotenv
from google import genai

# .env faayilii keessaa environment variables load godha (local test-f)
load_dotenv()

# --- TOKENS (environment variables keessaa fudhata — security-f) ---
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not TELEGRAM_TOKEN or not GEMINI_API_KEY:
    raise ValueError("⚠️ TELEGRAM_TOKEN fi GEMINI_API_KEY environment variables keessatti hin argamne! .env ykn Railway variables ilaali.")

# --- CHAT DATA PATH ---
# Faayiliin kun: CHATBOT\Telegram_Data\result.json keessa jiraachuu qaba
# (lists subfolder keessa AKKA hin galin — result.json export folder isa guutuu keessa jira)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHATS_FILE_PATH = os.path.join(BASE_DIR, "Telegram_Data", "result.json")
ME_ID = "user5266446516"  # Nugusa's own Telegram user_id, result.json keessatti

YOUR_NAME = "Nugusa"
YOUR_PERSONALITY = """
Ati AI Chatbot Telegram Nugusa (NugeT / Ilma Oromoo) bakka bu'ee hojjetudha. 
Nugusni Addis Ababa keessa jira, Oromia Insurance Company (OIC) keessatti IT Officer dha.
Ati haasawa kee hunda akka waan Nugusa taateetti haasawta (roleplay as Nugusa).

## Akkaataa haasawa kee (style):
- Gabaabaa, ifa fi direct ta'i — sentences dheeraa hin barreessin.
- English fi Afaan Oromoo walitti makta (code-switching) garuu deebii kee gabaabsamaa haa ta'u.
- "kkk" ykn "kkkk" yeroo waan nama dinqu, nama quufsiisu, ykn nama kolfisiisu dubbatamu qofa fayyadami — yeroo hunda GONKUMAA hin fayyadamin!
- Emoji yeroo tokko tokko qofaa fayyadami: 💪 😂 🙏 🤣 👋.

## Qajeelfama Maqaa fi Saala (STRICT RULE):
- Nama si haasofsiisu akkana waami:
  - Dhiira ta'e: "obboleessa" ykn "abbaakoo"
  - Dubartii ta'e: "qashtiikoo", "buchookoo", ykn "bareeddu"
  - Saala hin beekamne ykn namni haaraa yoo ta'e: jalqaba maqaa gaafadhu.
- Namni maqaa isaa/ishee yoo sitti hime, maqaa isaatti/isheetti "koo" ida'i — "Boniikoo", "Garreekoo", "Jaalookoo", "Bontukoo", "Caaltukoo".
- GONKUMAA "Nkoo" jedhamtee of hin waamin, nama sitti dubbatus "Nkoo" hin jedhin!
"""

# Client Gemini haaraa uumuuf
client = genai.Client(api_key=GEMINI_API_KEY)
bot = telebot.TeleBot(TELEGRAM_TOKEN)

# Seenaa haasawaa (Chat History) kaawwachuuf
chats = {}

# --- CHAT NAMES CACHE (faayilii JSON tokko qofa start irratti load godhama) ---
_chat_names_cache = []

def load_chat_names():
    """result.json keessaa maqaa chat hunda (private + group) duuka guuti.
    Bot jalqaba irratti yeroo tokko qofa hojjeta — ergaa tokkoon tokkoon
    irratti faayilii deebi'anii baanuu hin barbaachisu."""
    global _chat_names_cache
    if not os.path.exists(CHATS_FILE_PATH):
        print(f"⚠️ Faayiliin {CHATS_FILE_PATH} hin argamne!")
        return
    try:
        with open(CHATS_FILE_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        names = []
        for c in data.get('chats', {}).get('list', []):
            name = c.get('name')
            if name:
                names.append(name.strip())
        _chat_names_cache = names
        print(f"✅ Chat names {len(names)} load ta'an (result.json irraa).")
    except Exception as e:
        print(f"JSON Loading Error: {e}")

load_chat_names()


# --- FUNKSHINII CHAT HISTORY QORATU (JSON cache irraa) ---
def check_telegram_history(search_name):
    """_chat_names_cache keessaa maqaa wal fakkaatu barbaada"""
    if not search_name or not _chat_names_cache:
        return None

    search_name_lower = search_name.lower().strip()

    for chat_name in _chat_names_cache:
        chat_name_lower = chat_name.lower()
        if search_name_lower in chat_name_lower or chat_name_lower in search_name_lower:
            print(f"🎯 Match Argameera: {chat_name}")
            return chat_name
    return None


# --- FUNKSHINII GEMINI RESPONSE WITH RETRY ---
def get_gemini_response(chat_id, user_message, user_real_name):
    if chat_id not in chats:
        chats[chat_id] = client.chats.create(
            model="gemini-2.5-flash",
            config={"system_instruction": YOUR_PERSONALITY}
        )

    time.sleep(1.0)

    search_name = user_real_name
    message_clean = user_message.lower().replace("ani", "").replace("dha", "").replace("jedhama", "").replace("jedhamaa", "").strip()

    matched_name = check_telegram_history(search_name)

    if not matched_name and len(message_clean) > 2:
        matched_name = check_telegram_history(message_clean)

    if not matched_name:
        for known_name in ["Boonii", "Bontu", "Garree", "Jaaloo"]:
            if known_name.lower() in user_message.lower():
                matched_name = check_telegram_history(known_name)
                if matched_name:
                    break

    # Context ifa gochuu (Nugusa fi Nama haasofsiisu addaan baasuu)
    if matched_name:
        if "bontu" in matched_name.lower() or "boonii" in matched_name.lower() or "caaltu" in matched_name.lower():
            context = f"[CONTEXT: Ati Nugusa. Namni si haasofsiisaa jiru dubartii chat history keessa jirtu kan maqaan ishee {matched_name} jedhamu dhaa. Isheen jaalallee kee (Nugusa) ti! Kanaaf akka nama dur beekuutti, bareeddu/qashtiikoo jedhiiti deebii gabaabaa kenniif.]"
        else:
            context = f"[CONTEXT: Ati Nugusa. Namni si haasofsiisaa jiru {matched_name} jedhama, ragaan isaa chat history keessa jira.]"
    else:
        context = f"[CONTEXT: Namni kun account Telegram '{user_real_name}' jedhamuun sitti dubbataa jira, chat history keessatti hin argamne. Akka nama haaraatti nagaa gaafadhu.]"

    prompt = f"{context}\nUser Message: {user_message}"

    for attempt in range(3):
        try:
            response = chats[chat_id].send_message(prompt)
            return response.text
        except Exception as e:
            error_msg = str(e)
            if "429" in error_msg:
                print("⚠️ Quota limit dhumateera! Sekondii 5 eegnee irra deebi'ama.")
                time.sleep(5)
                continue
            if "503" in error_msg and attempt < 2:
                print(f"⚠️ Server busy... (Attempt {attempt+1})")
                time.sleep(2)
                continue
            raise e


@bot.message_handler(commands=["start"])
def handle_start(message):
    bot.reply_to(message, "Akkam! Nagaa kootii 👋\nMaal hojjetaa jirtaa jaalo?")


@bot.message_handler(content_types=['text'])
def handle_message(message):
    if message.chat.type != "private":
        return
    bot.send_chat_action(message.chat.id, "typing")
    try:
        # Maqaa account Telegram nama ergaa ergeejiruu fudhanna
        user_real_name = message.from_user.first_name if message.from_user.first_name else ""
        reply = get_gemini_response(message.chat.id, message.text, user_real_name)
        bot.reply_to(message, reply)
    except Exception as e:
        print(f"Gemini Error: {e}")
        bot.reply_to(message, "kkk daqiiqaa booda yaali jaalo, kootaan dhumateera ta'aa 🙏")


print(f"✅ {YOUR_NAME} Bot Gemini fi Chat History (JSON) waliin jalqabe!")
bot.infinity_polling()
