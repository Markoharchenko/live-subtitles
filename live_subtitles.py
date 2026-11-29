"""
Живі субтитри: англійська -> українська (звук із системи, Windows).

Схема: звук системи (WASAPI loopback) -> faster-whisper (EN текст)
       -> локальний Argos Translate (переклад на UK) -> вікно субтитрів.
Працює з будь-якою програмою, що відтворює звук через пристрій Windows за замовчуванням.

Запуск:  python live_subtitles.py
Закрити: Esc у вікні субтитрів або Ctrl+C у консолі.
Встановлення: pip install "numpy<2" soundcard faster-whisper argostranslate
Переклад виконується локально; для першого запуску потрібне завантаження мовної моделі.
"""

import logging
import queue
import threading
import tkinter as tk
from typing import Callable

import argostranslate.package
import argostranslate.translate
import numpy as np
import soundcard as sc
from faster_whisper import WhisperModel

# ---------- Налаштування ----------
SAMPLE_RATE = 16000          # Whisper працює з 16 кГц
SILENCE_END_SECONDS = 0.8    # завершувати фразу після природної паузи
MAX_UTTERANCE_SECONDS = 20   # обмежити затримку для безперервного мовлення
MIN_UTTERANCE_SECONDS = 0.3
SILENCE_LEVEL = 0.0005       # не відкидати тихе мовлення
WHISPER_MODEL = "base.en"    # перевірена на швидкому й повільному мовленні
DEVICE = "cpu"               # "cuda", якщо є відеокарта NVIDIA
COMPUTE_TYPE = "int8"        # для cuda краще "float16"
MAX_LINES_ON_SCREEN = 3
# ----------------------------------

audio_q = queue.Queue()
subtitle_q = queue.Queue()
stop_event = threading.Event()


class SpeechSegmenter:
    def __init__(self):
        self.parts = []
        self.sample_count = 0
        self.silence_samples = 0

    def add(self, audio: np.ndarray):
        has_voice = np.abs(audio).mean() >= SILENCE_LEVEL
        if not self.parts and not has_voice:
            return None

        self.parts.append(audio)
        self.sample_count += audio.size
        if has_voice:
            self.silence_samples = 0
        else:
            self.silence_samples += audio.size

        ended_by_pause = self.silence_samples >= SAMPLE_RATE * SILENCE_END_SECONDS
        reached_limit = self.sample_count >= SAMPLE_RATE * MAX_UTTERANCE_SECONDS
        if not ended_by_pause and not reached_limit:
            return None

        utterance = np.concatenate(self.parts)
        self.parts.clear()
        self.sample_count = 0
        self.silence_samples = 0
        if utterance.size < SAMPLE_RATE * MIN_UTTERANCE_SECONDS:
            return None
        return utterance


def capture_audio():
    """Записує звук, який грає в колонках/навушниках (loopback)."""
    try:
        speaker = sc.default_speaker()
        loopback = sc.get_microphone(id=str(speaker.name), include_loopback=True)
        frames_per_read = SAMPLE_RATE // 4
        segmenter = SpeechSegmenter()
        with loopback.recorder(
            samplerate=SAMPLE_RATE,
            channels=1,
            blocksize=SAMPLE_RATE // 2,
        ) as rec:
            while not stop_event.is_set():
                data = rec.record(numframes=frames_per_read).flatten().astype(np.float32)
                utterance = segmenter.add(data)
                if utterance is None:
                    continue
                audio_q.put(utterance)
    except Exception as exc:
        logging.exception("Не вдалося записати системний звук")
        subtitle_q.put(f"[Помилка запису звуку: {type(exc).__name__}]")
        stop_event.set()


def load_translator() -> Callable[[str], str]:
    languages = argostranslate.translate.get_installed_languages()
    english = next((language for language in languages if language.code == "en"), None)
    ukrainian = next((language for language in languages if language.code == "uk"), None)
    if english and ukrainian:
        translation = english.get_translation(ukrainian)
        if translation:
            return translation.translate

    subtitle_q.put("Завантажую локальну модель перекладу EN → UK...")
    argostranslate.package.update_package_index()
    package = next(
        (
            candidate
            for candidate in argostranslate.package.get_available_packages()
            if candidate.from_code == "en" and candidate.to_code == "uk"
        ),
        None,
    )
    if package is None:
        raise RuntimeError("У каталозі Argos немає моделі перекладу en → uk")
    package_path = package.download()
    argostranslate.package.install_from_path(package_path)

    languages = argostranslate.translate.get_installed_languages()
    english = next((language for language in languages if language.code == "en"), None)
    ukrainian = next((language for language in languages if language.code == "uk"), None)
    if english is None or ukrainian is None:
        raise RuntimeError("Argos не встановив мовну пару en → uk")
    translation = english.get_translation(ukrainian)
    if translation is None:
        raise RuntimeError("Argos не створив переклад en → uk")
    return translation.translate


def translate(text: str, translator: Callable[[str], str]) -> str:
    translated = translator(text).strip()
    if not translated:
        raise RuntimeError("Локальна модель повернула порожній переклад")
    return translated


def process_audio():
    """Розпізнає англійську мову і перекладає."""
    if stop_event.is_set():
        return
    subtitle_q.put("Завантажую модель розпізнавання...")
    try:
        whisper = WhisperModel(WHISPER_MODEL, device=DEVICE, compute_type=COMPUTE_TYPE)
    except Exception as exc:
        logging.exception("Не вдалося завантажити модель Whisper")
        subtitle_q.put(f"[Помилка запуску Whisper: {type(exc).__name__}]")
        stop_event.set()
        return

    if stop_event.is_set():
        return

    try:
        translator = load_translator()
    except Exception as exc:
        logging.exception("Не вдалося завантажити локальну модель перекладу")
        subtitle_q.put(f"[Не вдалося завантажити перекладач: {exc}]")
        stop_event.set()
        return

    if stop_event.is_set():
        return

    subtitle_q.put("Очікую звук...")
    while not stop_event.is_set():
        try:
            audio = audio_q.get(timeout=0.5)
        except queue.Empty:
            continue
        try:
            segments, _ = whisper.transcribe(
                audio,
                language="en",
                vad_filter=True,
                vad_parameters={
                    "threshold": 0.5,
                    "min_silence_duration_ms": 500,
                    "speech_pad_ms": 400,
                },
                beam_size=5,
            )
            text = " ".join(s.text.strip() for s in segments).strip()
        except Exception as exc:
            logging.exception("Помилка розпізнавання аудіо")
            subtitle_q.put(f"[Помилка розпізнавання: {type(exc).__name__}]")
            continue
        if len(text) < 2:
            continue
        try:
            translated = translate(text, translator)
        except Exception as e:
            logging.exception("Помилка локального перекладу")
            subtitle_q.put(f"[Помилка перекладу: {type(e).__name__}]")
            continue
        subtitle_q.put(translated)


def run_gui():
    root = tk.Tk()
    root.title("Субтитри")
    root.attributes("-topmost", True)
    root.attributes("-alpha", 0.88)
    root.configure(bg="black")
    width = root.winfo_screenwidth() - 200
    root.geometry(f"{width}x130+100+{root.winfo_screenheight() - 220}")

    label = tk.Label(
        root, text="Очікую звук...", fg="white", bg="black",
        font=("Segoe UI", 20), wraplength=width - 40, justify="center",
    )
    label.pack(expand=True, fill="both", padx=20, pady=10)

    lines = []

    def poll():
        updated = False
        while True:
            try:
                lines.append(subtitle_q.get_nowait())
            except queue.Empty:
                break
            updated = True
        if updated:
            del lines[:-MAX_LINES_ON_SCREEN]
            label.config(text="\n".join(lines))
        root.after(100, poll)

    def close(_=None):
        stop_event.set()
        root.destroy()

    root.bind("<Escape>", close)
    root.protocol("WM_DELETE_WINDOW", close)
    poll()
    root.mainloop()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    threading.Thread(target=capture_audio, daemon=True).start()
    threading.Thread(target=process_audio, daemon=True).start()
    try:
        run_gui()
    finally:
        stop_event.set()
