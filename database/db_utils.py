from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
import os
import subprocess


class DatabaseUtils:
    def __init__(self, engine: Engine, db_name: str, db_host: str, db_port: int, db_user: str, db_password: str):
        self.engine = engine
        self.db_name = db_name
        self.db_host = db_host
        self.db_port = db_port
        self.db_user = db_user
        self.db_password = db_password

    def database_exists(self) -> bool:
        """Vérifie si la base est accessible via l'Engine."""
        try:
            with self.engine.connect():
                return True
        except OperationalError:
            return False
        except Exception as e:
            print(f"Erreur connexion à la base : {e}")
            return False

    def table_exists(self, table_name: str, schema: str = "public") -> bool:
        """Vérifie si une table existe dans le schéma public."""
        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    text(
                        "SELECT 1 FROM information_schema.tables "
                        "WHERE table_schema = :schema AND table_name = :table LIMIT 1"
                    ),
                    {"schema": schema, "table": table_name}
                )
                return result.first() is not None
        except Exception as e:
            print(f"Erreur lors de la vérification de la table {table_name}: {e}")
            return False

    def back_up_database(self, backup_name: str = "db", backup_dir: str = None) -> None:
        """Création d'un fichier de back up pour la base de données"""
        env = os.environ.copy()
        env["PGPASSWORD"] = self.db_password

        # Si backup_name n'a pas d'extension, ajout .backup
        if not backup_name.endswith(".backup"):
            backup_name += ".backup"

        if backup_dir is None:
            backup_dir = os.getcwd()
        else:
            os.makedirs(backup_dir, exist_ok=True)

        backup_path = os.path.join(backup_dir, backup_name)

        cmd = [
            r"C:\Program Files\PostgreSQL\17\bin\pg_dump.exe",
            "-U", self.db_user,
            "-h", self.db_host,
            "-p", self.db_port,
            "-F", "c",  # format custom, compatible pg_restore
            "-v",  # verbose
            "-f", backup_path,
            self.db_name
        ]
        try:
            subprocess.run(cmd, check=True, env=env)
            print(f"Base '{self.db_name}@{self.db_host}' sauvegardée dans '{backup_name}'.")
        except subprocess.CalledProcessError as e:
            print(f"Erreur lors de la sauvegarde : {e}.")

    def restore_database(self, backup_file: str) -> None:
        """Restaure la base de données depuis un fichier de backup"""
        env = os.environ.copy()
        env["PGPASSWORD"] = self.db_password

        cmd = [
            r"C:\Program Files\PostgreSQL\17\bin\pg_restore.exe",
            "-U", self.db_user,
            "-h", self.db_host,
            "-p", self.db_port,
            "-d", self.db_name,
            "-v",
            "--clean",      # supprime les objets avant de les recréer
            "--if-exists",  # évite des erreurs si l'objet n'existe pas
            backup_file
        ]
        try:
            subprocess.run(cmd, check=True, env=env)
            print(f"Base '{self.db_name}' restaurée depuis '{backup_file}'.")
        except subprocess.CalledProcessError as e:
            print(f"Erreur lors de la restauration :{e}.")
