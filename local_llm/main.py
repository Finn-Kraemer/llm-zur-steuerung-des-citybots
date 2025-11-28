"""
Main
Autor: Finn Krämer, Pascal Grosch, Felix Moser
Beschreibung: Initialisiert Audio-, Sprach- und ROS-Module und führt die Hauptschleife aus.
"""

from utils.ros_interface import RosInterface
from utils.audio_handler import AudioHandler
from utils.language_processor import LanguageProcessor
from utils.config_loader import load_config
import time

# --- Hauptschleife ---
def main():
    # Setup: Konfiguration laden
    config = load_config()
    audio_handler = AudioHandler(config)                         # Audio I/O, STT, TTS
    language_processor = LanguageProcessor(config)               # LLM + Intent-Erkennung
    ros_interface = RosInterface(config, audio_handler.speak,    # ROS2 Bridge + Feedback
                                 language_processor.ask_ollama)

    audio_handler.speak("Ich bin bereit")

    # Endlosschleife: Startwort -> Aufnahme -> Verarbeitung -> Ausführung/Antwort
    while True:
        audio_handler.listen_for_startword()                     # wartet auf Startwort
        user_text = audio_handler.listen_for_command()           # nimmt Befehl auf

        if not user_text:
            continue                                             # nichts verstanden -> neuer Versuch

        command_json = language_processor.process_text(user_text)# Intent/JSON oder Smalltalk

        if command_json:
            ros_interface.execute_command(command_json)          # führt ROS-Aktion aus
        else:
            llm_response = language_processor.get_last_response()# Smalltalk-Antwort
            audio_handler.speak(llm_response)

if __name__ == "__main__":
    main()
