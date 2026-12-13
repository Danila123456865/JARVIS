# JARVIS

A personal Russian-language voice assistant for Windows, built with Python.

## Features
- Russian speech recognition using Google Speech Recognition.
- Speech responses using `pyttsx3`.
- Voice commands to open common applications and websites.
- Yandex Browser and Yandex Music shortcuts.
- Windows media-key controls for play/pause, next and previous track.
- Yandex web search.
- Confirmation before shutting down or restarting Windows.
- Sleep mode that pauses microphone listening until Enter is pressed.

## Requirements
- Windows 10 or Windows 11
- Python 3.14 (recommended for the current setup)
- A working microphone
- Internet access for online speech recognition and web features

## Setup

Create a virtual environment:

```powershell
py -3.14 -m venv .venv
```

Install packages:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Check `MICROPHONE_ID` in `main.py` and change it to the correct microphone device index if needed.

Run:

```powershell
.\.venv\Scripts\python.exe main.py
```

You can also run `run.bat` after creating the virtual environment and installing dependencies.

## Example commands
- `Открой Telegram`
- `Открой Discord`
- `Открой музыку`
- `Следующий трек`
- `Предыдущий трек`
- `Открой ChatGPT`
- `Найди информацию о Python`
- `Который час`
- `Спи`
- `Выключи компьютер` (asks for confirmation)

## Limitations
- Speech recognition uses Google's online service.
- Music commands send Windows media keys. The target player must support them.
- Play/pause is a toggle; the script cannot independently verify playback state.
- Closing the browser closes browser processes and may close all its windows; confirmation is requested.
- Sleep mode resumes when Enter is pressed in the console.
- The microphone remains active while JARVIS is listening. Use sleep mode or exit when you do not want it listening.

## Project status
Experimental personal project. Features are being improved incrementally.
