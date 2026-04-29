
# ── IMPORTS ──────────────────────────────────────────────────
import time
import threading
import datetime
import sys
import os
import queue
import urllib.request
import tempfile

import speech_recognition as sr
import webbrowser
import requests
import cv2
import mediapipe as mp

import musiclib

# ── gTTS + playsound for RELIABLE speaking on Windows ────────
from gtts import gTTS
import playsound

# ── CONFIGURATION ─────────────────────────────────────────────
NEWS_API_KEY     = "4832886ebd2d40c48fe8c01d4b32f9cd"
WAKE_WORDS       = ["ziva", "jeeva", "java", "jiva", "zeeva", "seva", "siva"]
GESTURE_COOLDOWN = 4.0


# ════════════════════════════════════════════════════════════
#  SPEAK SYSTEM — gTTS + playsound
#  This is 100% reliable on Windows, works from any thread
# ════════════════════════════════════════════════════════════

speak_queue   = queue.Queue()
_temp_files   = []   # track temp files to clean up


def _speak_worker():
    """
    Dedicated background thread for speaking.
    Uses gTTS to generate audio and playsound to play it.
    Works from ANY thread — gesture, voice, main — no blocking.
    """
    while True:
        text = speak_queue.get()
        if text is None:
            break
        try:
            print(f"\n  [ZIVA] ▶ {text}\n")

            # Create temp mp3 file
            tmp = tempfile.NamedTemporaryFile(
                delete=False, suffix=".mp3"
            )
            tmp.close()
            _temp_files.append(tmp.name)

            # Convert text to speech using Google TTS
            tts = gTTS(text=text, lang="en", slow=False)
            tts.save(tmp.name)

            # Play the audio file
            playsound.playsound(tmp.name)

            # Cleanup
            try:
                os.remove(tmp.name)
            except Exception:
                pass

        except Exception as e:
            print(f"  [SPEAK ERROR] {e}")
            # Fallback to pyttsx3 if gTTS fails
            try:
                import pyttsx3
                eng = pyttsx3.init()
                eng.say(text)
                eng.runAndWait()
            except Exception:
                pass

        speak_queue.task_done()


# Start dedicated speak thread
_speak_thread = threading.Thread(
    target=_speak_worker, daemon=True
)
_speak_thread.start()


def speak(text: str):
    """
    Call this from anywhere.
    Ziva will speak the text out loud.
    Non-blocking — returns immediately.
    """
    speak_queue.put(text)


def speak_wait(text: str):
    """
    Speak and wait until fully finished speaking.
    Use before listening for commands.
    """
    speak_queue.put(text)
    speak_queue.join()


# ════════════════════════════════════════════════════════════
#  SPEECH RECOGNITION
# ════════════════════════════════════════════════════════════

recognizer                          = sr.Recognizer()
recognizer.energy_threshold         = 300
recognizer.dynamic_energy_threshold = True
recognizer.pause_threshold          = 0.6


def listen_mic(timeout=8, phrase_limit=7):
    """
    Listen from microphone.
    Returns text (lowercase) or None.
    Works even when other windows are open.
    """
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.3)
            print("  [MIC] Listening...")
            audio = recognizer.listen(
                source,
                timeout=timeout,
                phrase_time_limit=phrase_limit
            )
        text = recognizer.recognize_google(audio, language="en-US")
        print(f"  [HEARD] '{text}'")
        return text.lower()

    except sr.WaitTimeoutError:
        return None
    except sr.UnknownValueError:
        return None
    except sr.RequestError:
        speak("Speech service unavailable. Check internet.")
        return None
    except Exception as e:
        print(f"  [MIC ERROR] {e}")
        return None


def heard_wake_word(text: str) -> bool:
    if not text:
        return False
    return any(w in text for w in WAKE_WORDS)


# ════════════════════════════════════════════════════════════
#  CORE ACTIONS — every one calls speak()
# ════════════════════════════════════════════════════════════

def do_open_google():
    speak("Opening Google for you.")
    webbrowser.open("https://google.com")

def do_open_youtube():
    speak("Opening YouTube right now.")
    webbrowser.open("https://youtube.com")

def do_open_facebook():
    speak("Opening Facebook.")
    webbrowser.open("https://facebook.com")

def do_open_instagram():
    speak("Opening Instagram.")
    webbrowser.open("https://instagram.com")

def do_open_linkedin():
    speak("Opening LinkedIn.")
    webbrowser.open("https://linkedin.com")

def do_open_whatsapp():
    speak("Opening WhatsApp Web.")
    webbrowser.open("https://web.whatsapp.com")

def do_get_time():
    now = datetime.datetime.now().strftime("%I:%M %p")
    speak(f"The current time is {now}.")

def do_get_date():
    today = datetime.datetime.now().strftime("%A, %d %B %Y")
    speak(f"Today is {today}.")

def do_search(query: str):
    if not query.strip():
        speak("What would you like me to search for?")
        return
    speak(f"Searching Google for {query}.")
    webbrowser.open(
        f"https://www.google.com/search?q={query.replace(' ', '+')}"
    )

def do_play_music(song_name: str = "tere naam"):
    song_name = song_name.strip().lower()
    if song_name in musiclib.music:
        speak(f"Playing {song_name} for you.")
        webbrowser.open(musiclib.music[song_name])
        return
    for key, url in musiclib.music.items():
        if song_name in key or key in song_name:
            speak(f"Playing {key} for you.")
            webbrowser.open(url)
            return
    available = ", ".join(musiclib.music.keys())
    speak(f"Song not found. I have: {available}.")

def do_speak_news():
    """
    Fetches news and speaks EVERY headline out loud.
    Works from gesture thread AND voice thread.
    """
    speak("Getting the latest news for you right now.")
    url = (
        f"https://newsapi.org/v2/top-headlines"
        f"?country=in&apiKey={NEWS_API_KEY}&pageSize=5"
    )
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            articles = response.json().get("articles", [])
            if not articles:
                speak("Sorry, no news found right now.")
                return

            speak(f"Here are today's top {len(articles)} headlines.")

            for i, article in enumerate(articles, 1):
                title = article.get("title", "")
                if title and "[Removed]" not in title:
                    speak(f"Headline {i}. {title}")
                    # Wait for each headline to finish speaking
                    speak_queue.join()
                    time.sleep(0.3)

            speak("That is all the latest news.")
        else:
            speak("Could not reach the news service. Try again later.")

    except requests.exceptions.ConnectionError:
        speak("No internet connection. Please check your network.")
    except Exception as e:
        print(f"  [NEWS ERROR] {e}")
        speak("Something went wrong while fetching the news.")

def do_greet():
    hour = datetime.datetime.now().hour
    if   hour < 12: speak("Good morning! I am Ziva. How can I help?")
    elif hour < 17: speak("Good afternoon! I am Ziva. What can I do?")
    else:           speak("Good evening! I am Ziva. How can I assist?")

def do_shutdown():
    speak_wait("Goodbye! Ziva is shutting down. See you soon.")
    sys.exit(0)


# ════════════════════════════════════════════════════════════
#  VOICE COMMAND ROUTER
# ════════════════════════════════════════════════════════════

def handle_voice_command(command: str):
    c = command.strip().lower()
    print(f"  [CMD] '{c}'")

    if   "open google"    in c:  do_open_google()
    elif "open youtube"   in c:  do_open_youtube()
    elif "open facebook"  in c:  do_open_facebook()
    elif "open instagram" in c:  do_open_instagram()
    elif "open linkedin"  in c or "open linkdin" in c: do_open_linkedin()
    elif "open whatsapp"  in c:  do_open_whatsapp()
    elif "play"           in c:
        parts = c.split("play", 1)
        song  = parts[1].strip() if len(parts) > 1 and parts[1].strip() \
                else "tere naam"
        do_play_music(song)
    elif "news"           in c:  do_speak_news()
    elif "time"           in c:  do_get_time()
    elif "date"           in c:  do_get_date()
    elif "search"         in c:
        query = c.replace("search", "").strip()
        do_search(query)
    elif "hello"          in c or "hi" in c:  do_greet()
    elif "how are you"    in c:
        speak("I am doing great, thank you! What can I do for you?")
    elif "bye"            in c or "goodbye" in c or \
         "stop"           in c or "shutdown" in c:
        do_shutdown()
    else:
        speak(
            f"I heard {command}. "
            "Try saying open Google, news, time, or play music."
        )


# ════════════════════════════════════════════════════════════
#  GESTURE DETECTION
# ════════════════════════════════════════════════════════════

def classify_gesture(landmarks, hand_side: str) -> str:
    """
    Detects 3 gestures only:
      thumbs_up → only thumb up, all 4 fingers down
      open_palm → all 5 fingers up
      fist      → all fingers including thumb down
    """
    pairs = [(8,6), (12,10), (16,14), (20,18)]

    fingers_up    = [landmarks[t].y < landmarks[p].y for t, p in pairs]
    four_all_up   = all(fingers_up)
    four_all_down = not any(fingers_up)

    if hand_side == "Right":
        thumb_up = landmarks[4].x < landmarks[3].x
    else:
        thumb_up = landmarks[4].x > landmarks[3].x

    if thumb_up and four_all_down:   return "thumbs_up"
    if thumb_up and four_all_up:     return "open_palm"
    if not thumb_up and four_all_down: return "fist"

    return "unknown"


# ════════════════════════════════════════════════════════════
#  GESTURE ACTION HANDLER
# ════════════════════════════════════════════════════════════

def handle_gesture(gesture: str):
    """
    3 gestures. Ziva speaks for every single one.
    Uses gTTS so it works from gesture thread perfectly.
    """
    print(f"  [GESTURE] → {gesture}")

    if gesture == "thumbs_up":
        speak("Hi there! I am Ziva. How can I help you today?")

    elif gesture == "open_palm":
        speak("Open palm! Opening Google for you.")
        webbrowser.open("https://google.com")

    elif gesture == "fist":
        speak("Fist detected! Reading the latest news for you.")
        do_speak_news()


# ════════════════════════════════════════════════════════════
#  GESTURE CONTROL THREAD
# ════════════════════════════════════════════════════════════

def run_gesture_control():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("  [GESTURE] No webcam. Gesture control disabled.")
        return

    last_gesture      = None
    last_trigger_time = 0

    try:
        from mediapipe.tasks import python        as mp_python
        from mediapipe.tasks.python import vision as mp_vision

        model_path = "hand_landmarker.task"
        if not os.path.exists(model_path):
            print("  [GESTURE] Downloading hand model...")
            speak("Downloading hand model. Please wait a moment.")
            speak_queue.join()
            urllib.request.urlretrieve(
                "https://storage.googleapis.com/mediapipe-models/"
                "hand_landmarker/hand_landmarker/float16/1/"
                "hand_landmarker.task",
                model_path
            )
            print("  [GESTURE] Model ready.")

        options = mp_vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(
                model_asset_path=model_path
            ),
            num_hands=1,
            min_hand_detection_confidence=0.60,
            min_hand_presence_confidence=0.60,
            min_tracking_confidence=0.55,
            running_mode=mp_vision.RunningMode.VIDEO,
        )

        speak("Gesture control is ready. Show your hand to the camera.")

        with mp_vision.HandLandmarker.create_from_options(options) as det:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                frame    = cv2.flip(frame, 1)
                h, w, _  = frame.shape
                rgb      = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                mp_img   = mp.Image(
                    image_format=mp.ImageFormat.SRGB, data=rgb
                )
                result   = det.detect_for_video(
                    mp_img, int(time.time() * 1000)
                )

                gesture_now = "unknown"
                display     = "Show your hand..."

                if result.hand_landmarks:
                    lms  = result.hand_landmarks[0]
                    side = "Right"
                    if result.handedness and result.handedness[0]:
                        side = result.handedness[0][0].display_name

                    # Draw hand
                    cons = [
                        (0,1),(1,2),(2,3),(3,4),
                        (0,5),(5,6),(6,7),(7,8),
                        (5,9),(9,10),(10,11),(11,12),
                        (9,13),(13,14),(14,15),(15,16),
                        (13,17),(17,18),(18,19),(19,20),(0,17)
                    ]
                    for a, b in cons:
                        ax,ay = int(lms[a].x*w), int(lms[a].y*h)
                        bx,by = int(lms[b].x*w), int(lms[b].y*h)
                        cv2.line(frame,(ax,ay),(bx,by),(0,200,80),2)
                    for lm in lms:
                        cx,cy = int(lm.x*w), int(lm.y*h)
                        cv2.circle(frame,(cx,cy),5,(0,255,120),-1)

                    gesture_now = classify_gesture(lms, side)

                    labels = {
                        "thumbs_up": "THUMBS UP  → Ziva says Hi!",
                        "open_palm": "OPEN PALM  → Opening Google",
                        "fist"     : "FIST       → Reading News",
                        "unknown"  : "Hold gesture steady...",
                    }
                    display = labels.get(gesture_now, "")

                    now = time.time()
                    if (gesture_now != "unknown"
                            and gesture_now != last_gesture
                            and (now - last_trigger_time) > GESTURE_COOLDOWN):
                        threading.Thread(
                            target=handle_gesture,
                            args=(gesture_now,),
                            daemon=True
                        ).start()
                        last_gesture      = gesture_now
                        last_trigger_time = now
                else:
                    last_gesture = None
                    display      = "No hand detected"

                # ── UI ───────────────────────────────────
                cv2.rectangle(frame, (0,0),(w,75),(15,15,15),-1)
                cv2.putText(frame, "ZIVA - Gesture Control",
                    (10,28), cv2.FONT_HERSHEY_SIMPLEX,
                    0.75, (255,200,0), 2)
                cv2.putText(frame, display,
                    (10,60), cv2.FONT_HERSHEY_SIMPLEX,
                    0.55, (0,255,120), 2)

                leg = h - 65
                cv2.rectangle(frame,(0,leg),(w,h),(15,15,15),-1)
                cv2.putText(frame,
                    "Thumbs Up=Hi   Open Palm=Google   Fist=News",
                    (10,leg+22), cv2.FONT_HERSHEY_SIMPLEX,
                    0.47, (180,180,180), 1)
                cv2.putText(frame,
                    "Hold gesture still for 2 seconds to trigger",
                    (10,leg+48), cv2.FONT_HERSHEY_SIMPLEX,
                    0.43, (120,120,120), 1)

                cv2.imshow("ZIVA Gesture  [Q=close]", frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

    except Exception as e:
        print(f"  [GESTURE ERROR] {e}")
        print("  Voice commands still work perfectly.")

    cap.release()
    cv2.destroyAllWindows()


# ════════════════════════════════════════════════════════════
#  MAIN
# ════════════════════════════════════════════════════════════

def main():
    print()
    print("  ╔══════════════════════════════════════════╗")
    print("  ║      ZIVA AI Assistant — Ready           ║")
    print("  ╠══════════════════════════════════════════╣")
    print("  ║  Say 'Ziva' to wake me up                ║")
    print("  ║  Gestures work via webcam                ║")
    print("  ╚══════════════════════════════════════════╝")
    print()

    speak_wait(
        "Hello! I am Ziva, your personal AI assistant. "
        "Say Ziva to wake me up."
    )

    # Gesture thread — background
    threading.Thread(
        target=run_gesture_control, daemon=True
    ).start()

    # Voice loop — foreground forever
    while True:
        print("  [WAKE] Say 'Ziva'...")
        heard = listen_mic(timeout=10, phrase_limit=4)

        if heard is None:
            continue

        if heard_wake_word(heard):
            speak_wait("Yes, I am listening.")

            command = listen_mic(timeout=7, phrase_limit=8)
            if command:
                handle_voice_command(command)
            else:
                speak("I did not hear a command. Say Ziva again.")


# ════════════════════════════════════════════════════════════
#  ENTRY POINT
# ════════════════════════════════════════════════════════════

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        speak_wait("Ziva shutting down. Goodbye!")
        sys.exit(0)