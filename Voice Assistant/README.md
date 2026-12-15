# 🎙️ Astra AI Voice Assistant

An intelligent, modular Python-based voice assistant built with core speech recognition, text-to-speech feedback, Natural Language Understanding (NLU), third-party API integrations, and smart automation capabilities.

Designed to fulfill both **Beginner Tier** and **Advanced Tier** requirements with dual-mode interfaces (**Interactive CLI** and a modern **Tkinter Desktop GUI**).

---

## 📋 Feature Checklist Coverage

### Beginner Tier
- [x] **Capture voice input using speech_recognition (microphone)**: Robust microphone capture with ambient noise auto-calibration (`SpeechRecognizer`).
- [x] **Respond to "Hello" with a predefined greeting**: Dynamic and friendly time-aware greetings ("Good morning", "Good afternoon", "Good evening").
- [x] **Tell the current time and date on request**: Precise real-time 12-hour clock, weekday, calendar date, and year reporting (`DateTimeSkill`).
- [x] **Perform a web search on a user-specified topic (open browser with query)**: Opens Google or YouTube in the default browser with cleanly parsed search queries (`WebSearchSkill`).
- [x] **Graceful error handling: if voice is not understood, ask the user to repeat**: Catches unintelligible audio (`UnknownValueError`), timeouts, and network drops, politely asking the user to repeat.
- [x] **Text-to-speech feedback using pyttsx3 for all responses**: Spoken audio output for every assistant response, with configurable voice rate, volume, and voice selection.

### Advanced Tier
- [x] **Natural language understanding (NLU)**: Parses intent from free-form conversational sentences using TF-IDF vectorization and Logistic Regression classification (`IntentClassifier` & `EntityExtractor`).
- [x] **Send an email via voice command using smtplib**: Full MIME email construction with support for a safe test/dummy simulation mode as well as authenticated live SMTP over TLS (`EmailSkill`).
- [x] **Set a timed reminder that triggers an audible alert after a specified duration**: Non-blocking background timers with multi-tone chime alerts and spoken reminders (`ReminderSkill`).
- [x] **Fetch and read out live weather updates using a weather API**: Queries OpenWeatherMap API for live temperature, weather conditions, humidity, and wind speed, with automatic fallback for zero-configuration instant use (`WeatherSkill`).
- [x] **Answer general knowledge questions using a QA API or local knowledge base**: Hybrid QA engine combining a curated offline knowledge base with live Wikipedia API lookups (`KnowledgeSkill`).
- [x] **Allow users to add custom commands via a config file or voice prompt**: JSON-backed custom commands (`custom_commands.json`) supporting spoken responses, website launches, app execution, and voice prompts (`CustomCommandSkill`).
- [x] **Privacy consideration**: Transparent documentation detailing audio stream handling, cloud API usage, local credential security, and offline alternatives.

---

## 🏗️ Architecture & Project Structure

```
Voice Assistant/
├── .env.example               # Template for API keys and SMTP credentials
├── config.json                # User settings (TTS speed, volume, defaults)
├── custom_commands.json       # User-defined custom voice commands
├── requirements.txt           # Python dependencies
├── main.py                    # Application entry point (CLI & GUI flags)
├── README.md                  # Comprehensive documentation & Privacy Guide
├── src/
│   ├── __init__.py
│   ├── config.py              # Configuration & environment variable loader
│   ├── speech/
│   │   ├── __init__.py
│   │   ├── recognizer.py      # Audio capture, ambient noise calibration, STT
│   │   └── tts.py             # pyttsx3 Text-to-Speech wrapper (thread-safe)
│   ├── nlu/
│   │   ├── __init__.py
│   │   ├── intent_classifier.py # TF-IDF + LogisticRegression intent classification
│   │   └── entity_extractor.py  # Regex & pattern entity extraction (cities, time, emails)
│   ├── skills/
│   │   ├── __init__.py
│   │   ├── greetings.py       # Conversational greetings & farewells
│   │   ├── datetime_skill.py  # Time, date, day of week, year
│   │   ├── web_search.py      # Google and YouTube search in browser
│   │   ├── weather.py         # OpenWeatherMap API & live weather readout
│   │   ├── email_skill.py     # smtplib email dispatcher (dummy mode & live SMTP)
│   │   ├── reminder.py        # Background thread reminders with audible alert
│   │   ├── knowledge.py       # Wikipedia API + local knowledge base QA
│   │   └── custom_command.py  # Custom command executor and JSON manager
│   ├── core/
│   │   ├── __init__.py
│   │   └── assistant.py       # Central orchestrator connecting speech, NLU, and skills
│   └── ui/
│       ├── __init__.py
│       ├── cli.py             # Interactive terminal interface with dual voice/text mode
│       └── gui.py             # Tkinter desktop GUI with waveform visualizer & chat log
└── tests/
    ├── __init__.py
    ├── test_nlu.py            # Unit tests for intent classification and entity slots
    ├── test_skills.py         # Unit tests for skills (datetime, search, weather, reminders)
    └── test_assistant.py      # End-to-end integration tests
```

---

## ⚙️ Installation & Setup

### 1. Prerequisites
- **Python 3.8 to 3.12** installed on your system.

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

> **Note on PyAudio for Windows**:
> PyAudio wheels for Python 3.8-3.12 are included automatically. If you ever experience issues building PyAudio from source on Windows, install the precompiled wheel:
> `pip install pipwin && pipwin install pyaudio`

---

## 🔑 Configuration & API Keys

### 1. Environment Variables (`.env`)
Copy `.env.example` to `.env`:
```bash
copy .env.example .env
```

Edit `.env` to configure optional third-party integrations:
```ini
# OpenWeatherMap API (Free tier from https://openweathermap.org/)
OPENWEATHER_API_KEY=your_openweather_api_key_here

# Email Configuration (smtplib)
EMAIL_ADDRESS=your_email@gmail.com
EMAIL_PASSWORD=your_google_app_password
EMAIL_SIMULATION_MODE=True

# General
ASSISTANT_NAME=Astra
DEFAULT_CITY=New York
```

> **Note on Email Testing**:
> By default, `EMAIL_SIMULATION_MODE=True` is enabled. You can issue voice commands to send emails without entering any real email passwords — the assistant will format the full MIME email and display the simulated dispatch safely in the console!

### 2. Custom Commands (`custom_commands.json`)
You can add your own custom shortcuts directly to `custom_commands.json`:
```json
{
  "commands": [
    {
      "trigger": "open notepad",
      "action": "open_app",
      "target": "notepad.exe",
      "response": "Opening Notepad for you."
    },
    {
      "trigger": "open github",
      "action": "open_url",
      "target": "https://github.com",
      "response": "Opening GitHub."
    },
    {
      "trigger": "tell me a joke",
      "action": "text_response",
      "target": "Why do programmers prefer dark mode? Because light attracts bugs!",
      "response": "Why do programmers prefer dark mode? Because light attracts bugs!"
    }
  ]
}
```
Supported actions:
- `text_response`: Speaks and prints a custom answer.
- `open_url`: Launches a web page in your default browser.
- `open_app`: Launches a desktop executable or application.
- `run_command`: Executes a system command.

---

## 🚀 Running the Assistant

### 1. Modern Desktop GUI Mode
Launch the sleek visual desktop interface:
```bash
python main.py --gui
```
*Features:*
- **Tap to Speak** microphone button with dynamic waveform visualizer
- Scrollable chat history with distinct user and assistant message styling
- Quick action buttons (Time, Date, Weather, Reminders, Email, Help)
- Text input box for quiet or headless environments

### 2. Interactive CLI Mode (Default)
```bash
python main.py
# or explicitly:
python main.py --cli
```
*Controls in CLI:*
- Press **Enter** to speak into your microphone.
- Type **`t`** to toggle Text Mode (type commands).
- Type **`v`** to toggle Voice Mode (microphone).
- Type **`h`** for help.
- Type **`q`** to quit.

### 3. Text-Only Mode (No Microphone)
```bash
python main.py --text-only
```

### 4. Direct Command Execution (Scripting & Automation)
```bash
python main.py --command "what time is it"
python main.py --command "who was Albert Einstein"
python main.py --command "remind me in 10 seconds to drink water"
```

---

## 🗣️ Spoken Command Examples

| Intent | Example Spoken Phrasing |
| :--- | :--- |
| **Greeting** | *"Hello"*, *"Good morning Astra"*, *"Hi there"* |
| **Time** | *"What time is it right now?"*, *"Tell me the time"*, *"Current time please"* |
| **Date** | *"What is today's date?"*, *"Tell me what day it is"*, *"Which year are we in?"* |
| **Web Search** | *"Search Google for quantum computing"*, *"Look up machine learning tutorials"*, *"Search YouTube for lofi beats"* |
| **Weather** | *"What's the weather in Seattle?"*, *"How cold is it in London right now?"*, *"Give me the weather report"* |
| **Email** | *"Send an email to user@example.com subject Project Updates message The report is ready"* |
| **Reminder** | *"Remind me in 5 minutes to check the oven"*, *"Set a timer for 30 seconds"*, *"Alert me in 1 hour"* |
| **Knowledge QA**| *"Who was Albert Einstein?"*, *"What is the speed of light?"*, *"What is the capital of Japan?"* |
| **Custom Commands**| *"Open Notepad"*, *"Open Calculator"*, *"Open GitHub"*, *"Tell me a joke"* |
| **Help & Exit** | *"What can you do?"*, *"Help me"*, *"Goodbye"*, *"Exit"* |

---

## 🔒 Privacy Considerations & Data Processing

Astra was designed with privacy and user data transparency as a core principle:

1. **Microphone Audio Capture & STT**:
   - Audio is captured only when listening is explicitly triggered (by pressing Enter in CLI or clicking Speak in GUI).
   - Audio is buffered in volatile RAM memory during transcription and is **never recorded or stored to disk**.
   - Speech recognition uses the Google Speech Recognition API (`recognize_google`) over HTTPS to convert spoken audio into text. If you require complete offline privacy with no network transmission, Astra's modular architecture supports plugging in offline speech engines such as **Vosk** or **PocketSphinx**.

2. **Text-to-Speech (TTS)**:
   - All voice synthesis is rendered **100% locally on your device** via `pyttsx3` using native system speech synthesizers (Windows SAPI5 / macOS NSSpeechSynthesizer / Linux eSpeak). No text is transmitted externally for TTS rendering.

3. **Email Credentials & Data**:
   - Email credentials are stored exclusively in your local `.env` file on your machine and are **never transmitted to any third party**.
   - With `EMAIL_SIMULATION_MODE=True`, emails are printed locally to the console without contacting any external mail server.
   - When live SMTP is used, connections are established directly to your email provider over encrypted TLS (port 587) or SSL (port 465).

4. **Weather Queries**:
   - Weather queries transmit only the target city name (e.g. `New York`) over encrypted HTTPS to OpenWeatherMap. No personal identifiers or GPS coordinates are shared.

5. **Custom Commands & History**:
   - Custom commands and configuration are stored locally in `custom_commands.json` and `config.json`. No usage analytics or telemetry data are collected.

---

## 🧪 Running Automated Tests

Run the complete test suite covering NLU, skills, error handling, and end-to-end integration:

```bash
python -m unittest discover tests -v
```

All 28 unit and integration tests validate:
- Intent classification across diverse spoken sentences
- Slot/entity extraction (durations, cities, emails, queries)
- Date and time formatting
- Dummy email dispatching
- Non-blocking reminder alerts and audible chime triggers
- Knowledge base fallback logic
- Graceful speech recognition error handling

---

## 📄 License
This project is open-source and available under the MIT License.
