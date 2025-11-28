# bestehende Baustellen / Anknüpfungspunkte

## **ROS2 Navigation**

Das ROS2-Workspace "ros2" beinhaltet das Package "ros2_llm", welches eingerichtet wurde, um Befehle wie "fahre zur Mensa" zu ermöglichen. 
Da bisher der Volksbot verwendet wurde, ist alles auf nav2-bringup ausgerichtet. Aus Zeitgründen haben wir jedoch die Inbetriebnahme von nav2 für den Volksbot nicht mehr geschafft.
Hinweis: erstmal ```colcon build``` im ros2 Ordner ausführen, um darin weiter zu arbeiten.

Die Launchfile ist so vorbereitet, dass damit die Hauptfunktionen der LLM main.py und ros2_cmd_execute.py gestartet werden können und die auskommentierten nav2-bringup Befehle ersetzt werden können.
Befehl: ``ros2 launch ros2_llm launch.py``
Die goalPose.cpp Node ist darauf ausgelegt, gestartet zu werden, eine Verbindung mit nav2 herzustellen, die goalPose zu senden und dann sich wieder zu beenden.
Befehl:``ros2 run ros2_llm goalpose --ros-args -p goal_x:=? -p goal_y:=? -p goal_z:=? -p goal_w:=?`` 
Dieser Befehl ist bereits in der Funktion _execute_goal_pose_run vordefiniert und der Prompt (in der config.yaml) enthält bereits ein Schema um die Koordinaten dieser Funktion zu übergeben, also muss die goalPose.cpp nur auf das neue Navigationsprogramm angepasst werden (zusammen mit der config und map).

**Kurzgefasst**: Die Launchfile ist vorbereitet das Hauptprogramm zu starten und eine Node zum Senden von goalPoses existiert, muss aber zusammen mit der config und map auf das jeweilige Navigationsprogramm angepasst werden.

## Geschwindigkeit / Optimierung

### Startworterkennung (Vosk)
Die Startworterkennung ist bereits gut, könnte jedoch in einem gemeinsamen Modell mit den Kommandos erkannt werden, so dass man keine kleine Pause nach dem Startwort braucht, um das Kommando zu geben.
Die beiden verwendeten Modelle sind jedoch beide dafür nicht geeignet, da sie entweder die Startwörter oder die restlichen Kommandos nicht richtig erkannt haben. Deswegen haben wir es aufgeteilt.

### Kommandos transkribieren (faster-whisper)
Faster-whisper läuft bisher auf der CPU und könnte einen hohen Geschwindigkeitsboost bekommen, wenn es erfolgreich auf CUDA umgestellt wird. Wir blieben bei mehreren Versuchen erfolglos aufgrund von sämtlichen Kompatibilitätsproblemen. 

### Text-To-Speech (Coqui TTS)
Coqui TTS läuft bisher ebenfalls auf CPU auf somit auf reduzierter Geschwindigkeit. Hier liegen die gleichen Probleme vor. Ebenfalls wird unser ausgewähltes Modell verlangsamt durch englische Begriffe. Indem wir jeden Satz einzelnd dem Modell übergeben und beim Aussprechen den nächsten Satz bereits verarbeiten, ist die Zeit bis zur Aussprache damit auf den ersten Satz reduziert.

**Zusätzliche Optimierungsidee**: Vordefinierte Liste an Sätzen wie "Befehl wurde erfolgreich ausgeführt" oder z.B. eine Liste mit Witzen im Prompt beim Start des Programms verarbeiten und vor der TTS Verarbeitung mit einer if-Abfrage prüfen, ob es nicht schon vorverarbeitet ist.

### LLM (Ollama)
Beim Bearbeiten von Anfragen ans LLM, liegt die Auslastung der GPU bei 99%, also ist hier wohl eher die Hardware die Einschränkung. Damit liegen die Optionen zur Beschleunigung eher bei der Auswahl von einem neuen Gerät, einem noch kleinere Modellen oder der Optimierung von Prompts.
Wir haben bereits ein sehr kleines Modell ausgesucht (gemma3:1b), um mehr auf Geschwindigkeit als auf Qualität zu setzen, sind jedoch zufrieden mit den Ergebnissen.
Ebenfalls haben wir als kleinen Geschwindigkeitsboost die Keywords für die häufigsten Befehle erkennen lassen und bei diesen erst gar nicht das LLM gefragt, sondern direkt ausgeführt (siehe Funktion _recognize_intent_locally)

Optimierungsversuche: TensorRT-LLM oder Pytorch könnten mit CUDA vielleicht die GPU effizienter nutzen, wir haben jedoch nach 18h+ voller Kompatibilitätsprobleme diesen Versuch abgebrochen.

### Qualität der LLM
Die Prompts werden nie perfekt sein und könnten immer noch mehr Qualität der Antworten herausholen. Bei intensiver Beschäftigung, kann man hier auch noch Optimierungen anfertigen. Ebenfalls können kleine Add-Ons, wie eine Witze-Beispielsliste, dem Prompt hinzugefügt werden, um die Qualität der Witze zu erhöhen. 

**Kurzgefasst**: Optimierung möglich durch CUDA Kompatibilität herstellen und kleinere Verfeinerungen

## Umstieg auf den EDAG CityBot
Wie bereits im ROS2 Abschnitt genannt, war die Aufgabe dieses Programm auf den EDAG CityBot zuzuschneiden, jedoch hatte der CityBot Probleme und wir mussten auf den Volksbot umsteigen. 
Somit wäre die zentrale Aufgabe das ROS2 Workspace und das Mikrofon und den Lautsprecher mit dem reComputer / Jetson zu verbinden.

Hierfür sollte auch der silence_threshold in der config.yaml angepasst werden. Dieser gibt an, wie laut die Umgebungsgeräusche sein müssen, um nicht mehr als Stille erkannt zu werden. Das testet man am besten, indem man bei der Funktion listen_for_command die Energie ein print("Lautstärke:", energy) hinzufügt und mit dem Mikrofon testet.
Silence_chunks_needed und timeout_seconds in der config.yaml sollten sich in dem Kontext auch nochmal angegucht werden (Erklärungen in der Datei).