"""Script lanceur pour back_up_database.py"""
import sys
from pathlib import Path

from database.db_utils import DatabaseUtils
from database.update_database import POSTGRES

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

target_dir = project_root / "database"

if __name__ == "__main__":
    POSTGRES.back_up_database("db", target_dir)

