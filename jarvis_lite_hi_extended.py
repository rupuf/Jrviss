"""
Jarvis-Lite (Hindi) — Extended Voice Assistant (single-file)

Features added:
- Wikipedia live lookup (wikipedia library)
- Predefined FACTS (world knowledge e.g., countries)
- Weather support via OpenWeatherMap (optional; set OPENWEATHER_API_KEY env var)
- System stats via psutil (CPU, RAM, Disk, Battery)
- Casual replies & small conversation
- All previous features kept (open websites, universal app launcher, time/date, help, exit)

Setup (one time):
    python -m venv venv
    source venv/bin/activate            # Windows: venv\\Scripts\\activate
    pip install -r requirements.txt

Run:
    python jarvis_lite_hi_extended.py

Stop:
    say "band karo" or "stop" or press Ctrl+C
"""

import os
import sys
import time
import webbrowser
import datetime
import platform
import subprocess
import json
import traceback

# Optional libs
try:
    import speech_recognition as sr
except Exception:
    print("Please install SpeechRecognition: pip install SpeechRecognition")
    sr = None

try:
    import pyttsx3
except Exception:
    print("Please install pyttsx3: pip install pyttsx3")
    pyttsx3 = None

# Knowledge & weather
try:
    import wikipedia
except Exception:
    print("Please install wikipedia: pip install wikipedia")
    wikipedia = None

try:
    import requests
except Exception:
    print("Please install requests: pip install requests")
    requests = None

# System stats
try:
    import psutil
except Exception:
    print("Optional: install psutil for system stats: pip install psutil")
    psutil = None

from dataclasses import dataclass
from typing import Callable, Dict, Optional

# ---------------- TTS ----------------
if pyttsx3:
    engine = pyttsx3.init()
    engine.setProperty('rate', 165)
    # try to pick Hindi-capable voice
    for v in engine.getProperty('voices'):
        name = (v.name or '').lower()
        lang = ','.join(getattr(v, 'languages', [])).lower() if hasattr(v, 'languages') else ''
        if 'hindi' in name or 'hi_' in lang or 'hi-' in lang:
            engine.setProperty('voice', v.id)
            break

def speak(text: str):
    """Speak via pyttsx3 if available; else print."""
    if not text:
        return
    try:
        if pyttsx3:
            engine.say(text)
            engine.runAndWait()
        else:
            print("JARVIS:", text)
    except Exception:
        print("JARVIS (fallback):", text)

# ---------------- Recognizer ----------------
if sr:
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = 300
    recognizer.dynamic_energy_threshold = True
else:
    recognizer = None

# ---------------- Intents ----------------
@dataclass
class Intent:
    names: tuple
    handler: Callable[[str], None]
    hint: str

INTENTS: Dict[str, Intent] = {}

def register_intent(intent: Intent):
    for phrase in intent.names:
        INTENTS[phrase] = intent

# ---------------- Utility ----------------
def normalize(text: str) -> str:
    return (text or "").strip().lower()

def safe_print(*args, **kwargs):
    try:
        print(*args, **kwargs)
    except Exception:
        pass

# ---------------- Website / app open ----------------
def open_website(url: str, say: Optional[str] = None):
    try:
        webbrowser.open(url)
        if say:
            speak(say)
    except Exception as e:
        speak("Website nahi khul paayi.")
        safe_print("open_website error:", e)

def open_app_by_name(name: str) -> bool:
    """Best-effort: try to open app by name on current OS."""
    name = normalize(name)
    if not name:
        return False
    try:
        system = platform.system()
        if system == "Windows":
            # try start (note: requires correct exe name or file association)
            subprocess.Popen(f'start "" "{name}"', shell=True)
        elif system == "Darwin":
            subprocess.Popen(['open', '-a', name])
        else:
            # try to run command in background on unix
            subprocess.Popen([name], shell=False)
        return True
    except Exception as e:
        safe_print("open_app_by_name failed:", e)
        return False

# ---------------- Basic handlers ----------------
def handle_open_youtube(_cmd: str):
    open_website('https://www.youtube.com', 'YouTube khol raha hoon.')

def handle_open_google(_cmd: str):
    open_website('https://www.google.com', 'Google khol raha hoon.')

def handle_google_search(cmd: str):
    q = cmd
    triggers = ['google par', 'google pe', 'google per', 'google', 'search', 'talash', 'dhundo']
    for t in triggers:
        if t in q:
            q = q.split(t, 1)[-1].strip()
    if not q:
        speak('Kya khojna hai?')
        return
    url = f'https://www.google.com/search?q={q.replace(" ", "+")}'
    open_website(url, f'Google par \"{q}\" khoj raha hoon.')

def handle_youtube_search(cmd: str):
    q = cmd
    triggers = ['youtube par', 'youtube pe', 'youtube mein', 'on youtube']
    for t in triggers:
        if t in q:
            q = q.split(t, 1)[-1].strip()
    if not q:
        speak('YouTube par kya dekhna hai?')
        return
    url = f'https://www.youtube.com/results?search_query={q.replace(" ", "+")}'
    open_website(url, f'YouTube par \"{q}\" dhoondh raha hoon.')

def handle_open_any(cmd: str):
    words = cmd.lower().replace("kholo", "").replace("open", "").replace("chalao", "").strip()
    if not words:
        speak("Kaunsa app kholna hai?")
        return
    speak(f"{words} khol raha hoon.")
    ok = open_app_by_name(words)
    if not ok:
        speak(f"{words} nahi khul paaya. Main web search kar deta hoon.")
        handle_google_search("google " + words)

def handle_time(_cmd: str):
    now = datetime.datetime.now()
    speak(f'Abhi {now.strftime("%I:%M %p")} baj rahe hain.')

def handle_date(_cmd: str):
    today = datetime.date.today()
    speak(f'Aaj ki tareekh {today.strftime("%d %B %Y")} hai.')

def handle_help(_cmd: str):
    lines = [
        'Kuch udaharan commands:',
        ' - "YouTube kholo"',
        ' - "Google kholo"',
        ' - "Google par cricket news dhoondo"',
        ' - "YouTube par lo-fi music"',
        ' - "time batao"',
        ' - "date batao"',
        ' - "Notepad kholo" (ya koi bhi app ka naam)',
        ' - "weather in Mumbai"',
        ' - "Kitne countries hain?"',
        ' - "band karo"'
    ]
    speak('Main madad karta hoon. Console me commands ki list dekh lo.')
    for l in lines:
        safe_print(l)

def handle_exit(_cmd: str):
    speak('Theek hai, band kar raha hoon. Alvida!')
    sys.exit(0)

register_intent(Intent(
    names=("youtube kholo", "open youtube", "youtube chalao", "open youtube please"),
    handler=handle_open_youtube,
    hint='Open YouTube',
))

register_intent(Intent(
    names=("google kholo", "open google", "google chalao"),
    handler=handle_open_google,
    hint='Open Google',
))

register_intent(Intent(
    names=("google par", "google pe", "search", "dhundo"),
    handler=handle_google_search,
    hint='Search on Google',
))

register_intent(Intent(
    names=("youtube par", "youtube pe", "on youtube"),
    handler=handle_youtube_search,
    hint='Search on YouTube',
))

register_intent(Intent(
    names=("kholo", "open", "chalao", "start"),
    handler=handle_open_any,
    hint='Open any app by name',
))

register_intent(Intent(
    names=("samay", "time batao", "kya time hai"),
    handler=handle_time,
    hint='Tell current time',
))

register_intent(Intent(
    names=("date batao", "aaj ki tareekh", "kya date hai"),
    handler=handle_date,
    hint="Tell today's date",
))

register_intent(Intent(
    names=("help", "madad", "commands"),
    handler=handle_help,
    hint='Show example commands',
))

register_intent(Intent(
    names=("band karo", "exit", "stop", "quit"),
    handler=handle_exit,
    hint='Exit assistant',
))

# ---------------- Knowledge: FACTS + Wikipedia ----------------
FACTS = {
    "countries": "Duniya mein aam taur par 195 recognized countries maane jaate hain.",
    "how many countries": "Duniya mein aam taur par 195 recognized countries maane jaate hain.",
    "continents": "Duniya mein 7 continents hain.",
    "oceans": "Duniya mein 5 oceans hain.",
    "world population": "Duniya ki abaadi (population) lagbhag 8 billion ke aas-paas hai.",
    "india population": "India ki population lagbhag 1.4 billion hai (estimate).",
    "fastest animal": "Cheetah zameen par sabse tez daudne wala jaanwar mana jata hai.",
    "who is the prime minister of india": "India ke Pradhan Mantri Narendra Modi hain.",
    "capital of india": "Bharat ki rajdhani New Delhi hai.",
}

def get_weather_for_city(city: str) -> str:
    """Requires OPENWEATHER_API_KEY in env. Uses OpenWeatherMap current weather."""
    key = os.environ.get("OPENWEATHER_API_KEY") or ""
    if not key:
        return "Weather API key set nahi hai. OPENWEATHER_API_KEY environment variable set karo."
    if not requests:
        return "Requests library missing. pip install requests"
    try:
        q = city.strip()
        url = f"http://api.openweathermap.org/data/2.5/weather?q={q}&appid={key}&units=metric"
        resp = requests.get(url, timeout=6)
        if resp.status_code != 200:
            return f"Weather info nahi mila for {city}."
        data = resp.json()
        desc = data['weather'][0]['description']
        temp = data['main']['temp']
        hum = data['main']['humidity']
        return f"{city} ka mausam: {desc}, taapman {temp}°C, humidity {hum}%."
    except Exception as e:
        safe_print("weather error:", e)
        return "Weather fetch karte waqt error aaya."

def answer_knowledge(cmd: str) -> str:
    n = normalize(cmd)
    # simple fact match
    for key, ans in FACTS.items():
        if key in n:
            return ans

    # weather question?
    if 'weather' in n or 'mausam' in n:
        # try to extract city
        words = n.replace('ka mausam', '').replace('mein mausam', '').replace('mausam', '')
        # rough parse: last word(s) as city
        parts = words.split()
        if len(parts) >= 1:
            city = parts[-1]
            return get_weather_for_city(city)

    # fallback: wikipedia
    if wikipedia:
        try:
            # try english first
            wikipedia.set_lang("en")
            topic = n
            # remove polite words
            for stop in ("jarvis", "batao", "please", "kya", "kaun", "kis", "kitne", "kitna", "batado", "batao"):
                topic = topic.replace(stop, "")
            topic = topic.strip()
            if not topic:
                return "Aapka sawaal clear nahi mila. Thoda aur specify karo."
            # fetch summary
            summary = wikipedia.summary(topic, sentences=2, auto_suggest=True, redirect=True)
            return summary
        except Exception as e:
            safe_print("wikipedia error (en):", e)
            # try hindi
            try:
                wikipedia.set_lang("hi")
                summary = wikipedia.summary(topic, sentences=2, auto_suggest=True, redirect=True)
                return summary
            except Exception as e2:
                safe_print("wikipedia error (hi):", e2)
                return "Maaf kijiye, mujhe is vishay par sahi jaankari nahi mili."
    else:
        return "Wikipedia library installed nahi hai. pip install wikipedia"

# ---------------- Casual replies ----------------
CASUAL = {
    "hello": "Hello! Kaise ho?",
    "hi": "Hi! Main theek hoon. Aap batao.",
    "kaise ho": "Main theek hoon, dhanyavaad! Aap kaise ho?",
    "kyu": "Woh to interesting sawaal hai!",
}

def handle_casual(cmd: str) -> Optional[bool]:
    n = normalize(cmd)
    for k, v in CASUAL.items():
        if k in n:
            speak(v)
            return True
    return None

# ---------------- System stats ----------------
def get_system_stats() -> str:
    if not psutil:
        return "System stats ke liye psutil install karo: pip install psutil"
    try:
        cpu = psutil.cpu_percent(interval=1)
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        batt = None
        try:
            batt = psutil.sensors_battery()
        except Exception:
            batt = None
        s = f"CPU: {cpu}% | RAM: {mem.percent}% ({round(mem.used/1024**3,1)}GB/{round(mem.total/1024**3,1)}GB) | Disk: {disk.percent}%"
        if batt:
            s += f" | Battery: {batt.percent}%"
        return s
    except Exception as e:
        safe_print("psutil error:", e)
        return "System stats fetch karte waqt error aaya."

# ---------------- Routing ----------------
def route_command(cmd: str):
    n = normalize(cmd)
    # 1) check intents exact/starts-with
    for key, intent in INTENTS.items():
        if n == key or n.startswith(key + ' '):
            return intent.handler(cmd)

    # 2) casual replies
    if handle_casual(cmd):
        return

    # 3) system stats question
    if any(k in n for k in ("system status", "system stats", "cpu", "ram", "memory", "disk", "system info", "system status batao")):
        speak(get_system_stats())
        return

    # 4) weather easy phrase
    if 'weather' in n or 'mausam' in n:
        ans = answer_knowledge(cmd)
        speak(ans)
        return

    # 5) knowledge fallback (facts + wikipedia)
    # if question-like words present, try knowledge
    if any(k in n for k in ("who", "what", "where", "when", "why", "kis", "kaun", "kahan", "kab", "kitne", "kitna", "batao", "kaun hai", "kaunsi")):
        ans = answer_knowledge(cmd)
        speak(ans)
        return

    # 6) fallback open app / website attempt
    return handle_open_any(cmd)

# ---------------- Listening loop ----------------
def listen_once(lang: str = 'hi-IN') -> str:
    """Listen from microphone once and return recognized text (or empty)."""
    if not recognizer:
        speak("SpeechRecognition library installed nahi hai. Pip install SpeechRecognition karo.")
        return ""
    with sr.Microphone() as source:
        safe_print("🎤 Sun raha hoon... (boliye)")
        try:
            recognizer.adjust_for_ambient_noise(source, duration=0.4)
        except Exception:
            pass
        try:
            audio = recognizer.listen(source, phrase_time_limit=6)
        except Exception as e:
            safe_print("Microphone error:", e)
            return ""
    try:
        # Google Web Speech API (needs internet)
        text = recognizer.recognize_google(audio, language=lang)
        safe_print("👂 Aapne kaha:", text)
        return text
    except sr.UnknownValueError:
        safe_print("👀 Samajh nahi aaya.")
        return ""
    except sr.RequestError as e:
        safe_print("🌐 Speech recognition request error:", e)
        speak("Internet issue ya Speech API problem hai.")
        return ""
    except Exception as e:
        safe_print("recognize error:", e)
        return ""

# ---------------- Main ----------------
def main():
    speak('Namaste! Main Jarvis-Lite hoon. Boliye, kya karun?')
    # language preference
    lang = 'hi-IN'
    while True:
        try:
            cmd = listen_once(lang=lang)
            if not cmd:
                continue
            route_command(cmd)
        except KeyboardInterrupt:
            handle_exit('')
        except Exception as e:
            safe_print("Main loop error:", e, traceback.format_exc())
            speak("Kuch gadbad ho gayi, phir se try karo.")

if __name__ == '__main__':
    main()
