# LLM zur Steuerung des Citybots

Dieses Projekt soll die Steuerung eines Roboters (CityBot) mithilfe von natürlichen Sprachkommandos ermöglichen. Es nutzt lokale Modelle für Speech-to-Text, die Verarbeitung durch ein Large Language Model (LLM) und die Umwandlung in ROS2-Befehle.

Die Autoren bzw. Hauptersteller eines Moduls stehen im Code immer ganz oben. Generell kann aber gesagt werden, dass alle Gruppenmitglieder gleichviel gearbeitet haben. Auch wenn nicht alles direkt im Endprodukt sichbar ist.

- **[Projektarchitektur](#projektarchitektur)**
- **[Abhängigkeiten](#abhängigkeiten)**
- **[Installation und Start](#installation-und-start)**
- **[Erweiterung der ROS-Schnittstelle](#erweiterung-der-ros-schnittstelle)**
- **[Getestetes System](#getestetes-system)**
- **[To-Do's](./local_llm/ToDo.md)**

-----

## Projektarchitektur
Das System ist modular aufgebaut und besteht aus den folgenden Hauptkomponenten, die in `local_llm/main.py` initialisiert werden:

- **`AudioHandler`**: Verantwortlich für die Audio-Ein- und Ausgabe. Er lauscht auf ein Startwort, nimmt danach den Befehl des Benutzers auf, wandelt ihn mittels Speech-to-Text (STT) in Text um und gibt Antworten des Systems per Text-to-Speech (TTS) aus.

- **`LanguageProcessor`**: Verarbeitet den erkannten Text. Er nutzt ein LLM (Ollama), um die Absicht (Intent) des Nutzers zu erkennen und in ein strukturiertes JSON-Format zu überführen.

- **`RosInterface`**: Dient als Brücke zu ROS2. Diese Klasse empfängt das JSON-Objekt vom `LanguageProcessor`, validiert es und führt den entsprechenden ROS2-Befehl aus, indem sie Nachrichten auf den passenden Topics publiziert.


Der Ablauf ist eine Endlosschleife:
1. Warten auf das Startwort.
2. Aufnahme des Sprachbefehls.
3. Umwandlung der Sprache in Text.
4. Verarbeitung des Textes durch das LLM zur Befehls-JSON-Generierung.
5. Ausführung des Befehls über die ROS2-Schnittstelle.

-----

## Abhängigkeiten
Für das Projekt werden sowohl Python-Pakete als auch ROS2-Pakete benötigt.

### Python-Abhängigkeiten
Die Python-Pakete sind in der `pyproject.toml`-Datei definiert und können mit `uv sync` installiert werden.

Dazu gehören unter anderem:

- `faster-whisper` für die Spracherkennung
- `ollama` für die Interaktion mit dem LLM
- `simpleaudio` und `sounddevice` für die Audioverarbeitung
- `tts` für die Sprachsynthese
- `vosk` für die Startworterkennung

### ROS2-Abhängigkeiten
Da das System über ROS mit dem Roboter kommuniziert, wird ROS2 Humble benötigt

### System-Abhängigkeiten
Zusätzlich werden einige System-Tools benötigt:

- **Ollama**: Zum Ausführen der lokalen Sprachmodelle.
- **UV**: Ein schneller Python-Paketmanager.

-----

## Installation und Start
Die grundlegenden Schritte zur Inbetriebnahme sind in der `local_llm/README.md` beschrieben.

Siehe dafür: **[Getting Started](./local_llm/README.md)**

-----

## Erweiterung der ROS-Schnittstelle
Eine detaillierte Anleitung zur Erweiterung der ROS-Schnittstelle um neue Befehle finden Sie in der **[Erweiterung der ROS-Schnittstelle](./local_llm/Erweiterung_des_ROS-Schnittstelle.md)**.

-----

## Getestetes System
Das Projekt wurde erfolgreich unter **Ubuntu 22.04 LTS** mit dem **VolksBot** der Hochschule Fulda getestet.
