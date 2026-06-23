from __future__ import annotations

import logging
import threading
import wave
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Callable


LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class TranscriptionResult:
    text: str
    engine: str
    error: str | None = None


class SpeechManager:
    """Records microphone input and converts Polish speech to text."""

    def __init__(self, sample_rate: int = 16_000, channels: int = 1) -> None:
        self.sample_rate = sample_rate
        self.channels = channels
        self._stream = None
        self._frames: list[bytes] = []
        self._lock = threading.Lock()
        self._recording = False

    @property
    def is_recording(self) -> bool:
        return self._recording

    def start_recording(self) -> None:
        if self._recording:
            return
        try:
            import sounddevice as sd
        except ImportError as exc:
            raise RuntimeError("sounddevice is not installed.") from exc

        with self._lock:
            self._frames = []

        def callback(indata, frames, time_info, status) -> None:  # type: ignore[no-untyped-def]
            if status:
                LOGGER.warning("Microphone stream status: %s", status)
            with self._lock:
                self._frames.append(indata.copy().tobytes())

        try:
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype="int16",
                callback=callback,
            )
            self._stream.start()
            self._recording = True
            LOGGER.info("Started recording")
        except Exception as exc:
            LOGGER.exception("Could not start microphone recording")
            self._stream = None
            raise RuntimeError(f"Could not start microphone recording: {exc}") from exc

    def stop_recording(self) -> Path:
        if not self._recording:
            raise RuntimeError("Recording is not active.")

        try:
            if self._stream is not None:
                self._stream.stop()
                self._stream.close()
        finally:
            self._stream = None
            self._recording = False

        with self._lock:
            audio_bytes = b"".join(self._frames)
            self._frames = []

        if not audio_bytes:
            raise RuntimeError("No audio was captured.")

        temp_file = NamedTemporaryFile(prefix="inspection_note_", suffix=".wav", delete=False)
        temp_path = Path(temp_file.name)
        temp_file.close()
        with wave.open(str(temp_path), "wb") as audio_file:
            audio_file.setnchannels(self.channels)
            audio_file.setsampwidth(2)
            audio_file.setframerate(self.sample_rate)
            audio_file.writeframes(audio_bytes)
        LOGGER.info("Saved recording to %s", temp_path)
        return temp_path

    def transcribe_async(
        self,
        audio_path: str | Path,
        on_complete: Callable[[TranscriptionResult], None],
        on_status: Callable[[str], None] | None = None,
    ) -> threading.Thread:
        thread = threading.Thread(
            target=self._transcribe_worker,
            args=(Path(audio_path), on_complete, on_status),
            daemon=True,
        )
        thread.start()
        return thread

    def _transcribe_worker(
        self,
        audio_path: Path,
        on_complete: Callable[[TranscriptionResult], None],
        on_status: Callable[[str], None] | None,
    ) -> None:
        if on_status:
            on_status("Transcribing with faster-whisper...")
        result = self._transcribe_faster_whisper(audio_path)
        if result.text:
            on_complete(result)
            return

        if on_status:
            on_status("Trying openai-whisper...")
        openai_result = self._transcribe_openai_whisper(audio_path)
        if openai_result.text:
            on_complete(openai_result)
            return

        if on_status:
            on_status("Trying Google speech recognition...")
        google_result = self._transcribe_google(audio_path)
        if google_result.text:
            on_complete(google_result)
            return

        error = google_result.error or openai_result.error or result.error or "Speech recognition failed."
        on_complete(TranscriptionResult(text="", engine="none", error=error))

    def _transcribe_faster_whisper(self, audio_path: Path) -> TranscriptionResult:
        try:
            from faster_whisper import WhisperModel

            model = WhisperModel("base", device="cpu", compute_type="int8")
            segments, _info = model.transcribe(str(audio_path), language="pl")
            text = " ".join(segment.text.strip() for segment in segments).strip()
            return TranscriptionResult(text=text, engine="faster-whisper")
        except Exception as exc:
            LOGGER.warning("faster-whisper transcription unavailable: %s", exc)
            return TranscriptionResult(text="", engine="faster-whisper", error=str(exc))

    def _transcribe_openai_whisper(self, audio_path: Path) -> TranscriptionResult:
        try:
            import whisper

            model = whisper.load_model("base")
            result = model.transcribe(str(audio_path), language="pl")
            text = str(result.get("text", "")).strip()
            return TranscriptionResult(text=text, engine="openai-whisper")
        except Exception as exc:
            LOGGER.warning("openai-whisper transcription unavailable: %s", exc)
            return TranscriptionResult(text="", engine="openai-whisper", error=str(exc))

    def _transcribe_google(self, audio_path: Path) -> TranscriptionResult:
        try:
            import speech_recognition as sr

            recognizer = sr.Recognizer()
            with sr.AudioFile(str(audio_path)) as source:
                audio = recognizer.record(source)
            text = recognizer.recognize_google(audio, language="pl-PL")
            return TranscriptionResult(text=text, engine="speech_recognition/google")
        except Exception as exc:
            LOGGER.warning("Google speech recognition unavailable: %s", exc)
            return TranscriptionResult(text="", engine="speech_recognition/google", error=str(exc))
