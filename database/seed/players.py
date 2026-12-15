"""
Peuple/rafraîchit les tables 'players' et 'players_ranks' depuis l'API Riot.
"""

from sqlalchemy import select, delete
from sqlalchemy.dialects.postgresql import insert as pg_insert

from database.db import ENGINE, METADATA
from database.models import players_table, players_ranks_table
from api.api_calls import get_puuid, get_game_name_and_tag_line, get_summoner_infos, get_ranked_data, wait
from config import TRACKED_PLAYERS


def _extract_ranks(puuid: str) -> list[dict] | None:
    """Rangs classés du joueur ; None si Riot n'a pas répondu ([] = joueur non classé)."""
    data = get_ranked_data(puuid)
    if data is None:
        return None
    return [
        {
            "puuid": puuid,
            "queueType": entry["queueType"],
            "tier": entry.get("tier"),
            "rank": entry.get("rank"),
            "leaguePoints": entry.get("leaguePoints"),
            "wins": entry.get("wins"),
            "losses": entry.get("losses"),
        }
        for entry in data
        if entry.get("queueType") in ("RANKED_SOLO_5x5", "RANKED_FLEX_SR")
    ]


def upsert_player(puuid: str, game_name: str, tag_line: str,
                   profile_icon_id: str, summoner_level: str) -> None:
    """Insère ou met à jour un joueur selon son puuid."""
    insert_stmt = pg_insert(players_table).values(
        puuid=puuid,
        gameName=game_name,
        tagLine=tag_line,
        profileIconId=profile_icon_id,
        summonerLevel=summoner_level,
    )
    do_update = insert_stmt.on_conflict_do_update(
        index_elements=["puuid"],
        set_={
            "gameName": insert_stmt.excluded.gameName,
            "tagLine": insert_stmt.excluded.tagLine,
            "profileIconId": insert_stmt.excluded.profileIconId,
            "summonerLevel": insert_stmt.excluded.summonerLevel,
        },
    )
    with ENGINE.begin() as conn:
        conn.execute(do_update)


def upsert_ranks(puuid: str) -> None:
    """Remplace entièrement le classement d'un joueur : supprime les anciennes
    lignes puis réinsère l'état actuel."""
    ranks = _extract_ranks(puuid)
    if ranks is None:
        print(f"Rangs indisponibles pour {puuid}, anciens rangs conservés.")
        return

    with ENGINE.begin() as conn:
        conn.execute(delete(players_ranks_table).where(players_ranks_table.c.puuid == puuid))
        if ranks:
            conn.execute(pg_insert(players_ranks_table).values(ranks))


def _sync_player(puuid: str, game_name: str, tag_line: str) -> None:
    """Point d'entrée unique : upsert joueur + rangs, utilisé aussi bien
    pour les joueurs déjà en base que les nouveaux."""
    summoner = get_summoner_infos(puuid)
    profile_icon_id = summoner.get("profileIconId")
    summoner_level = summoner.get("summonerLevel")

    upsert_player(puuid, game_name, tag_line, profile_icon_id, summoner_level)
    upsert_ranks(puuid)


def _refresh_existing_players() -> None:
    """Parcourt les joueurs déjà en base, interroge l'API Riot par puuid,
    et met à jour pseudo/rang."""
    with ENGINE.connect() as conn:
        players = conn.execute(
            select(players_table.c.puuid, players_table.c.gameName, players_table.c.tagLine)
        ).all()

    for puuid, db_game_name, db_tag_line in players:
        try:
            api_game_name, api_tag_line = get_game_name_and_tag_line(puuid)

            if api_game_name != db_game_name or api_tag_line != db_tag_line:
                print(f"Changement de pseudo : {db_game_name}#{db_tag_line} → {api_game_name}#{api_tag_line}")

            _sync_player(puuid, api_game_name, api_tag_line)
        except Exception as e:
            # Un joueur en échec ne doit pas bloquer les autres ni la synchro des matchs.
            print(f"Échec de la mise à jour de {db_game_name}#{db_tag_line} : {e}")
        wait(2)


def _add_missing_players() -> None:
    """Ajoute les joueurs de TRACKED_PLAYERS pas encore présents en base."""
    with ENGINE.connect() as conn:
        existing_names = {
            (row.gameName, row.tagLine)
            for row in conn.execute(
                select(players_table.c.gameName, players_table.c.tagLine)
            )
        }

    for game_name, tag_line in TRACKED_PLAYERS:
        if (game_name, tag_line) in existing_names:
            continue

        try:
            puuid = get_puuid(game_name, tag_line)
        except Exception as e:
            print(f"Impossible de résoudre {game_name}#{tag_line} : {e} — entrée à vérifier dans .env")
            continue

        if not puuid:
            continue

        print(f"Ajout de {game_name}#{tag_line} dans la base de données.")
        try:
            _sync_player(puuid, game_name, tag_line)
        except Exception as e:
            print(f"Échec de l'ajout de {game_name}#{tag_line} : {e}")


def sync_players() -> None:
    METADATA.create_all(ENGINE)
    _refresh_existing_players()
    _add_missing_players()
    print("Synchronisation des joueurs terminée.")


if __name__ == "__main__":
    sync_players()