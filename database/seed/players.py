"""
Peuple/rafraîchit la table players depuis l'API Riot.
"""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from database.db import ENGINE, METADATA
from database.models import players_table
from api.api_calls import get_puuid, get_game_name_and_tag_line, get_summoner_infos
from config import TRACKED_PLAYERS

# TRACKED_PLAYERS = [
#     ("Ejac Chirac", "1932"),
#     ("Thug Babtou GP", "1212"),
#     ("DJ Génial", "EUW"),
#     ("Yugi YOOOOOO", "ACBB"),
#     ("Full bis aka", "EUW"),
#     ("TwSS Foozi", "EUW"),
#     ("PruprUdyr", "UwU"),
# ]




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


def _refresh_existing_players() -> None:
    """Parcourt les joueurs déjà en base, interroge l'API Riot par puuid,
    et met à jour gameName/tagLine si le pseudo a changé."""
    with ENGINE.connect() as conn:
        players = conn.execute(
            select(players_table.c.puuid, players_table.c.gameName, players_table.c.tagLine)
        ).all()

    for puuid, db_game_name, db_tag_line in players:
        api_game_name, api_tag_line = get_game_name_and_tag_line(puuid)
        summoner = get_summoner_infos(puuid)
        profile_icon_id = summoner.get("profileIconId")
        summoner_level = summoner.get("summonerLevel")

        if api_game_name != db_game_name or api_tag_line != db_tag_line:
            print(f"Changement de pseudo : {db_game_name}#{db_tag_line} → {api_game_name}#{api_tag_line}")

        upsert_player(puuid, api_game_name, api_tag_line, profile_icon_id, summoner_level)


def _add_missing_players() -> None:
    """Ajoute les joueurs de TRACKED_PLAYERS pas encore présents en base."""
    with ENGINE.connect() as conn:
        existing_puuids = {row[0] for row in conn.execute(select(players_table.c.puuid))}

    for game_name, tag_line in TRACKED_PLAYERS:
        try:
            puuid = get_puuid(game_name, tag_line)
        except Exception as e:
            print(
                f"Impossible de résoudre {game_name}#{tag_line} "
                f"(pseudo changé/inexistant ?) : {e} — entrée à vérifier dans .env"
            )
            continue

        if not puuid or puuid in existing_puuids:
            continue

        summoner = get_summoner_infos(puuid)
        profile_icon_id = summoner.get("profileIconId")
        summoner_level = summoner.get("summonerLevel")

        print(f"Ajout de {game_name}#{tag_line}")
        upsert_player(puuid, game_name, tag_line, profile_icon_id, summoner_level)


def sync_players() -> None:
    METADATA.create_all(ENGINE)
    _refresh_existing_players()
    _add_missing_players()
    print("Synchronisation des joueurs terminée.")


if __name__ == "__main__":
    sync_players()