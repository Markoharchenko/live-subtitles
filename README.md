# Live English-to-Ukrainian Subtitles

A Windows desktop app that captures audio from the default output device, recognizes English speech, translates it locally into Ukrainian, and displays text subtitles. It does not generate spoken audio.

## Requirements

- Windows 10 or later
- Python 3.10 or later
- Internet access on first run to download the Whisper and Argos language models

## Install

In PowerShell, from the project directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python live_subtitles.py
```

The app listens to the default Windows playback device. Press `Esc` in the subtitle window to close it.

The first launch downloads the `base.en` speech-recognition model and, if needed, the local English-to-Ukrainian Argos translation package. Both run locally after installation. Recognition quality depends on audio clarity, accents, and overlapping speech.
