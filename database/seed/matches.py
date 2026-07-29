"""
Peuple/rafraîchit les tables de matchs (all_matches_id, summoner_rift, aram,
arena, remaining) — soit en interrogeant l'API Riot pour les joueurs suivis,
soit en lisant des fichiers JSON locaux.
"""
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from database.db import ENGINE, METADATA
from database.models import (
    match_table,
    summoner_rift_table,
    aram_table,
    arena_table,
    remaining_table,
    players_table,
)
from api.api_calls import get_match_data, get_match_history, wait
from config import DATA_MATCHES_DIR

def _choose_participant_table(queue_id: int):
    """Retourne la table appropriée en fonction du queueId."""
    if queue_id in (400, 420, 440, 700):
        return summoner_rift_table
    elif queue_id in (450, 720):
        return aram_table
    elif queue_id == 1700:
        return arena_table
    return None


def _extract_match_record(data: dict) -> dict:
    flat = {"matchId": data["metadata"]["matchId"], **data["info"]}
    return {col: flat.get(col) for col in match_table.columns.keys()}


def _extract_participant_rows(data: dict, table) -> list[dict]:
    match_id = data["metadata"]["matchId"]
    rows = []

    for p in data["info"]["participants"]:
        flat = {"matchId": match_id, **p, **p.get("challenges", {})}

        # keystone/primaryStyle/subStyle sont imbriqués dans perks.styles,
        # pas récupérables via un simple **p — extraction manuelle nécessaire.
        styles = p.get("perks", {}).get("styles", [])
        primary = styles[0] if len(styles) > 0 else {}
        sub = styles[1] if len(styles) > 1 else {}
        flat["keystone"] = primary.get("selections", [{}])[0].get("perk")
        flat["primaryStyle"] = primary.get("style")
        flat["subStyle"] = sub.get("style")

        rows.append({col: flat.get(col) for col in table.columns.keys()})

    return rows


def _extract_remaining_row(data: dict, queue_id: int) -> dict:
    match_id = data["metadata"]["matchId"]
    puuids = [p["puuid"] for p in data["info"]["participants"]]
    row = {"matchId": match_id, "queueId": queue_id}
    for i in range(16):
        row[f"player{i + 1}_puuid"] = puuids[i] if i < len(puuids) else None
    return row


def match_id_exists(match_id: str) -> bool:
    with ENGINE.connect() as conn:
        stmt = select(match_table.c.matchId).where(match_table.c.matchId == match_id)
        return conn.execute(stmt).fetchone() is not None


def insert_match(data: dict) -> None:
    """Insère un match complet (match + participants) en base."""
    match_record = _extract_match_record(data)
    queue_id = match_record["queueId"]

    with ENGINE.begin() as conn:
        conn.execute(pg_insert(match_table).values(match_record))

        table = _choose_participant_table(queue_id)
        if table is not None:
            rows = _extract_participant_rows(data, table)
            if rows:
                conn.execute(pg_insert(table).values(rows))
        else:
            print(f" -> Aucun mapping de table pour ce queueId: {queue_id}, écriture dans 'remaining'")
            conn.execute(pg_insert(remaining_table).values(_extract_remaining_row(data, queue_id)))


def _process_match_ids(match_ids: set[str]) -> None:
    """Télécharge (API Riot) puis insère chaque matchId non déjà présent en base."""
    ignored = added = 0
    match_ids_list = list(match_ids)
    print(f"\nDébut du traitement de {len(match_ids_list)} match(s) unique(s).")

    for index, match_id in enumerate(match_ids_list):
        print(f"\nTraitement du match {index + 1}/{len(match_ids_list)}: {match_id}")
        if match_id_exists(match_id):
            ignored += 1
            print(f" -> Déjà en base. ({ignored} ignoré(s) au total)")
            continue

        data = get_match_data(match_id)
        wait()
        insert_match(data)
        added += 1
        print(f" -> Inséré. ({added} ajouté(s) au total)")

    print(f"\nRésumé : {added} ajouté(s), {ignored} ignoré(s).")


def _process_local_matches(matches: dict[str, dict]) -> None:
    """Insère un dict {matchId: data} déjà chargé en mémoire (source locale, sans appel API)."""
    ignored = added = errors = 0

    for index, (match_id, data) in enumerate(matches.items()):
        print(f"\nTraitement du match {index + 1}/{len(matches)}: {match_id}")
        if match_id_exists(match_id):
            ignored += 1
            print(f" -> Déjà en base. ({ignored} ignoré(s) au total)")
            continue
        try:
            insert_match(data)
            added += 1
            print(f" -> Inséré. ({added} ajouté(s) au total)")
        except (KeyError, ValueError) as e:
            errors += 1
            print(f"Données invalides pour {match_id} : {e}")

    print(f"\nRésumé : {added} ajouté(s), {ignored} ignoré(s), {errors} erreur(s).")


def sync_matches_from_api(nbr_game: int = 20) -> None:
    """Pipeline principal : récupère les nouveaux matchs des joueurs suivis
    depuis l'API Riot et les insère en base."""

    with ENGINE.connect() as conn:
        players = conn.execute(
            select(players_table.c.puuid, players_table.c.gameName, players_table.c.tagLine)
        ).all()

    print(f"{len(players)} joueur(s) trouvé(s) dans la table players.")

    all_match_ids: set[str] = set()
    for puuid, game_name, tag_line in players:
        print(f"\nRécupération de l'historique pour '{game_name}#{tag_line}'...")
        recent = get_match_history(puuid, nbr_game)
        if not recent:
            print(" -> Aucun match trouvé.")
            continue
        print(f" -> {len(recent)} match(s) trouvé(s).")
        all_match_ids.update(recent)
        wait()

    _process_match_ids(all_match_ids)


def sync_matches_from_local_json(data_dir: Path = DATA_MATCHES_DIR) -> None:
    """Réinsère des matchs depuis des fichiers JSON locaux."""

    if not data_dir.is_dir():
        print(f"Erreur : le dossier '{data_dir}' n'existe pas.")
        return

    json_files = list(data_dir.glob("*.json"))
    print(f"{len(json_files)} fichier(s) trouvé(s) dans {data_dir}.")

    matches: dict[str, dict] = {}
    for json_file in json_files:
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            match_id = data.get("metadata", {}).get("matchId", json_file.stem)
            matches[match_id] = data
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Impossible de lire {json_file.name} : {e}")

    if not matches:
        print(f"Aucune donnée trouvée dans '{data_dir}'.")
        return

    _process_local_matches(matches)


if __name__ == "__main__":
    METADATA.create_all(ENGINE)
    # sync_matches_from_api(nbr_game=100)
    sync_matches_from_local_json()