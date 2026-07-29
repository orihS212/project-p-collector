import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, MetaData

from database.db_utils import DatabaseUtils


load_dotenv()
# Récupère les mots de passe, nom d'utilisateur, adresse, port et nom de la base de données SQL
DB_USER = os.getenv("POSTGRES_USER")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD")
DB_HOST = os.getenv("POSTGRES_HOST")
DB_PORT = os.getenv("POSTGRES_PORT")
DB_NAME = os.getenv("POSTGRES_DB")

# Fichier de sauvegarde de la base de données
BACKUP_FILE = Path(__file__).parent / "db.backup"

# Connecte à la base SQL via postgres
DB_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Crée le moteur SQLAlchemy et un objet MetaData
ENGINE = create_engine(DB_URL)
METADATA = MetaData()

# Instancie la classe
POSTGRES = DatabaseUtils(
    engine=ENGINE,
    db_name=DB_NAME,
    db_host=DB_HOST,
    db_port=DB_PORT,
    db_user=DB_USER,
    db_password=DB_PASSWORD,
)