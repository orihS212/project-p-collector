from sqlalchemy import Table, Column, Integer, String, Boolean

from database.db import METADATA


summoner_spells_table = Table(
    'summoner_spells', METADATA,
    Column('id', Integer, primary_key=True),
    Column('name', String),
    Column('icon_url', String),
    Column('patch', String),
    )

runes_reforged_table = Table(
    "runes_reforged", METADATA,
    Column('id', Integer, primary_key=True),
    Column('key', String),
    Column('icon_url', String),
    Column('is_style', Boolean), # True = majeure
    Column('patch', String),
)

augments_table = Table(
    "arena_augments", METADATA,
    Column('id', Integer, primary_key=True),
    Column('name', String),
    Column('icon_small_url', String),
    Column('icon_large_url', String),
    Column('description', String),
    Column('patch', String),
)
