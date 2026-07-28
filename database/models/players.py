from sqlalchemy import Table, Column, String, Integer

from database.db import METADATA


players_table = Table(
    'players', METADATA,
    Column('puuid', String, primary_key=True),
    Column('gameName', String),
    Column('tagLine', String),
    Column('profileIconId', Integer),
    Column('summonerLevel', Integer),
)
