"""
LanguageProcessor
Autor: Finn Krämer
Beschreibung: Erkennt einfache Intents lokal oder fragt Ollama
Gibt bei Kommandos JSON zurück, sonst Text (Smalltalk)
"""

import ollama
import re
import json
from typing import Optional


class LanguageProcessor:
    def __init__(self, config: dict):
        # Konfig
        self.config = config
        self.client = ollama.Client(host="http://127.0.0.1:11434")
        self.conversation_history: list[dict] = []
        self.last_response: str = ""

    def process_text(self, user_text: str) -> Optional[str]:
        # Erst lokale Erkennung, sonst LLM
        direct = self._recognize_intent_locally(user_text)
        if direct:
            print(f"Schneller Intent erkannt: {direct['command']['intent']}")
            return json.dumps(direct)

        # LLM befragen
        print(f"Kein direkter Intent, frage LLM: '{user_text}'")
        llm_response = self.ask_ollama(user_text, isJson=True)

        # fehlerhafte Formatierungen löschen
        llm_response = llm_response.replace("´", "").replace("`", "").replace("json", "")
        self.last_response = llm_response
        print(f"LLM Antwort: {llm_response}")

        # Nur Kommandos (JSON) weitergeben
        if llm_response and llm_response.strip().startswith("{"):
            return llm_response
        return None

    # Letzte reine Textantwort (für Smalltalk)
    def get_last_response(self) -> str:
        return self.last_response

    # Baut Messages mit System-Prompt + kurzem Verlauf, ruft LLM ab
    def ask_ollama(self, prompt: str, isJson: bool) -> str:
        system = self.config["json_prompt"] if isJson else self.config["text_prompt"]
        messages = [
            {"role": "system", "content": system}, # System Prompt -> sozusagen unser fester Prompt
            *self.conversation_history, # Gesprachsverlauf mitgeben
            {"role": "user", "content": prompt}, # gesprochene Anfrage vom Nutzer
        ]
        options = {"num_predict": self.config["max_tokens"]} # Begrenzung der Antwortlänge

        try:
            resp = self.client.chat(model=self.config["agent"], messages=messages, options=options)
            content = (resp.get("message") or {}).get("content", "")
            self.conversation_history.extend([ # Gesprächsverlauf
                {"role": "user", "content": prompt}, # Nutzer
                {"role": "assistant", "content": content}, # Roboter
            ])
            # Die letzten 2 Dialoge werden gespeichert (also 4 "Texte")
            while len(self.conversation_history) > 4:
                self.conversation_history.pop(0)
            return content
        except Exception as e:
            print(f"Fehler bei der Ollama-Abfrage: {e}")
            return "Ich konnte leider keine Verbindung zum Sprachmodell herstellen."

    #Keyword-Erkennung
    def _recognize_intent_locally(self, text: str) -> Optional[dict]:
        intents = {
            "drive_distance": {"keywords": ["fahre vor"]},
            "rotate_in_place": {"keywords": ["dreh dich", "im kreis", "umdrehen", "wende", "rotation"]},
            "cli": {"keywords": ["alle topics", "alle topic", "topics", "zeige topics"]},
            "stop": {"keywords": ["stopp", "halt", "anhalten", "brems"]},
        }

        # Keywörter den Befehlen zuordnen
        t = text.lower()
        for name, cfg in intents.items():
            if any(kw in t for kw in cfg["keywords"]):
                cmd = None
                if name == "drive_distance":
                    # Zahl extrahieren, Default 1 m
                    distance = 1.0
                    m = re.search(r"(\d+(?:[.,]\d+)?|\beinen\b|\bzwei\b)", t)
                    if m:
                        s = m.group(1)
                        distance = 1.0 if s == "einen" else 2.0 if s == "zwei" else float(s.replace(",", "."))
                    cmd = {"intent": "drive_distance", "params": {"distance_m": distance}}

                elif name == "rotate_in_place":
                    # Winkel extrahieren, Default 180°
                    angle = 180.0
                    m = re.search(r"(\d+(?:[.,]\d+)?)", t)
                    if m:
                        angle = float(m.group(1).replace(",", "."))
                    cmd = {"intent": "rotate_in_place", "params": {"angle_deg": angle}}

                elif name == "cli":
                    # Standard: ros2 topic list
                    cmd = {"intent": "cli", "params": {"cmd": "ros2", "args": ["topic", "list"]}}

                elif name == "stop":
                    # Stop
                    cmd = {"intent": "stop", "params": {}}

                if cmd:
                    return {"command": cmd}
        return None
