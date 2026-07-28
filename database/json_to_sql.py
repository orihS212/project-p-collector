"""
Script temporaire utilisé pour créer ou alimenter la base de données depuis les matchIds contenus dans
le fichier JSON 'api/match-history.json'
"""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
import time
from pathlib import Path
import json
import typer

from api.api_calls import get_match_data
from database.db import ENGINE, METADATA
from database.models.matches import (match_table, summoner_rift_table, aram_table, arena_table,
    remaining_table, CHALLENGE_FIELDS)


def extract_match_data(data: dict) -> dict:
    """Extrait les données du match."""
    match_info = data['info']
    return {
        'matchId': data['metadata']['matchId'],
        'gameDuration': match_info['gameDuration'],
        'gameCreation': match_info['gameCreation'],
        'gameEndTimestamp': match_info['gameCreation'],
        'queueId': match_info['queueId'],
        'gameVersion': match_info['gameVersion']
    }


def extract_participants_data(data: dict) -> list[dict]:
    """Extrait les données de chaque participant sous forme de liste de dicts."""
    match_id = data['metadata']['matchId']
    rows = []
    for participant in data['info']['participants']:
        challenges = participant.get('challenges', {})
        row = {'matchId': match_id}
        # Récupère tous les champs depuis la bonne source selon CHALLENGE_FIELDS
        all_fields = (
            set(col.name for col in summoner_rift_table.columns)
            | set(col.name for col in aram_table.columns)
            | set(col.name for col in arena_table.columns)
        ) - {'matchId'}
        for field in all_fields:
            if field in CHALLENGE_FIELDS:
                row[field] = challenges.get(field)
            else:
                row[field] = participant.get(field)

        # Extraction manuelle des champs imbriqués dans 'perks'
        styles = participant.get('perks', {}).get('styles', [])
        primary = styles[0] if len(styles) > 0 else {}
        sub = styles[1] if len(styles) > 1 else {}
        row['keystone'] = primary.get('selections', [{}])[0].get('perk')
        row['primaryStyle'] = primary.get('style')
        row['subStyle'] = sub.get('style')

        rows.append(row)
    return rows


def insert_data_to_sql(match_data: dict, participants: list[dict]):
    """Insère les données du match dans les tables appropriées."""
    with ENGINE.connect() as conn:
        try:
            queue_id = match_data['queueId']
            match_id = match_data['matchId']
            table = None

            if queue_id in [400, 420, 440, 700]:
                table = summoner_rift_table
            elif queue_id in [450, 720]:
                table = aram_table
            elif queue_id == 1700:
                table = arena_table

            # Insertion dans 'all_matches_id'
            conn.execute(pg_insert(match_table).values(match_data))

            if table is not None:
                # Filtre uniquement les colonnes de la table cible
                table_columns = {col.name for col in table.columns}
                filtered = [
                    {k: v for k, v in row.items() if k in table_columns}
                    for row in participants
                ]
                if filtered:
                    conn.execute(pg_insert(table).values(filtered))
            else:
                puuids = [row['puuid'] for row in participants]
                conn.execute(_insert_remaining_data(match_id, queue_id, puuids))

            conn.commit()

        except Exception as e:
            print(f"Erreur lors de l'insertion : {e}")
            conn.rollback()


def _insert_remaining_data(match_id: str, queue_id: int, puuids: list[str]):
    """Insère les données dans la table 'remaining'."""
    remaining_data = {'matchId': match_id, 'queueId': queue_id}
    for i in range(16):
        remaining_data[f"player{i+1}_puuid"] = puuids[i] if i < len(puuids) else None
    return pg_insert(remaining_table).values(remaining_data)


def match_id_exists(match_id: str) -> bool:
    """Vérifie si un matchId existe déjà dans la table all_matches_id."""
    with ENGINE.connect() as conn:
        stmt = select(match_table.c.matchId).where(match_table.c.matchId == match_id)
        return conn.execute(stmt).fetchone() is not None


def main():
    """
    Récupère les données de matchs de League of Legends dont l'identifiant est stocké dans
    le fichier JSON 'match_history', puis les insère dans une base de données PostgreSQL.
    """
    METADATA.create_all(ENGINE)
    nbr_match_ignores = nbr_match_ajoutes = 0
    all_match_ids = set()

    print("Récupération des matchIds depuis le fichier JSON...")
    json_path = Path(__file__).parent.parent / "api" / "match_history.json"
    if not json_path.is_file():
        print(f"Erreur: le fichier {json_path} n'a pas été trouvé.")
        raise typer.Exit(code=1)
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            all_match_ids.update(json.load(f))
    except json.JSONDecodeError:
        print(f"Erreur: Impossible de décoder le JSON depuis {json_path}.")
        raise typer.Exit(code=1)
    except Exception as e:
        print(f"Erreur inattendue lors de la lecture de {json_path} : {e}")
        raise typer.Exit(code=1)

    match_ids_to_process = list(all_match_ids)
    total_matches = len(match_ids_to_process)
    print(f"\nDébut du traitement de {total_matches} match(s) unique(s).")

    for index, match_id in enumerate(match_ids_to_process):
        print(f"\nTraitement du match {index + 1}/{total_matches}: {match_id}")
        if match_id_exists(match_id):
            nbr_match_ignores += 1
            print(f" -> Le match existe déjà. {nbr_match_ignores} match(s) ignoré(s) au total")
            continue

        print(f" -> Téléchargement des données pour {match_id}...")
        data = get_match_data(match_id)
        time.sleep(1.3)

        match_data = extract_match_data(data)
        participants = extract_participants_data(data)
        insert_data_to_sql(match_data, participants)
        nbr_match_ajoutes += 1
        print(f" -> Données insérées avec succès. {nbr_match_ajoutes} matchs ajouté(s) au total.")

    print("\n--- Traitement Terminé ---")
    print(f"Nombre total de match IDs uniques trouvés : {total_matches}")
    print(f"Matchs ajoutés à la base de données : {nbr_match_ajoutes}.")
    print(f"Matchs ignorés car déjà présents : {nbr_match_ignores}.")
    print("--------------------------")


if __name__ == "__main__":
    main()