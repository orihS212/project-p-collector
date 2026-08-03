from sqlalchemy import Table, Column, String, Integer, ForeignKey

from database.db import METADATA


players_table = Table(
    'players', METADATA,
    Column('puuid', String, primary_key=True),
    Column('gameName', String),
    Column('tagLine', String),
    Column('profileIconId', Integer),
    Column('summonerLevel', Integer),
)

players_ranks_table = Table(
    'players_ranks', METADATA,
    Column('puuid', String, ForeignKey('players.puuid'), primary_key=True),
    Column('queueType', String, primary_key=True),
    Column('tier', String, nullable=True),
    Column('rank', String, nullable=True),
    Column('leaguePoints', Integer, nullable=True),
    Column('wins', Integer, nullable=True),
    Column('losses', Integer, nullable=True),
)
