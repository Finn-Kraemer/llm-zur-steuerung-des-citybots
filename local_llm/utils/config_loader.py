"""
Config Loader
Autor: Finn Krämer
Beschreibung: Lädt YAML-Konfigurationsdateien und gibt sie als Dictionary zurück.
"""

import yaml

def load_config(config_path: str = "config.yaml") -> dict:
    """
    Öffnet und parst eine YAML-Datei.
    Gibt Dictionary zurück oder wirft Exception.
    """
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        # Datei fehlt
        print(f"FATAL: Konfigurationsdatei nicht gefunden unter: {config_path}")
        raise
    except Exception as e:
        # Allgemeiner Fehler
        print(f"FATAL: Fehler beim Laden der Konfigurationsdatei {config_path}: {e}")
        raise
