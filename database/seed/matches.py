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
from api.api_calls import get_match_data, get_match_timeline, get_match_history, wait
from config import DATA_DIR, DATA_MATCHES_DIR, DATA_TIMELINE_DIR, MATCHES_REGISTRY_FILE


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

    # on_conflict_do_nothing : le run local et GitHub Actions peuvent insérer le même match en même temps.
    with ENGINE.begin() as conn:
        conn.execute(pg_insert(match_table).values(match_record).on_conflict_do_nothing())

        table = _choose_participant_table(queue_id)
        if table is not None:
            rows = _extract_participant_rows(data, table)
            if rows:
                conn.execute(pg_insert(table).values(rows).on_conflict_do_nothing())
        else:
            print(f" -> Aucun mapping de table pour ce queueId: {queue_id}, écriture dans 'remaining'")
            conn.execute(
                pg_insert(remaining_table).values(_extract_remaining_row(data, queue_id)).on_conflict_do_nothing()
            )


def _load_registry() -> list[str]:
    """Charge le fichier du registre et le crée s'il n'existe pas."""
    MATCHES_REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not MATCHES_REGISTRY_FILE.exists():
        MATCHES_REGISTRY_FILE.write_text("[]", encoding="utf-8")
        return []
    with open(MATCHES_REGISTRY_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def _save_registry(registry: list[str]) -> None:
    """Maintient le registre à jour en le sauvegardant."""
    with open(MATCHES_REGISTRY_FILE, "w", encoding="utf-8") as f:
        json.dump(registry, f, indent=4)


def _load_local_matches(match_id: str) -> dict | None:
    path = DATA_MATCHES_DIR / f"{match_id}.json"
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_match_and_timeline(match_id: str, data: dict, timeline_data: dict | None) -> None:
    DATA_MATCHES_DIR.mkdir(parents=True, exist_ok=True)
    DATA_TIMELINE_DIR.mkdir(parents=True, exist_ok=True)

    with open(DATA_MATCHES_DIR / f"{match_id}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    if timeline_data is not None:
        with open(DATA_TIMELINE_DIR / f"{match_id}.json", "w", encoding="utf-8") as f:
            json.dump(timeline_data, f, indent=4)


def _download_and_cache(match_id: str, registry: list[str]) -> dict | None:
    """Télécharge un match (data + timeline) depuis l'API Riot, le sauvegarde en local et met à jour le registre."""
    data = get_match_data(match_id)
    wait()
    if data is None:
        return None
    timeline_data = get_match_timeline(match_id)
    _save_match_and_timeline(match_id, data, timeline_data)
    registry.append(match_id)
    _save_registry(registry)
    wait()
    return data


def sync_matches_from_api(nbr_game: int = 20, save_to_disk: bool = True) -> None:
    """Pipeline complet : historique puis téléchargement et insertion DB.

    save_to_disk=True (usage local) : les données de chaque match sont téléchargées.

    save_to_disk=False (usage CI/GitHub Actions) : aucune écriture disque."""
    METADATA.create_all(ENGINE)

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

    registry = _load_registry() if save_to_disk else []

    ignored_db = inserted = downloaded = errors = 0
    match_ids_list = list(all_match_ids)
    print(f"\nDébut du traitement de {len(match_ids_list)} match(s) unique(s).")

    for index, match_id in enumerate(match_ids_list):
        print(f"\nTraitement du match {index + 1}/{len(match_ids_list)}: {match_id}")

        already_in_db = match_id_exists(match_id)
        if already_in_db:
            ignored_db += 1

        if already_in_db and not save_to_disk:
            print(f" Match déjà présent dans la base, ignoré. ({ignored_db} ignoré(s) au total)")
            continue

        if save_to_disk:
            data = _load_local_matches(match_id) if match_id in registry else None
            if data is None:
                print(f" Téléchargement depuis l'API Riot (+ cache disque)...")
                data = _download_and_cache(match_id, registry)
                downloaded += 1
            else:
                print(f" Réutilisation du cache local, pas d'appel API.")
        else:
            print(f" Téléchargement depuis l'API Riot (sans cache disque)...")
            data = get_match_data(match_id)
            wait()
            downloaded += 1

        if already_in_db:
            print(f" Match déjà présent dans la base, insertion ignorée. ({ignored_db} ignoré(s) au total)")
            continue

        try:
            if data is None:
                raise ValueError("données indisponibles depuis l'API Riot")
            insert_match(data)
            inserted += 1
            print(f" Inséré en base. ({inserted} ajouté(s) au total)")
        except Exception as e:
            # Un match en échec ne doit pas arrêter les suivants : il sera retenté au prochain run.
            errors += 1
            print(f"Échec pour {match_id}: {e}")
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            with open(DATA_DIR / "failed_matches.log", "a", encoding="utf-8") as f:
                f.write(f"{match_id}\n")

    print("\n--- Résumé ---")
    print(f"Déjà en base (ignorés)      : {ignored_db}")
    print(f"Téléchargés depuis l'API    : {downloaded}")
    print(f"Insérés en base             : {inserted}")
    print(f"Erreurs                     : {errors}")


def sync_matches_from_local_json(data_dir: Path = DATA_MATCHES_DIR) -> None:
    """Réinsère des matchs depuis le cache local."""

    if not data_dir.is_dir():
        print(f"Erreur : le dossier '{data_dir}' n'existe pas.")
        return

    json_files = list(data_dir.glob("*.json"))
    print(f"{len(json_files)} fichier(s) trouvé(s) dans {data_dir}.")

    ignored = added = errors = 0
    for index, json_file in enumerate(json_files):
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            match_id = data.get("metadata", {}).get("matchId", json_file.stem)
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Impossible de lire {json_file.name} : {e}")
            errors += 1
            continue

        print(f"\nTraitement du match {index + 1}/{len(json_files)}: {match_id}")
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


if __name__ == "__main__":
    sync_matches_from_api(20)
