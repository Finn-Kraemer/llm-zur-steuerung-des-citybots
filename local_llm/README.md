## Getting Started

Bitte stellt am Anfang sicher, dass die benötigte [zusätzliche Software](#installationsbefehle-für-zusätzliche-software) installiert ist.

### Voraussetzungen

- Python 3.10+ (Sollte durch `uv` automatisch eingerichtet werden)
- **ROS2 Humble**
- **Ollama**: Muss installiert und gestartet sein. Lade dir ein Modell herunter, z.B. `ollama pull gemma3:1b`.
- Ein funktionierendes Mikrofon und Lautsprecher.
- **uv** package and project manager installiert

### Installation

1.  **Klone das Repository:**
    ```bash
    git clone <repository-url>
    cd local_llm
    ```

2.  **Installiere die Python-Abhängigkeiten:**
    Das Projekt nutzt `uv`.
    ```bash
    uv sync
    ```
    *Hinweis: Je nach System können zusätzliche Bibliotheken wie `portaudio` für `sounddevice` erforderlich sein. Siehe hierfür Fehler*

3.  **Lade die Modelle herunter:**
    - **Vosk**: Das Modell `vosk-model-small-de-0.15` muss im Projektverzeichnis vorhanden sein.
    - **Whisper & Coqui TTS**: Werden beim ersten Start automatisch heruntergeladen und im Cache gespeichert.

### Konfiguration

Passe die **`config.yaml`**-Datei an.

Beispiel Konfigurationen:
- **`agent`**: Ändere den Namen des Ollama-Modells (z.B., `gemma3:1b`).
- **`startword`**: Ändere das Aktivierungswort.
- **`topics`**: Passe die ROS2-Topic-Namen an dein Roboter-Setup an.
- **`destinations`**: Trage hier die bekannten Navigationsziele mit ihren exakten Koordinaten auf der Karte ein.
*Für weitere Infos siehe Kommentare `config.yaml`*

## Benutzung

### Lokales LLM starten

Das System besteht aus zwei Hauptkomponenten, die in **separaten Terminals** gestartet werden müssen.

1.  **Terminal 1:** Starte den CLI Action Node
    Dieser Knoten muss laufen, damit Befehle wie "zeige alle topics" funktionieren.
    ```bash
    # ROS2- und Python-Umgebung sourcen
    source /opt/ros/humble/setup.bash
    source .venv/bin/activate

    # ROS Domain setzen
    export ROS_DOMAIN_ID=169

    # Knoten starten
    uv run nodes/ros2_cmd_execute.py
    ```

2.  **Terminal 2:** Starte das Programm
    ```bash
    # ROS2- und Python-Umgebung sourcen
    source /opt/ros/humble/setup.bash
    source .venv/bin/activate

    # ROS Domain setzen
    export ROS_DOMAIN_ID=169

    # Programm starten
    uv run main.py
    ```

### VolksBot starten

Damit ist das Programm soweit bereit.

Um auch einen Roboter fahren zu lassen muss dieser auch noch gestartet werden.

*Das Programm wurde mit dem VolksBot getestet. Die folgenden Befehle sind daher für den VolksBot.*

1.  **Terminal 1:** volksbot_driver
    ```bash
    # In den ROS2_WorkSpace wechseln
    cd ros2_ports_ws/

    # WorkSpace sourcen
    source install/setup.bash

    # driver starten
    ros2 launch volksbot_driver volksbot.py
    ```

2.  **Terminal 2:** urg_node
    ```bash
    # In den ROS2_WorkSpace wechseln
    cd ros2_ports_ws/

    # WorkSpace sourcen
    source install/setup.bash

    # urge_node starten
    ros2 launch urg_node2 urg_node2.launch.py
    ```

3.  **Terminal 3:** static_transform
    ```bash
    # In den ROS2_WorkSpace wechseln
    cd ros2_ports_ws/

    # WorkSpace sourcen
    source install/setup.bash

    # static_transform starten
    ros2 run tf2_ros static_transform_publisher 0 0 0 0 0 0 base_link laser
    ```

### Beispiel-Befehle
- "Thomas, fahre zwei Meter vorwärts."
- "Thomas, bring mich zur Mensa."
- "Thomas, zeig mir alle deine Topics."
- "Thomas, dreh dich um."

---
## Installationsbefehle für zusätzliche Software
### Ollama installieren
```bash
# Linux
curl -fsSL https://ollama.com/install.sh | sh

# Model herunterladen
ollama pull gemma3:1b

# Server starten
ollama serve

# bei dem Fehler *Error: listen tcp 127.0.0.1:11434: bind: address already in use* sollte alles funktionieren
```

### UV Installieren
```bash
# Linux.
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Bekannte Fehler
```bash
# Falls Rust Compiler fehlt
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh

# PortAudio Fehler
sudo apt-get install portaudio19-dev
```


