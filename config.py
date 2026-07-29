"""Configuration applicative, chargée depuis les variables d'environnement."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
DATA_MATCHES_DIR = DATA_DIR / "matches"
DATA_TIMELINE_DIR = DATA_DIR / "timeline"
MATCHES_REGISTRY_FILE = DATA_DIR / "matches_registry.json"


def _parse_tracked_players(raw: str) -> list[tuple[str, str]]:
    """Parse une chaîne 'Nom1#Tag1,Nom2#Tag2' en liste de tuples (gameName, tagLine)."""
    players = []
    for entry in raw.split(","):
        entry = entry.strip()
        if not entry:
            continue
        if "#" not in entry:
            print(f"Entrée TRACKED_PLAYERS ignorée (format invalide, attendu 'Nom#Tag') : {entry!r}")
            continue
        game_name, tag_line = entry.split("#", 1)
        players.append((game_name.strip(), tag_line.strip()))
    return players


TRACKED_PLAYERS: list[tuple[str, str]] = _parse_tracked_players(os.getenv("TRACKED_PLAYERS", ""))