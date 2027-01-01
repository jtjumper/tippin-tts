#!/usr/bin/env python3
"""Tippin TTS — English speech with Kokoro v1.

    pip install -r requirements.txt

The first Run downloads kokoro-v1.0.onnx and voices-v1.0.bin into the
Tippin TTS data folder (on Windows, %LOCALAPPDATA%\TippinTTS). Attribution
for Kokoro and the other components is under Notices.
"""

from __future__ import annotations

import os
import sys
import urllib.request
import wave
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

def _bundle_dir() -> Path:
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    return Path(__file__).resolve().parent


def _data_dir() -> Path:
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA")
        root = Path(base) if base else Path.home() / "AppData" / "Local"
        return root / "TippinTTS"
    base = os.environ.get("XDG_DATA_HOME")
    root = Path(base) if base else Path.home() / ".local" / "share"
    return root / "tippin-tts"


MODEL_DIR = _data_dir() / "kokoro-models"
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx"
VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin"

VOICES = [
    ("American English", [
        ("af_heart", "Heart · Female · A"),
        ("af_bella", "Bella · Female · A-"),
        ("af_nicole", "Nicole · Female · B-"),
        ("af_aoede", "Aoede · Female · C+"),
        ("af_kore", "Kore · Female · C+"),
        ("af_sarah", "Sarah · Female · C+"),
        ("af_alloy", "Alloy · Female · C"),
        ("af_nova", "Nova · Female · C"),
        ("af_sky", "Sky · Female · C-"),
        ("af_jessica", "Jessica · Female · D"),
        ("af_river", "River · Female · D"),
        ("am_fenrir", "Fenrir · Male · C+"),
        ("am_michael", "Michael · Male · C+"),
        ("am_puck", "Puck · Male · C+"),
        ("am_echo", "Echo · Male · D"),
        ("am_eric", "Eric · Male · D"),
        ("am_liam", "Liam · Male · D"),
        ("am_onyx", "Onyx · Male · D"),
        ("am_santa", "Santa · Male · D-"),
        ("am_adam", "Adam · Male · F+"),
    ]),
    ("British English", [
        ("bf_emma", "Emma · Female · B-"),
        ("bf_isabella", "Isabella · Female · C"),
        ("bf_alice", "Alice · Female · D"),
        ("bf_lily", "Lily · Female · D"),
        ("bm_fable", "Fable · Male · C"),
        ("bm_george", "George · Male · C"),
        ("bm_lewis", "Lewis · Male · D+"),
        ("bm_daniel", "Daniel · Male · D"),
    ]),
]

_ENGINE = None


def _download(url: str, dest: Path, label: str, progress) -> None:
    if dest.exists() and dest.stat().st_size > 100_000:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    partial = dest.with_suffix(dest.suffix + ".part")

    def hook(block: int, block_size: int, total: int) -> None:
        if total > 0:
            pct = min(100, int(block * block_size * 100 / total))
            progress(f"Downloading {label} {pct}%")
        else:
            progress(f"Downloading {label}…")

    progress(f"Downloading {label}…")
    urllib.request.urlretrieve(url, partial, hook)
    partial.replace(dest)


def _write_wav(path: str, samples, rate: int) -> None:
    import numpy as np

    audio = np.asarray(samples, dtype=np.float32)
    channels = 1
    if audio.ndim == 2:
        channels = int(audio.shape[1])
        audio = np.ascontiguousarray(audio).reshape(-1)
    pcm = (np.clip(audio, -1.0, 1.0) * 32767.0).astype("<i2")
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(dest), "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(2)
        handle.setframerate(int(rate))
        handle.writeframes(pcm.tobytes())


def _notice_text() -> str:
    folders = [_bundle_dir()]
    if getattr(sys, "frozen", False):
        folders.append(Path(sys.executable).resolve().parent)
    for folder in folders:
        for name in ("NOTICE", "NOTICE.txt"):
            path = folder / name
            if path.is_file():
                return path.read_text(encoding="utf-8")
    return NOTICE_FALLBACK


NOTICE_FALLBACK = """Tippin TTS
Copyright (c) 2026 John Tippin

Speech is synthesized by Kokoro-82M v1.0 (hexgrad), Apache License 2.0.
https://huggingface.co/hexgrad/Kokoro-82M
https://github.com/hexgrad/kokoro

Architecture: StyleTTS 2 by Aaron (Yinghao) Li, MIT.
Copyright (c) 2023 Aaron (Yinghao) Li
https://github.com/yl4579/StyleTTS2
https://arxiv.org/abs/2306.07691
iSTFTNet: https://arxiv.org/abs/2203.02395
Trained by @rzvzn.

Model-card acknowledgements: @yl4579, @Pendrokar, synthetic-data
contributors, and the compute sponsors.

Training audio named on the Kokoro model card:
  Koniwa tnc, CC BY 3.0 — https://github.com/koniwa/koniwa
  SIWIS, CC BY 4.0 — https://datashare.ed.ac.uk/handle/10283/2353

Browser inference: kokoro-js, Apache-2.0, by hexgrad.
Desktop inference: kokoro-onnx, MIT, Copyright (c) 2025 github.com/thewh1teagle.
https://github.com/thewh1teagle/kokoro-onnx

Desktop phonemes: phonemizer and espeak-ng, both GNU GPL version 3.
https://github.com/bootphon/phonemizer
https://github.com/espeak-ng/espeak-ng

Interface: PySide6 and Qt, GNU LGPL version 3.
Runtime: ONNX Runtime, MIT.
The AppImage also includes libEGL from libglvnd, MIT.
Copyright 2013-2017 NVIDIA Corporation.
https://gitlab.freedesktop.org/glvnd/libglvnd

The licenses/ directory shipped with Tippin TTS contains the Apache-2.0,
MIT, and GPL-3 texts. Keep them with any copy of this program.
"""


def _engine(progress):
    global _ENGINE
    if _ENGINE is not None:
        return _ENGINE
    model = MODEL_DIR / "kokoro-v1.0.onnx"
    voices = MODEL_DIR / "voices-v1.0.bin"
    _download(MODEL_URL, model, "kokoro-v1.0.onnx", progress)
    _download(VOICES_URL, voices, "voices-v1.0.bin", progress)
    progress("Loading the Kokoro v1 model…")
    from kokoro_onnx import Kokoro

    _ENGINE = Kokoro(str(model), str(voices))
    return _ENGINE


class SpeakJob(QThread):
    progress = Signal(str)
    succeeded = Signal(str)
    failed = Signal(str)

    def __init__(self, text: str, voice: str, output: str) -> None:
        super().__init__()
        self._text = text
        self._voice = voice
        self._output = output

    def run(self) -> None:
        try:
            engine = _engine(self.progress.emit)
            lang = "en-gb" if self._voice.startswith("b") else "en-us"
            self.progress.emit("Speaking…")
            samples, rate = engine.create(self._text, voice=self._voice, speed=1.0, lang=lang)
            _write_wav(self._output, samples, rate)
            self.succeeded.emit(self._output)
        except Exception as exc:  # surface install and model errors in the window
            message = str(exc).strip() or exc.__class__.__name__
            if isinstance(exc, ModuleNotFoundError):
                message += "\n\nInstall with: pip install PySide6 kokoro-onnx"
            self.failed.emit(message)


class Desk(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Tippin TTS")
        self.resize(760, 640)
        self._job: SpeakJob | None = None

        self.script = QPlainTextEdit()
        self.script.setPlaceholderText(
            "The library opens at nine. Please return your books by Friday."
        )
        self.script.setMinimumHeight(220)

        self.voices = QComboBox()
        model = QStandardItemModel()
        first_voice = 0
        for group, items in VOICES:
            header = QStandardItem(group)
            header.setEnabled(False)
            header.setSelectable(False)
            model.appendRow(header)
            for voice_id, label in items:
                row = QStandardItem(label)
                row.setData(voice_id, Qt.ItemDataRole.UserRole)
                if first_voice == 0:
                    first_voice = model.rowCount()
                model.appendRow(row)
        self.voices.setModel(model)
        self.voices.setCurrentIndex(first_voice)

        self.output = QLineEdit(str(Path.home() / "speech.wav"))
        browse = QPushButton("Choose")
        browse.setObjectName("browse")
        browse.clicked.connect(self._choose)

        self.run_button = QPushButton("Run")
        self.run_button.setObjectName("run")
        self.run_button.clicked.connect(self._run)

        self.status = QLabel("Tippin TTS. The first run downloads the Kokoro v1 model.")
        self.status.setObjectName("status")
        self.status.setWordWrap(True)

        self.notices = QPushButton("Notices")
        self.notices.setObjectName("browse")
        self.notices.clicked.connect(self._notices)

        file_row = QHBoxLayout()
        file_row.addWidget(self.output, 1)
        file_row.addWidget(browse)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)
        title = QLabel("Tippin TTS")
        title.setObjectName("title")
        layout.addWidget(title)
        blurb = QLabel("English text to speech. Write the script, choose a voice, pick the wav, and run.")
        blurb.setObjectName("status")
        blurb.setWordWrap(True)
        layout.addWidget(blurb)
        layout.addWidget(QLabel("Script"))
        layout.addWidget(self.script, 1)
        layout.addWidget(QLabel("Voice"))
        layout.addWidget(self.voices)
        layout.addWidget(QLabel("Output file"))
        layout.addLayout(file_row)
        layout.addWidget(self.run_button)
        layout.addWidget(self.notices)
        layout.addWidget(self.status)

    def _notices(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Tippin TTS notices")
        dialog.resize(640, 480)
        text = QPlainTextEdit()
        text.setReadOnly(True)
        text.setPlainText(_notice_text())
        close = QPushButton("Close")
        close.setObjectName("browse")
        close.clicked.connect(dialog.accept)
        box = QVBoxLayout(dialog)
        box.addWidget(text)
        box.addWidget(close)
        dialog.exec()

    def _choose(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save speech",
            self.output.text() or str(Path.home() / "speech.wav"),
            "WAV audio (*.wav)",
        )
        if path:
            if not path.lower().endswith(".wav"):
                path += ".wav"
            self.output.setText(path)

    def _run(self) -> None:
        text = self.script.toPlainText().strip()
        if not text:
            self.status.setText("Write the line you want spoken.")
            return
        voice = self.voices.currentData()
        if not voice:
            self.status.setText("Choose an English voice.")
            return
        output = self.output.text().strip()
        if not output:
            self.status.setText("Choose an output wav file.")
            return
        if not output.lower().endswith(".wav"):
            output += ".wav"
            self.output.setText(output)

        self.run_button.setEnabled(False)
        self.status.setText("Starting…")
        job = SpeakJob(text, str(voice), output)
        job.progress.connect(self.status.setText)
        job.succeeded.connect(self._done)
        job.failed.connect(self._fail)
        job.finished.connect(lambda: self.run_button.setEnabled(True))
        self._job = job
        job.start()

    def _done(self, path: str) -> None:
        self.status.setText(f"Saved {path}")

    def _fail(self, message: str) -> None:
        self.status.setText(message)


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("Tippin TTS")
    app.setOrganizationName("Tippin")
    app.setStyle("Fusion")
    app.setStyleSheet(
        """
        QWidget { background: #141210; color: #f6efe4; font-size: 14px; }
        QLabel#title { font-size: 32px; font-weight: 600; }
        QLabel#status { color: #a89884; }
        QPlainTextEdit, QLineEdit, QComboBox {
            background: #2c2722;
            color: #f6efe4;
            border: 1px solid #3d342c;
            border-radius: 8px;
            padding: 8px;
            selection-background-color: #e0a24b;
            selection-color: #1c1408;
        }
        QPushButton#run {
            background: #e0a24b;
            color: #1c1408;
            border: none;
            border-radius: 8px;
            padding: 10px 18px;
            font-weight: 600;
        }
        QPushButton#run:disabled { background: #3d342c; color: #a89884; }
        QPushButton#browse {
            background: #2c2722;
            color: #f6efe4;
            border: 1px solid #3d342c;
            border-radius: 8px;
            padding: 8px 14px;
        }
        QComboBox QAbstractItemView {
            background: #2c2722;
            color: #f6efe4;
            selection-background-color: #e0a24b;
            selection-color: #1c1408;
        }
        """
    )
    desk = Desk()
    desk.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
