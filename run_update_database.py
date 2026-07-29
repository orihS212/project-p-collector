"""Script lanceur pour update_database.py"""
import sys
from pathlib import Path

from database.update_database import main


project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


if __name__ == "__main__":
    main(100)
