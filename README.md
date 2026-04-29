# virtual-innovators-
ZIVA is a real-time personal AI assistant that lets users control tasks using voice commands and hand gestures. It can open websites, play music, check time, and fetch news. The system improves speed, convenience, and provides a simple way to interact with devices efficiently.
Here is a clean and simple **README.md content** for your project:

## Features

* Voice command control
* Hand gesture recognition
* Opens Google, YouTube, etc.
* Plays music
* Tells time and date
* Fetches latest news

## Technologies Used

* Python
* OpenCV
* MediaPipe
* SpeechRecognition
* gTTS / pyttsx3
* Requests
* Webbrowser

## Installation

Install required libraries:


pip install opencv-python mediapipe speechrecognition pyaudio gtts playsound requests

## How to Run

1. Clone the repository
2. Open project folder
3. Run the main file:
   
python main.py



## Usage

* Say **“Ziva”** to activate voice assistant

* Give commands like:

  * “open google”
  * “play music”
  * “time”
  * “news”

* Use gestures:

  * 👍 Thumbs up → Greeting
  * 🖐 Open palm → Open Google
  * ✊ Fist → Get news


## Requirements

* Webcam (for gestures)
* Microphone (for voice)
* Internet connection (for speech recognition & news)

## Known Issues

* Needs stable internet connection
* May not work well in noisy environments
* Gesture accuracy depends on lighting and camera quality


## Future Improvements

* Offline support
* More commands and gestures
* Better accuracy and personalization

