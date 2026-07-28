"""
Peuple/rafraîchit les tables 'summoner_spells', 'runes_reforged' et 'arena_augments'
directement depuis les endpoints HTTP Data Dragon / CDragon.
"""

import requests
from sqlalchemy.dialects.postgresql import insert as pg_insert

from database.db import ENGINE, METADATA
from database.models import summoner_spells_table, runes_reforged_table, augments_table


DDRAGON_VERSIONS_URL = "https://ddragon.leagueoflegends.com/api/versions.json"
DDRAGON_CDN = "https://ddragon.leagueoflegends.com/cdn"
CDRAGON_BASE = "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/default"


def get_latest_patch() -> str:
    response = requests.get(DDRAGON_VERSIONS_URL, timeout=10)
    response.raise_for_status()
    return response.json()[0]


def _upsert(table, rows: list[dict], conflict_col: str) -> None:
    if not rows:
        return
    stmt = pg_insert(table).values(rows)
    update_cols = {c: stmt.excluded[c] for c in rows[0] if c != conflict_col}
    stmt = stmt.on_conflict_do_update(index_elements=[conflict_col], set_=update_cols)
    with ENGINE.begin() as conn:
        conn.execute(stmt)


def sync_summoner_spells(patch: str, lang: str = "fr_FR") -> None:
    summoner_url = f"{DDRAGON_CDN}/{patch}/data/{lang}/summoner.json"
    response = requests.get(summoner_url, timeout=10)
    response.raise_for_status()
    data = response.json()["data"]

    rows = [
        {
            "id": int(spell["key"]),
            "name": spell["id"],
            "icon_url": f"{DDRAGON_CDN}/{patch}/img/spell/{spell['image']['full']}",
            "patch": patch,
        }
        for spell in data.values()
    ]
    _upsert(summoner_spells_table, rows, conflict_col="id")
    print(f"summoner_spells : {len(rows)} ligne(s) synchronisée(s) (patch {patch}).")


def sync_runes_reforged(patch: str, lang: str = "fr_FR") -> None:
    runes_url = f"{DDRAGON_CDN}/{patch}/data/{lang}/runesReforged.json"
    response = requests.get(runes_url, timeout=10)
    response.raise_for_status()
    data = response.json()

    rows = []
    for style in data:  # Rune majeure (ex: Domination, Sorcery…)
        rows.append({
            "id": style["id"],
            "key": style["key"],
            "icon_url": f"{DDRAGON_CDN}/img/{style['icon']}",
            "is_style": True,
            "patch": patch,
        })
        for slot in style["slots"]:
            for rune in slot["runes"]:
                rows.append({
                    "id": rune["id"],
                    "key": rune["key"],
                    "icon_url": f"{DDRAGON_CDN}/img/{rune['icon']}",
                    "is_style": False,
                    "patch": patch,
                })

    _upsert(runes_reforged_table, rows, conflict_col="id")
    print(f"runes_reforged : {len(rows)} ligne(s) synchronisée(s) (patch {patch}).")


def sync_augments(patch: str, lang: str = "fr_fr") -> None:
    arena_url = f"https://raw.communitydragon.org/latest/cdragon/arena/{lang}.json"
    response = requests.get(arena_url, timeout=10)
    response.raise_for_status()
    data = response.json()["augments"]

    rows = [
        {
            "id": augment["id"],
            "name": augment["name"],
            "icon_small_url": f"{CDRAGON_BASE}/{augment['iconSmall']}",
            "icon_large_url": f"{CDRAGON_BASE}/{augment['iconLarge']}",
            "description": augment.get("desc", ""),
            "patch": patch,
        }
        for augment in data
    ]
    _upsert(augments_table, rows, conflict_col="id")
    print(f"augments : {len(rows)} ligne(s) synchronisée(s) (patch {patch}).")


def sync_all_reference_data() -> None:
    METADATA.create_all(ENGINE)
    patch = get_latest_patch()
    print(f"Patch détecté : {patch}")
    sync_summoner_spells(patch)
    sync_runes_reforged(patch)
    sync_augments(patch)


if __name__ == "__main__":
    sync_all_reference_data()