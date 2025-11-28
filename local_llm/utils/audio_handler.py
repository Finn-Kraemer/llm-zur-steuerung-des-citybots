"""
AudioHandler
Autor: Pascal Grosch
Beschreibung: Zuständig für Audioverarbeitung – Startworterkennung (Vosk),
Spracherkennung (Whisper) und Sprachsynthese (Coqui TTS).
"""

import sounddevice as sd
import vosk
import json
import queue
import numpy as np
from faster_whisper import WhisperModel
import torch
from TTS.api import TTS
import simpleaudio as sa
import re

class AudioHandler:
    def __init__(self, config: dict):
        # Setup Modelle für Erkennung und Ausgabe
        print("Initialisiere Audio Handler...")
        self.config = config
        self.audio_queue = queue.Queue()

        # Vosk für Startwort
        try:
            vosk_model = vosk.Model(config['vosk_model_path'])
            self.recognizer = vosk.KaldiRecognizer(vosk_model, config['sample_rate'])
        except Exception as e:
            print(f"FATAL: Fehler beim Laden des Vosk-Modells: {e}")
            raise

        # Whisper für Transkription
        print(f"Lade Whisper-Modell: {config['whisper_model']}...")
        self.whisper_model = WhisperModel(
            config['whisper_model'], device="cpu", compute_type="int8"
        )

        # Coqui TTS für Sprache
        print(f"Lade Coqui TTS-Modell: {config['coqui_model_name']}...")
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Verwende Gerät für Coqui TTS: {device}")
        self.tts_model = TTS(model_name=config['coqui_model_name']).to(device)
        print("Audio Handler ist bereit.")

    def _audio_callback(self, indata, frames, time, status):
        # Legt Audio-Daten in Queue ab
        if status:
            print(f"Audio Status: {status}")
        self.audio_queue.put(bytes(indata))

    def speak(self, text: str):
        # Wandelt Text in Sprache um
        print(f"Antwort: {text}")
        try:
            first_sentence = True
            # Entfernt Sonderzeichen, trennt in Sätze
            text = re.sub(r'[^a-zA-ZäöüÄÖÜß0-9.,!? ]+', '', text)
            text = re.split(r'(?<=[.!?]) +', text)
            for t in text:
                audio_data = self.tts_model.tts(text=t)
                audio_np = np.array(audio_data, dtype=np.float32)
                if not first_sentence:
                    sd.wait() # Wartet erst nach Berechnung des nächsten Satzes
                first_sentence = False
                sd.play(audio_np, samplerate=22050)  # Standard-SampleRate
            sd.wait()
        except Exception as e:
            print(f"Fehler beim TTS: {e}")

    def listen_for_startword(self):
        # Erkennt Startwort über Vosk
        cfg_audio = self.config
        startword = cfg_audio['startword']
        print(f"Warte auf Startwort '{startword}'...")
        with sd.RawInputStream(
            samplerate=cfg_audio['sample_rate'],
            blocksize=cfg_audio['blocksize'],
            channels=1,
            dtype='int16',
            callback=self._audio_callback
        ):
            while True:
                data = self.audio_queue.get() # Audioblöcke sammeln
                if self.recognizer.AcceptWaveform(data): # testen, ob Audio erkannt wurde
                    try:
                        result = json.loads(self.recognizer.Result())
                    except json.JSONDecodeError:
                        continue
                    text = result.get("text", "").lower()
                    if startword.lower() in text: # testen, ob startword genannt wurde
                        try:
                            wave_object = sa.WaveObject.from_wave_file(cfg_audio['sound_file']) # Bestätigungssound spielen
                            wave_object.play().wait_done()
                        except Exception:
                            pass
                        print("Startwort erkannt!")
                        return

    def listen_for_command(self) -> str:
        # Nimmt Sprache auf bis zur Pause
        cfg_rec = self.config['recording']
        print("Zuhörmodus aktiv.")
        audio_data = []
        silent_chunks = 0
        max_chunks = int(
            (cfg_rec['timeout_seconds'] * self.config['sample_rate'])
            / self.config['blocksize']
        ) # Berechnung der maximalen Zeit bis Aufnahmestop

        with sd.InputStream(
            samplerate=self.config['sample_rate'],
            channels=1,
            dtype='int16',
            blocksize=self.config['blocksize']
        ) as stream:
            for _ in range(max_chunks):
                data, _ = stream.read(self.config['blocksize'])
                audio_data.append(data) # Audioblock speichern
                energy = float(np.mean(np.square(data.astype(np.float32)))) # Energielevel berechnen, um auf Stille zu testen
                silent_chunks = silent_chunks + 1 if energy < cfg_rec['silence_threshold'] else 0 # wenn genug Stille am Stück kam, Aufnahme beenden
                if silent_chunks > cfg_rec['silence_chunks_needed']:
                    print("Stille erkannt, Aufnahme beendet.")
                    break

        # Falls nichts aufgenommen wurde
        if not audio_data:
            return ""
        # Rohdaten vorbereiten für Whisper
        full_audio = np.concatenate(audio_data, axis=0)
        audio_float32 = full_audio.flatten().astype(np.float32) / 32768.0
        # In Text umwandeln
        segments, _ = self.whisper_model.transcribe(audio_float32, language="de")
        transcription = "".join(segment.text for segment in segments).strip()
        print(f"Du hast gesagt: '{transcription}'")
        return transcription
