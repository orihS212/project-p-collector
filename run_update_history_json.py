"""Script lanceur pour update_history_json.py"""
import sys
from pathlib import Path

from api.update_history_json import main
from database.seed.players import TRACKED_PLAYERS


project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


if __name__ == "__main__":
    main(TRACKED_PLAYERS)
    sys.exit(0)
