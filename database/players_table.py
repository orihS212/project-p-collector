"""
Création de la table 'players' avec vérification des pseudos
et actualisation si nécessaire.
"""

from sqlalchemy import inspect, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from database.db import ENGINE
from database.tables import players_table
from api.api_calls import get_puuid, get_game_name_and_tag_line, get_summoner_infos

PLAYERS = [
    ("Ejac Chirac", "1932"),
    ("Thug Babtou GP", "1212"),
    ("DJ Génial", "EUW"),
    ("Yugi YOOOOOO", "ACBB"),
    ("Full bis aka", "EUW"),
    ("TwSS Foozi", "EUW"),
    ("PruprUdyr", "UwU"),
]

def check_table_exists(table_name: str) -> bool:
    """Vérifie si une table existe dans la base de données."""
    return inspect(ENGINE).has_table(table_name)

def seed_from_players():
    """Remplit la table 'players' depuis la liste USERS"""
    for game_name, tag_line in PLAYERS:
        puuid = get_puuid(game_name, tag_line)
        if not puuid:
            continue

        summoner = get_summoner_infos(puuid)
        profile_icon_id = summoner.get("profileIconId")
        summoner_level = summoner.get("summonerLevel")

        print(f"Seed de {game_name}#{tag_line}")
        upsert_player(puuid, game_name, tag_line, profile_icon_id, summoner_level)

def upsert_player(puuid: str, game_name: str, tag_line: str,
                  profile_icon_id: str, summoner_level: str):
    """Insert ou met à jour un joueur selon son puuid."""
    insert_stmt = pg_insert(players_table).values(
        puuid=puuid,
        gameName=game_name,
        tagLine=tag_line,
        profileIconId=profile_icon_id,
        summonerLevel=summoner_level
    )
    do_update = insert_stmt.on_conflict_do_update(
        index_elements=['puuid'],
        set_={
            # excluded permet de prendre les nouvelles valeurs fournies à l'insert
            'gameName': insert_stmt.excluded.gameName,
            'tagLine': insert_stmt.excluded.tagLine,
            'profileIconId': insert_stmt.excluded.profileIconId,
            'summonerLevel': insert_stmt.excluded.summonerLevel,
        }
    )
    with ENGINE.begin() as conn:
        conn.execute(do_update)

def refresh_players_in_db():
    """Parcourt tous les joueurs de la DB, interroge l'API Riot par puuid,
    et met à jour gameName / tagLine si nécessaire."""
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

def main():
    """Création et maintenance de la table users dans la base de données."""
    if not check_table_exists("players"):
        print("Création de la table players.")
        players_table.create(ENGINE)
        seed_from_players()
        print("Ajout des joueurs complété.")
        return

    with ENGINE.connect() as conn:
        stmt = select(players_table.c.puuid).limit(1)
        any_row = conn.execute(stmt).first()

    if not any_row:
        print("La table 'players' est vide -> seed depuis USERS")
        seed_from_players()
        return

    print("Rafraîchissement des joueurs existants depuis l'API Riot à l'aide du puuid ...")
    refresh_players_in_db()

if __name__ == '__main__':
    main()
