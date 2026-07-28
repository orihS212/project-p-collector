"""Récupère des données contenues dans la base de données SQL ou dans des fichiers JSON."""
from sqlalchemy import select, func, cast, Numeric
import requests

from database.db import ENGINE
from database.models import *


PARTICIPANTS_TABLES = [summoner_rift_table, aram_table, arena_table]

QUEUES_URL = "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/default/v1/queues.json"

QUEUES_INDEX: dict[int, dict] = {}

def get_random_player() -> dict:
    """Retourne un joueur de la table 'players' de manière aléatoire."""
    with ENGINE.connect() as conn:
        row = conn.execute(
            select(players_table).order_by(func.random()).limit(1)
        ).mappings().fetchone()

    return dict(row) if row else {}

def get_player(game_name: str, tag_line: str) -> dict | None:
    """Retourne les données d'un joueur à partir de son identifiant Riot (gameName#tagLine)."""
    with ENGINE.connect() as conn:
        row = conn.execute(
            select(players_table).where(
                players_table.c.gameName == game_name,
                players_table.c.tagLine == tag_line,
            )
        ).mappings().first()
    return dict(row) if row else None


def get_match_history(puuid: str, limit: int) -> list[dict]:
    """Retourne les données des N derniers matchs d'un joueur, toutes tables confondues"""
    results = []

    for table in PARTICIPANTS_TABLES:
        with ENGINE.connect() as conn:
            rows = conn.execute(
                select(match_table, table)
                .join(match_table, table.c.matchId == match_table.c.matchId)
                .where(table.c.puuid == puuid)
                .order_by(match_table.c.gameCreation.desc())
                .limit(limit)
            ).mappings().fetchall()
            results.extend([dict(r) for r in rows])

    results.sort(key=lambda r: r['gameCreation'], reverse=True)
    return results[:limit]

def get_match_participants(match_id: str, queue_id: int) -> list[dict]:
    """Retourne les données des joueurs d'un match en fonction du type de partie."""
    if queue_id == 1700:
        with ENGINE.connect() as conn:
            rows = conn.execute(
                select(
                    arena_table.c.championName,
                    arena_table.c.championId,
                    arena_table.c.playerSubteamId,
                    arena_table.c.placement,
                    arena_table.c.riotIdGameName.label("displayName"),
                )
                .where(arena_table.c.matchId == match_id)
                .order_by(arena_table.c.placement, arena_table.c.playerSubteamId)
            ).mappings().fetchall()
        return [dict(r) for r in rows]

    for table in PARTICIPANTS_TABLES:
        with ENGINE.connect() as conn:
            rows = conn.execute(
                select(
                    table.c.puuid,
                    table.c.championName,
                    table.c.championId,
                    table.c.teamId,
                    table.c.teamPosition,
                    table.c.riotIdGameName.label("displayName")
                )
                .where(table.c.matchId == match_id)
            ).mappings().all()
        if rows:
            return [dict(r) for r in rows]

    return []

def get_summoner_spell_name(summoner_spell_id: str) -> str:
    """Retourne le nom du sort d'invocateur correspondant à l'identifiant donné"""
    with ENGINE.connect() as conn:
        row = conn.execute(
            select(
                summoner_spells_table.c.name
        ).where(summoner_spells_table.c.id == summoner_spell_id)
        ).scalar()
    return row or ""


def get_rune_icon(rune_id: str) -> str:
    """Retourne le chemin de l'icône de la rune correspondant à l'identifiant donné."""
    with ENGINE.connect() as conn:
        row = conn.execute(
            select(runes_reforged_table.c.icon
        ).where(runes_reforged_table.c.id == rune_id)
        ).scalar()
    return row or ""

def get_augment_path(augment_id: str) -> str:
    """Retourne le chemin de l'icône (large) de l'augment correspondant à l'identifiant donné."""
    with ENGINE.connect() as conn:
        row = conn.execute(
            select(augments_table.c.icon_large
            ).where(augments_table.c.id == augment_id)
        ).scalar()
        return row or ""

def load_queues():
    """Récupère le JSON des queues en ligne et construit l'index global QUEUES_INDEX."""
    global QUEUES_INDEX
    response = requests.get(QUEUES_URL, timeout=10)
    response.raise_for_status()
    data = response.json()

    QUEUES_INDEX = {d["id"]: d for d in data}

def get_mode_from_queue_id(queue_id: int) -> str | None:
    """Retourne le nom du mode correspondant à l'identifiant de queue donné."""
    load_queues()
    queue = QUEUES_INDEX.get(queue_id)
    if queue is None:
        return None
    return queue.get("name")

def get_champion_winrate(puuid: str, champion_name: str) -> dict:
    """Retourne le taux de victoire d'un joueur avec un champion précis en summoner_rift."""
    total, wins = 0, 0

    with ENGINE.connect() as conn:
        rows = conn.execute(
            select(
                func.count().label("total"),
                func.sum(func.cast(summoner_rift_table.c.win, Integer)).label("wins")
            )
            .where(
                summoner_rift_table.c.puuid == puuid,
                summoner_rift_table.c.championName == champion_name,
            )
        ).mappings().first()

    total += rows["total"] or 0
    wins += rows["wins"] or 0

    return {
        "total": total,
        "wins": wins,
        "losses": total - wins,
        "winrate": round(wins / total * 100, 1) if total > 0 else 0.0
    }

def get_sr_champion_performance(puuid: str, nbr_champions: int = 3) -> list[dict]:
    """Retourne les stats agrégées par champion en Summoner's Rift."""
    with ENGINE.connect() as conn:
        rows = conn.execute(
            select(
                summoner_rift_table.c.championName,
                func.count().label("games"),
                func.sum(func.cast(summoner_rift_table.c.win, Integer)).label("wins"),
                func.round(cast(func.avg(summoner_rift_table.c.kills), Numeric), 1).label("avg_kills"),
                func.round(cast(func.avg(summoner_rift_table.c.deaths), Numeric), 1).label("avg_deaths"),
                func.round(cast(func.avg(summoner_rift_table.c.assists), Numeric), 1).label("avg_assists"),
                func.round(cast(func.avg(summoner_rift_table.c.kda), Numeric), 2).label("avg_kda"),
                func.round(cast(func.avg(summoner_rift_table.c.totalDamageDealtToChampions), Numeric), 0).label(
                    "avg_damage"),
            )
            .where(summoner_rift_table.c.puuid == puuid)
            .group_by(summoner_rift_table.c.championName)
            .order_by(func.count().desc())
            .limit(nbr_champions)
        ).mappings().fetchall()

    return [dict(r) for r in rows]

def get_all_players() -> list[dict]:
    """Retourne tous les joueurs de la table 'players'."""
    with ENGINE.connect() as conn:
        rows = conn.execute(
            select(players_table)
        ).mappings().fetchall()

    return [dict(r) for r in rows]

if __name__ == "__main__":
    test = get_all_players()
    print(test)
