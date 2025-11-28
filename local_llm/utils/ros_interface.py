"""
RosInterface
Autor: Felix Moser, Finn Krämer
Beschreibung: Verbinde LLM-Kommandos mit ROS2.
"""

import rclpy
import json
import time
import math
import threading
from typing import Callable
from rclpy.node import Node
from std_msgs.msg import String, Empty
from geometry_msgs.msg import Twist
from rclpy.executors import MultiThreadedExecutor

from .commands_schema import parse_command, CommandError, Command


def empty_speak_func(text: str) -> None:
    # Fallback, falls es keine speak-Funktion gibt
    print(f"INFO: 'speak' function not provided. Message: {text}")


class RosInterface:
    def __init__(
        self,
        config: dict,
        speak_func: Callable[[str], None] | None = None,
        ask_ollama: Callable[[str, bool], str] | None = None,
    ):
        # Node-Init + Abhängigkeiten
        print("Initialisiere ROS2 Interface...")
        if not rclpy.ok():
            rclpy.init()

        self.node = rclpy.create_node("llm_controller_node")
        self.config = config
        self.speak = speak_func or empty_speak_func
        self.ask_ollama = ask_ollama or (lambda _prompt, _is_json: "")

        # Publisher
        pub_stop = self.node.create_publisher(Empty, config["topics"]["stop"], 10)
        self.pub_cli = self.node.create_publisher(String, config["topics"]["cli"], 10)
        self.cmd_vel_publisher = self.node.create_publisher(Twist, config["topics"]["cmd_vel"], 10)

        # Intent→Publisher Mapping
        self.publishers = {
            "stop": pub_stop,
            "cli": self.pub_cli,
        }

        # CLI-Result-Subscriber
        self.node.create_subscription(
            String,
            config["topics"]["cli_result"],
            self._result_callback,
            10,
        )
        print("ROS2 Interface ist bereit.")

        # Executor in Hintergrund-Thread
        self.executor = MultiThreadedExecutor()
        self.executor.add_node(self.node)
        self._spin_thread = threading.Thread(target=self.executor.spin, daemon=True)
        self._spin_thread.start()

    def execute_command(self, command_json_str: str) -> None:
        # JSON→Schema validieren und Intent ausführen
        try:
            parsed = parse_command(command_json_str)
            command = parsed.command
            self.speak(f"Verstanden, ich führe {command.intent} aus.")
            self._send_command_to_ros(command)
        except CommandError as e:
            self.speak(f"Entschuldigung, ich konnte den Befehl nicht verarbeiten. Fehler: {e}")
        except Exception as e:
            self.speak(f"Ein unerwarteter Fehler ist aufgetreten: {e}")

    def _send_command_to_ros(self, cmd: Command) -> None:
        # Spezielle Intents direkt behandeln, Rest via Topics
        if cmd.intent == "drive_distance":
            self._execute_drive(cmd.params.distance_m, cmd.params.linear_speed)
            return

        if cmd.intent == "rotate_in_place":
            self._execute_rotate(cmd.params.angle_deg, cmd.params.speed_rad, cmd.params.direction)
            return

        if cmd.intent == "navigate_to_goal":
            self._execute_goal_pose_run(cmd.params.destination)
            return

        publisher = self.publishers.get(cmd.intent)
        if not publisher:
            self.speak(f"Fehler: Kein Publisher für den Intent '{cmd.intent}' konfiguriert.")
            return

        print(f"Sende Kommando via Topic: {cmd.intent} mit Params: {cmd.params}")
        if cmd.intent == "stop":
            publisher.publish(Empty())
        else:  # falls es nicht erkannt wird
            payload = cmd.params.model_dump()
            publisher.publish(String(data=json.dumps(payload)))

    def _result_callback(self, msg: String) -> None:
        # CLI-Ergebnisse auswerten und rückmelden
        print(f"Ergebnis: {msg.data}")
        try:
            data = json.loads(msg.data)
        except json.JSONDecodeError:
            self.speak("Ein ungültiges Ergebnisformat wurde empfangen.")
            return

        if data.get("error"):
            self.speak(f"Bei der Ausführung ist ein Fehler aufgetreten: {data['error']}")
            return

        if data.get("returncode") == 0:
            self.speak("Befehl wurde erfolgreich ausgeführt.")
            # Optional: kurze LLM-Zusammenfassung
            self.speak(self.ask_ollama(msg.data, False))
            stdout = (data.get("stdout") or "").strip()
            if stdout and len(stdout.splitlines()) < 5:
                self.speak(f"Die Ausgabe ist: {stdout}")
        else:
            self.speak("Befehl wurde mit einem Fehlercode beendet.")

    def shutdown(self) -> None:
        # Beenden von Executor und Node
        print("Fahre ROS2-Knoten herunter...")
        try:
            self.executor.shutdown()
        except Exception:
            pass
        self.node.destroy_node()
        rclpy.shutdown()
        try:
            self._spin_thread.join(timeout=1)
        except Exception:
            pass

    def _execute_drive(self, distance: float, speed: float) -> None:
        # Geradeaus fahren (negatives Vorzeichen -> Rückwärtsfahren)
        if not speed or speed == 0:
            self.speak("Geschwindigkeit fehlt")
            return

        twist = Twist()
        twist.linear.x = abs(speed) if distance >= 0 else -abs(speed)

        duration = abs(distance / speed)
        drive_factor = self.config.get("motion_correction", {}).get("drive_factor", 1.0)
        self._publish_for_duration(twist, duration * drive_factor)

    def _execute_rotate(self, angle_deg: float, speed_rad: float, direction: str) -> None:
        # Drehen um Z-Achse (links/rechts per Vorzeichen)
        speed = abs(speed_rad) if speed_rad and speed_rad > 0 else 0.6
        twist = Twist()
        twist.angular.z = speed if direction == "left" else -speed

        angle_rad = math.radians(abs(angle_deg))
        duration = angle_rad / speed if speed > 0 else 0.0
        rotate_factor = self.config.get("motion_correction", {}).get("rotate_factor", 1.0)
        self._publish_for_duration(twist, duration * rotate_factor)

    def _publish_for_duration(self, twist_msg: Twist, duration: float) -> None:
        # Twist für Dauer periodisch senden
        print(f"Bewege für {duration:.2f} Sekunden...")
        end_time = time.time() + max(0.0, duration)
        while time.time() < end_time:
            self.cmd_vel_publisher.publish(twist_msg)
            time.sleep(0.1)
        self.cmd_vel_publisher.publish(Twist())
        print("Bewegung beendet.")

    def _execute_goal_pose_run(self, destination_name: str):
        # Zielname → Koordinaten aus Config → CLI-Aufruf publizieren
        dest = destination_name.lower()
        coords = self.config['destinations'].get(dest)
        if not coords:
            self.speak(f"Entschuldigung, das Ziel '{dest}' kenne ich nicht.")
            return

        command_to_run = "ros2" # ros2 goalPose starten (siehe ToDo)
        args = [
            "run", "ros2_llm", "goalpose",
            "--ros-args",
            "-p", f"goal_x:={coords['x']}",
            "-p", f"goal_y:={coords['y']}",
            "-p", f"goal_z:={coords['z']}",
            "-p", f"goal_w:={coords['w']}",
        ]

        payload = {"cmd": command_to_run, "args": args}
        print(f"🚀 Sende Navigations-Kommando via CLI: {command_to_run} {' '.join(args)}")
        self.pub_cli.publish(String(data=json.dumps(payload)))
