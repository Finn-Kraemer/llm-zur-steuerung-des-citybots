"""
Command-Schema (Pydantic v2)
Autor: Felix Moser, Finn Krämer
Beschreibung: Schemas für LLM-Kommandos + Parser 
"""

from __future__ import annotations

import json
from typing import Literal, Optional, List
from pydantic import BaseModel, Field, ValidationError, ConfigDict

# ---- Intent-Parameter ----

class RotateParams(BaseModel):
    """Rotation um einen Winkel"""
    model_config = ConfigDict(extra="forbid", frozen=True)
    angle_deg: float                                 # Zielwinkel [°]
    speed_rad: Optional[float] = Field(0.6, gt=0)    # Winkelgeschw. [rad/s]
    direction: Literal["left", "right"] = "left"     # Drehrichtung

class DriveDistanceParams(BaseModel):
    """Geradeaus fahren um eine Distanz"""
    model_config = ConfigDict(extra="forbid", frozen=True)
    distance_m: float                                # Strecke [m] (+/−)
    linear_speed: Optional[float] = Field(0.3, gt=0) # Geschwindigkeit [m/s], Standart 0.3

class StopParams(BaseModel):
    """Sofort stoppen"""
    model_config = ConfigDict(extra="forbid", frozen=True)

class CliParams(BaseModel):
    """CLI-Aufruf (z. B. ros2 topic list)"""
    model_config = ConfigDict(extra="forbid", frozen=True)
    cmd: str = Field(min_length=1, description="Executable, z. B. 'ros2'")
    args: Optional[List[str]] = Field(default_factory=list)  # argv-Argumente

class NavigateToGoalParams(BaseModel):
    """Navigation zu benanntem Ziel"""
    model_config = ConfigDict(extra="forbid", frozen=True)
    destination: str = Field(min_length=1, description="Zielname, z. B. 'Kaffeemaschine'")

class Command(BaseModel):
    """Kommando mit Intent und zugehörigen Parametern"""
    model_config = ConfigDict(extra="forbid", frozen=True)
    intent: Literal["rotate_in_place", "drive_distance", "stop", "cli", "navigate_to_goal"]
    params: RotateParams | DriveDistanceParams | StopParams | CliParams | NavigateToGoalParams

class Parsed(BaseModel):
    """Top-Level-Wrapper für Eingaben"""
    model_config = ConfigDict(extra="forbid", frozen=True)
    command: Command

# ---- Fehlerklasse ----

class CommandError(Exception):
    """Fehler bei der Befehlsvalidierung"""
    pass

# ---- Parser ----

def parse_command(json_str: str) -> Parsed:
    """Validiert JSON gegen Schema; gibt Parsed zurück oder wirft CommandError"""
    try:
        return Parsed.model_validate_json(json_str)
    except (json.JSONDecodeError, ValidationError) as e:
        raise CommandError(str(e))
