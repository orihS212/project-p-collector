from sqlalchemy import (Table, Column, String, Integer, BigInteger, Float,
    Boolean, PrimaryKeyConstraint, ForeignKey)

from database.db import METADATA


def get_common_columns() -> list:
    """Regroupe les colonnes communes à tous les modes de jeux."""
    return [
        Column('matchId', String, ForeignKey('all_matches_id.matchId'),
               primary_key=True),
        Column('puuid', String, primary_key=True),
        Column('championId', Integer),
        Column('championName', String),
        Column('riotIdGameName', String),
        Column('riotIdTagline', String),
        Column('kills', Integer),
        Column('deaths', Integer),
        Column('assists', Integer),
        Column('physicalDamageDealtToChampions', Integer),
        Column('magicDamageDealtToChampions', Integer),
        Column('trueDamageDealtToChampions', Integer, ),
        Column('totalDamageDealtToChampions', Integer),
        Column('totalDamageShieldedOnTeammates', Integer),
        Column('totalHealsOnTeammates', Integer),
        Column('totalHeal', Integer),
        Column('damageSelfMitigated', Integer),
        Column('magicDamageTaken', Integer),
        Column('physicalDamageTaken', Integer),
        Column('trueDamageTaken', Integer),
        Column('totalDamageTaken', Integer),
        Column('effectiveHealAndShielding', Float),
        Column('allInPings', Integer),
        Column('assistMePings', Integer),
        Column('commandPings', Integer),
        Column('enemyMissingPings', Integer),
        Column('enemyVisionPings', Integer),
        Column('holdPings', Integer),
        Column('getBackPings', Integer),
        Column('needVisionPings', Integer),
        Column('onMyWayPings', Integer),
        Column('visionClearedPings', Integer),
        Column('win', Boolean),
        Column('fistBumpParticipation', Integer),
        Column('damagePerMinute', Float),
        Column('kda', Float),
        Column('multiKillOneSpell', Integer),
        Column('item0', Integer),
        Column('item1', Integer),
        Column('item2', Integer),
        Column('item3', Integer),
        Column('item4', Integer),
        Column('item5', Integer),
        Column('item6', Integer)
    ]

def get_sr_and_aram_columns() -> list:
    """Regroupe les colonnes communes aux modes sur les cartes failles
    de l'invocateur et abime hurlant."""
    return [
        Column('damageDealtToTurrets', Integer),
        Column('killingSprees', Integer),
        Column('largestKillingSpree', Integer),
        Column('largestMultiKill', Integer),
        Column('doubleKills', Integer),
        Column('tripleKills', Integer),
        Column('quadraKills', Integer),
        Column('pentaKills', Integer),
        Column('spell1Casts', Integer),
        Column('spell2Casts', Integer),
        Column('spell3Casts', Integer),
        Column('spell4Casts', Integer),
        Column('abilityUses', Integer),
        Column('totalMinionsKilled', Integer),
        Column('totalTimeSpentDead', Integer),
        Column('longestTimeSpentLiving', Integer),
        Column('firstBloodKill', Boolean),
        Column('gameEndedInSurrender', Boolean),
        Column('goldEarned', Integer),
        Column('summoner1Casts', Integer),
        Column('summoner1Id', Integer),
        Column('summoner2Casts', Integer),
        Column('summoner2Id', Integer),
        Column('teamDamagePercentage', Float),
        Column('damageTakenOnTeamPercentage', Float),
        Column('goldPerMinute', Float),
        Column('killParticipation', Float),
        Column('multikillsAfterAggressiveFlash', Integer),
        Column('quickFirstTurret', Integer),
        Column('skillshotsHit', Integer),
        Column('soloKills', Integer),
        Column('largestCriticalStrike', Integer),
        Column('teamId', Integer),
        Column('keystone', Integer),
        Column('primaryStyle', Integer),
        Column('subStyle', Integer),
    ]

match_table = Table(
    'all_matches_id', METADATA,
    Column('matchId', String, primary_key=True),
    Column('gameDuration', BigInteger),
    Column('gameCreation', BigInteger),
    Column('gameEndTimestamp', BigInteger),
    Column('queueId', Integer),
    Column('gameVersion', String)
)

summoner_rift_table = Table(
    'summoner_rift', METADATA,
    *get_common_columns(),
    *get_sr_and_aram_columns(),
    Column('baronKills', Integer),
    Column('damageDealtToObjectives', Integer),
    Column('dragonKills', Integer),
    Column('firstTowerKill', Boolean),
    Column('objectivesStolen', Integer),
    Column('turretTakedowns', Integer),
    Column('detectorWardsPlaced', Integer),
    Column('neutralMinionsKilled', Integer),
    Column('sightWardsBoughtInGame', Integer),
    Column('visionScore', Integer),
    Column('visionScorePerMinute', Float),
    Column('visionWardsBoughtInGame', Integer),
    Column('stealthWardsPlaced', Integer),
    Column('wardTakedowns', Integer),
    Column('wardsPlaced', Integer),
    Column('killsOnLanersEarlyJungleAsJungler', String),  # Binaire
    Column('visionScoreAdvantageLaneOpponent', Float),
    Column('InfernalScalePickup', Integer),
    Column('voidMonsterKill', Integer),
    Column('buffsStolen', Integer),
    Column('controlWardsPlaced', Integer),
    Column('quickSoloKills', Integer),
    Column('scuttleCrabKills', Integer),
    Column('soloBaronKills', Integer),
    Column('takedownsAfterGainingLevelAdvantage', Integer),
    Column('teamBaronKills', Integer),
    Column('teamElderDragonKills', Integer),
    Column('teamRiftHeraldKills', Integer),
    Column('turretPlatesTaken', Integer),
    Column('teamPosition', String),
    PrimaryKeyConstraint('matchId', 'puuid', name='sr_pk')
)

aram_table = Table(
    'aram', METADATA,
    *get_common_columns(),
    *get_sr_and_aram_columns(),
    Column('snowballsHit', Integer),
    PrimaryKeyConstraint('matchId', 'puuid', name='aram_pk')
)

arena_table = Table(
    'arena', METADATA,
    *get_common_columns(),
    Column('playerAugment1', Integer),
    Column('playerAugment2', Integer),
    Column('playerAugment3', Integer),
    Column('playerAugment4', Integer),
    Column('playerAugment5', Integer),
    Column('playerAugment6', Integer),
    Column('playerSubteamId', Integer),
    Column('placement', Integer),
    PrimaryKeyConstraint('matchId', 'puuid', name='arena_pk')
)

remaining_table = Table(
    'remaining', METADATA,
    Column('matchId', String, ForeignKey('all_matches_id.matchId'),
           primary_key=True),
    Column('queueId', Integer, primary_key=True),
    *[Column(f'player{i}_puuid', String, nullable=True)
      for i in range(1, 17)],
    PrimaryKeyConstraint('matchId', 'queueId', name='remaining_pk')
)

players_table = Table(
    'players', METADATA,
    Column('puuid', String, primary_key=True),
    Column('gameName', String),
    Column('tagLine', String),
    Column('profileIconId', Integer),
    Column('summonerLevel', Integer),
)

CHALLENGE_FIELDS = {
    'teamDamagePercentage', 'damageTakenOnTeamPercentage', 'effectiveHealAndShielding',
    'fistBumpParticipation', 'damagePerMinute', 'kda', 'killParticipation',
    'multiKillOneSpell', 'snowballsHit', 'soloKills', 'killingSprees',
    'teamBaronKills', 'teamElderDragonKills', 'teamRiftHeraldKills',
    'goldPerMinute', 'multikillsAfterAggressiveFlash', 'quickFirstTurret',
    'skillshotsHit', 'buffsStolen', 'controlWardsPlaced', 'quickSoloKills',
    'scuttleCrabKills', 'soloBaronKills', 'stealthWardsPlaced',
    'takedownsAfterGainingLevelAdvantage', 'turretPlatesTaken', 'wardTakedowns',
    'visionScorePerMinute', 'killsOnLanersEarlyJungleAsJungler',
    'visionScoreAdvantageLaneOpponent', 'InfernalScalePickup', 'voidMonsterKill',
    'abilityUses', 'spell1Casts', 'spell2Casts', 'spell3Casts', 'spell4Casts',
}

summoner_spells_table = Table(
    'summoner_spells', METADATA,
    Column('id', Integer, primary_key=True),
    Column('name', String),
    )

runes_reforged_table = Table(
    "runes_reforged", METADATA,
    Column("id", Integer, primary_key=True),
    Column("key", String),
    Column("icon", String),
    Column("is_style", Boolean), # True = majeure
)

augments_table = Table(
    "augments", METADATA,
    Column('id', Integer, primary_key=True),
    Column('name', String),
    Column('icon_small', String),
    Column('icon_large', String),
    Column('description', String),
)

