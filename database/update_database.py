"""
Maintient la base de données à jour.
"""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from api.api_calls import get_match_history, get_match_data, wait
from database.db import METADATA, ENGINE, DB_USER, DB_HOST, DB_PORT, DB_NAME, BACKUP_FILE, DB_PASSWORD
from database.db_utils import DatabaseUtils
from database.models.matches import match_table, summoner_rift_table, aram_table, arena_table
from database.models.players import players_table


POSTGRES = DatabaseUtils(
    engine=ENGINE,
    db_name=DB_NAME,
    db_host=DB_HOST,
    db_port=DB_PORT,
    db_user=DB_USER,
    db_password=DB_PASSWORD,
)


def init_database() -> None:
    if not POSTGRES.database_exists():
        print("Base de données inexistante. Création et restauration en cours...")
        POSTGRES.restore_database(backup_file=BACKUP_FILE)
        return

    if not POSTGRES.table_exists('all_matches_id'):
        print("La table 'all_matches_id' est manquante. Restauration de la base en cours...")
        POSTGRES.restore_database(backup_file=BACKUP_FILE)


def insert_records(records: list[dict], table) -> None:
    """Insère une liste de records dans la table donnée."""
    with ENGINE.begin() as conn:
        stmt = pg_insert(table).values(records)
        conn.execute(stmt)


def insert_match_data(data: dict) -> int:
    """Insère les infos match et retourne le queueId."""
    record = extract_record_from_data(data, match_table)
    insert_records([record], match_table)
    return record["queueId"]


def insert_participant_data(data: dict, queue_id: int) -> None:
    """Insère les participants dans la table adaptée selon le queueId."""
    table = choose_participant_table(queue_id)
    if table is None:
        print(f" -> Aucun mapping de table pour ce queueId: {queue_id}")
        return

    records = extract_participants_from_data(data, table)
    insert_records(records, table)


def extract_record_from_data(data: dict, table) -> dict:
    """Construit un dictionnaire prêt à insérer en se basant
    sur les colonnes de la table passée en paramètre."""
    flat_data = {
        "matchId": data["metadata"]["matchId"],
        **data["info"],
    }
    return {col: flat_data.get(col) for col in table.columns.keys()}


def extract_participants_from_data(data: dict, table) -> list[dict]:
    """Construit une liste de participants alignée sur la structure de la table."""
    match_id = data["metadata"]["matchId"]
    participants = []

    for p in data["info"]["participants"]:
        flat_p = {
            "matchId": match_id,
            **p,
            **p.get("challenges", {}),
        }
        participants.append({
            col: flat_p.get(col) for col in table.columns.keys()
        })

    return participants


def choose_participant_table(queue_id: int):
    """Retourne la table appropriée en fonction du queueId."""
    if queue_id in [400, 420, 440, 700]:
        return summoner_rift_table
    elif queue_id in [450, 720]:
        return aram_table
    elif queue_id == 1700:
        return arena_table
    else:
        return None


def insert_data_to_sql(data: dict) -> None:
    """Pipeline complet : insère match + participants dans les bonnes tables."""
    queue_id = insert_match_data(data)
    insert_participant_data(data, queue_id)


def match_id_exists_in_db(match_id: str) -> bool:
    with ENGINE.connect() as conn:
        stmt = select(match_table.c.matchId).where(match_table.c.matchId == match_id)
        result = conn.execute(stmt).fetchone()
        return result is not None


def main(nbr_game: int):
    init_database()
    all_match_ids = set()
    nbr_match_ignores = nbr_match_ajoutes = 0

    # Récupère les puuids depuis la table players
    with ENGINE.connect() as conn:
        players = conn.execute(
            select(
                players_table.c.puuid,
                players_table.c.gameName,
                players_table.c.tagLine,
            )
        ).all()

    print(f"{len(players)} joueur(s) trouvé(s) dans la table players.")

    # Récupère les matchIds de chaque joueur
    for puuid, gameName, tagLine in players:
        print(f"\nRécupération de l'historique pour '{gameName}#{tagLine}' ...")

        recent_matches_list = get_match_history(puuid, nbr_game)

        if not recent_matches_list:
            print(" -> Aucun match trouvé.")
            continue

        print(f" -> {len(recent_matches_list)} match(s) trouvé(s).")

        all_match_ids.update(recent_matches_list)
        wait()

    match_ids_to_process = list(all_match_ids)
    print(f"\nDébut du traitement de {len(match_ids_to_process)} match(s) unique(s).")

    for index, match_id in enumerate(match_ids_to_process):
        print(f"\nTraitement du match {index + 1}/{len(match_ids_to_process)}: {match_id}")
        if match_id_exists_in_db(match_id):
            nbr_match_ignores += 1
            print(f" -> Match déjà en base. Total ignorés: {nbr_match_ignores}")
            continue

        print(f" -> Téléchargement des données pour {match_id}...")
        data = get_match_data(match_id)
        wait()
        insert_data_to_sql(data)
        nbr_match_ajoutes += 1

    print(f"\nRésumé : {nbr_match_ajoutes} match(s) ajouté(s), {nbr_match_ignores} ignoré(s).")


if __name__ == "__main__":
    METADATA.create_all(ENGINE)
    main(100)
