"""
Utilitaires de sauvegarde/restauration de la base de données (pg_dump/pg_restore).
"""
from database.db import ENGINE, DB_USER, DB_HOST, DB_PORT, DB_NAME, DB_PASSWORD, BACKUP_FILE
from database.db_utils import DatabaseUtils

POSTGRES = DatabaseUtils(
    engine=ENGINE,
    db_name=DB_NAME,
    db_host=DB_HOST,
    db_port=DB_PORT,
    db_user=DB_USER,
    db_password=DB_PASSWORD,
)


def init_database() -> None:
    """Restaure la base depuis le backup si elle est absente ou incomplète."""
    if not POSTGRES.database_exists():
        print("Base de données inexistante. Création et restauration en cours...")
        POSTGRES.restore_database(backup_file=BACKUP_FILE)
        return

    if not POSTGRES.table_exists('all_matches_id'):
        print("La table 'all_matches_id' est manquante. Restauration de la base en cours...")
        POSTGRES.restore_database(backup_file=BACKUP_FILE)