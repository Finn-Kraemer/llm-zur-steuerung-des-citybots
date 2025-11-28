# Erweiterung der ROS-Schnittstelle

Dieses Dokument beschreibt, wie Sie die ROS-Schnittstelle erweitern können, um neue Sprachbefehle zu unterstützen.

## Überblick

Die Umwandlung eines Sprachbefehls in eine Roboteraktion folgt diesen Schritten:

1.  Das LLM generiert aus dem Befehlstext ein JSON-Objekt.
2.  Dieses JSON wird anhand eines vordefinierten Schemas in `commands_schema.py` validiert.
3.  Die `RosInterface`-Klasse in `ros_interface.py` empfängt das validierte Kommando.
4.  Eine interne Methode (`_send_command_to_ros`) leitet das Kommando an die zuständige Handler-Funktion weiter, die entweder eine spezielle Logik ausführt (z. B. für Fahrbefehle) oder eine Nachricht auf einem ROS2-Topic publiziert.

## Schritt-für-Schritt-Anleitung

Um einen neuen Befehl hinzuzufügen, müssen die folgenden drei Bereiche angepasst werden.

*Die folgenden Code-Schnipsel sind als illustrative Beispiele gedacht und müssen an den jeweiligen Anwendungsfall angepasst werden.*

-----

### Schritt 1: Kommando-Schema erweitern

Öffnen Sie die Datei `local_llm/utils/commands_schema.py`.

1.  **Parameter-Klasse definieren (falls nötig):** Wenn Ihr Befehl Parameter benötigt (z. B. eine Zielhöhe), erstellen Sie eine neue Pydantic-Klasse.

    ```python
    # in commands_schema.py

    class BeispielBefehlParams(BaseModel):
        """Parameter für den Beispiel-Befehl"""
        model_config = ConfigDict(extra="forbid", frozen=True)
        height: float = Field(description="Zielhöhe in Metern")
    ```

2.  **`intent` und `params` in `Command` hinzufügen:** Erweitern Sie die `Literal`-Typen für `intent` und die Union für `params`.

    ```python
    # in commands_schema.py in der Klasse "Command"

    class Command(BaseModel):
        """Kommando mit Intent und zugehörigen Parametern"""
        model_config = ConfigDict(extra="forbid", frozen=True)
        intent: Literal[
            "rotate_in_place", "drive_distance", "stop", "cli",
            "navigate_to_goal", "beispiel_befehl"  # <-- Neuer Intent
        ]
        params: (
            RotateParams | DriveDistanceParams | StopParams | CliParams |
            NavigateToGoalParams | BeispielBefehlParams  # <-- Neue Parameter-Klasse
        )
    ```

-----

### Schritt 2: Handler-Logik in `RosInterface` implementieren

1.  **Topic in `config.yaml` hinzufügen (falls nötig):** Gehen Sie in die `config.yaml` und fügen Sie unter `topics:` Ihr neues Topic mit einem eindeutigen Namen hinzu.

    ```yaml
    # in config.yaml
    topics:
      # ... andere Topics
      beispiel_topic: "/beispiel_topic"
    ```

2.  **Publisher in `ros_interface.py` erstellen:** Öffnen Sie `ros_interface.py` und fügen Sie die Logik zur Ausführung des neuen Befehls hinzu.

    ```python
    # in ros_interface.py im Konstruktor

    class RosInterface:
        def __init__(self, ...):
            # ... (existierende Publisher)
            pub_stop = self.node.create_publisher(Empty, config["topics"]["stop"], 10)
            self.pub_cli = self.node.create_publisher(String, config["topics"]["cli"], 10)
            
            # Neuer Publisher für den Beispiel-Befehl
            pub_beispiel_befehl = self.node.create_publisher(String, config["topics"]["beispiel_topic"], 10)

            # Intent->Publisher Mapping erweitern (wichtig: existierende Einträge nicht löschen!)
            self.publishers = {
                "stop": pub_stop,
                "cli": self.pub_cli,
                "beispiel_befehl": pub_beispiel_befehl,  # <-- Neues Mapping hinzufügen
            }
            # ...
    ```

3.  **Befehl in `_send_command_to_ros` behandeln:** Für einfache Befehle, die nur eine Nachricht publizieren, müssen Sie hier **nichts weiter tun**. Die Methode `_send_command_to_ros` ist bereits so aufgebaut, dass Sie den neuen Intent im `publishers`-Dictionary findet und die Parameter als JSON-String auf dem zugehörigen Topic sendet.

    Nur wenn Ihr Befehl eine **komplexe Logik** erfordert (wie die Bewegungsbefehle `_execute_drive` oder `_execute_rotate`), sollten Sie eine eigene Handler-Methode schreiben und diese am Anfang von `_send_command_to_ros` aufrufen:

    ```python
    # in ros_interface.py

    def _send_command_to_ros(self, cmd: Command) -> None:
        # Eigene Handler-Methode für spezielle Logik
        if cmd.intent == "drive_distance":
             self._execute_drive(cmd.params.distance_m, cmd.params.linear_speed)
             return
        
        # ... (andere spezielle Handler)

        # Der generische Teil unten kümmert sich automatisch um "beispiel_befehl"
        publisher = self.publishers.get(cmd.intent)
        # ... (Rest der Methode)
    ```

-----

### Schritt 3: Dem LLM den Befehl beibringen

Damit das LLM den Befehl auch umsetzen kann, muss dieser im System-Prompt eingepflegt werden.

Dafür öffnen Sie die `config.yaml` und erweitern den `json_prompt`:

```yaml
# in config.yaml unter "json_prompt"

# ... (andere Befehlsbeschreibungen)
6. Wenn der Nutzer will, dass der Roboter eine Beispielaktion durchführt:
   {"command": {"intent": "beispiel_befehl", "params": {"height": "<Zielhöhe in Metern>"}}}
  
BEISPIELE:
  - Nutzer: "Führe die Beispielaktion auf einer Höhe von 2.5 Metern aus."
    --> {"command": {"intent": "beispiel_befehl", "params": {"height": 2.5}}}
```

**Wichtig:** Achten Sie darauf, dass die Schlüssel im JSON (z.B. `"height"`) exakt mit den Feldnamen in Ihrer Pydantic-Klasse (`BeispielBefehlParams`) übereinstimmen.

Damit ist die Erweiterung abgeschlossen. Das System kann nun den neuen Befehl verarbeiten, validieren und über ROS2 ausführen.