"""
CLI Action Node
Autor: Felix Moser
Beschreibung: Führt erlaubte CLI-Befehle (z. B. ros2) aus, hört auf /actions/cli 
und gibt Ergebnisse auf /actions/cli_result zurück.
"""

from __future__ import annotations

import json as _json
import os as _os
import shlex as _shlex
import signal as _signal
import subprocess as _sub
import time as _time
from dataclasses import dataclass as _dataclass

import rclpy as _rclpy
from rclpy.node import Node as _Node
from rclpy.qos import QoSProfile as _QoS, ReliabilityPolicy as _Rel, HistoryPolicy as _Hist
from std_msgs.msg import String as _RosString
from rich.console import Console as _Console
from rich.panel import Panel as _Panel
import typer as _typer

_console = _Console()
_app = _typer.Typer(add_completion=False)

# Erlaubte und verbotene Tokens
ALLOWED_CMDS = {"ros2"}  
DENY_TOKENS = {"&&", "|", ";", ">", ">>", "<", "`", "$()"}

# Konfigurationsdaten
@_dataclass
class CliCfg:
    in_topic: str = "/actions/cli"
    result_topic: str = "/actions/cli_result"
    workspace: str = _os.getcwd()
    timeout_s: int = 20

# Node für CLI-Befehle
class CliActionNode(_Node):
    def __init__(self, cfg: CliCfg):
        super().__init__("cli_action_node")
        self.cfg = cfg
        qos = _QoS(reliability=_Rel.RELIABLE, history=_Hist.KEEP_LAST, depth=10)
        # Subscriber und Publisher
        self.sub = self.create_subscription(_RosString, cfg.in_topic, self._on_cmd, qos)
        self.pub_result = self.create_publisher(_RosString, cfg.result_topic, qos)
        _console.print(_Panel.fit(
            f"[bold green]CLIAction[/] in=[cyan]{cfg.in_topic}[/] → result=[magenta]{cfg.result_topic}[/] cwd=[white]{cfg.workspace}[/]",
            title="ROS 2",
        ))

    # Verarbeitung eingehender Kommandos
    def _on_cmd(self, msg: _RosString):
        try:
            data = _json.loads(msg.data)
            cmd = str(data.get("cmd", ""))
            args = list(map(str, data.get("args", [])))
        except Exception as e:
            self._publish_result(error=f"Bad payload: {e}")
            return
        self._execute(cmd, args)

    # Ausführung sicherer Kommandos
    def _execute(self, cmd: str, args: list[str]):
        if cmd not in ALLOWED_CMDS:
            self._publish_result(error=f"Executable not allowed: {cmd}")
            return
        for a in args:
            for bad in DENY_TOKENS:
                if bad in a:
                    self._publish_result(error=f"Forbidden token in args: {bad}")
                    return

        # Minimal-Umgebung
        env = {k: _os.environ[k] for k in ("PATH", "AMENT_PREFIX_PATH") if k in _os.environ}
        env["PATH"] = _os.environ.get("PATH", "/usr/bin:/bin:/usr/local/bin")

        try:
            # Prozess starten
            proc = _sub.Popen(
                [cmd, *args],
                cwd=self.cfg.workspace,
                stdout=_sub.PIPE,
                stderr=_sub.PIPE,
                text=True,
                start_new_session=True
            )
            out, err = proc.communicate(timeout=self.cfg.timeout_s)
            rc = proc.returncode
        except _sub.TimeoutExpired:
            # Bei Timeout Prozessgruppe beenden
            try:
                _os.killpg(proc.pid, _signal.SIGTERM)
                _time.sleep(0.2)
                _os.killpg(proc.pid, _signal.SIGKILL)
            except Exception:
                pass
            self._publish_result(error=f"Timeout after {self.cfg.timeout_s}s for: {cmd} {' '.join(args)}")
            return
        except Exception as e:
            self._publish_result(error=str(e))
            return

        # Ergebnis publizieren
        self._publish_result(stdout=out, stderr=err, rc=rc)

    # Ergebnis publizieren + Konsole ausgeben
    def _publish_result(self, stdout: str = "", stderr: str = "", rc: int = -1, error: str | None = None):
        payload = {"stdout": stdout, "stderr": stderr, "returncode": rc}
        if error:
            payload["error"] = error
        self.pub_result.publish(_RosString(data=_json.dumps(payload)))
        title = "CLI result" if not error else "CLI error"
        _console.print(_Panel(f"{_json.dumps(payload, indent=2)}", title=title))

@_app.command()
def main(
    in_topic: str = _typer.Option("/actions/cli"),
    result_topic: str = _typer.Option("/actions/cli_result"),
    workspace: str = _typer.Option(_os.getcwd()),
    timeout_s: int = _typer.Option(20),
):
    """Initialisierung und starten der Node"""
    cfg = CliCfg(in_topic=in_topic, result_topic=result_topic, workspace=workspace, timeout_s=timeout_s)
    _rclpy.init()
    node = CliActionNode(cfg)
    try:
        _rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        _rclpy.shutdown()

if __name__ == "__main__":
    _app()
