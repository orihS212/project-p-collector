"""
Modèles ORM SQLAlchemy pour la base de données League of Legends
"""
from sqlalchemy import String, Integer, BigInteger, Float, Boolean, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from typing import Optional, List


class Base(DeclarativeBase):
    """Classe de base pour tous les modèles ORM"""
    pass


class Player(Base):
    """Modèle pour la table players"""
    __tablename__ = "players"

    puuid: Mapped[str] = mapped_column(String, primary_key=True)
    gameName: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    tagLine: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    # Relations
    summoner_rift_matches: Mapped[List["SummonerRift"]] = relationship(
        back_populates="player", cascade="all, delete-orphan"
    )
    aram_matches: Mapped[List["Aram"]] = relationship(
        back_populates="player", cascade="all, delete-orphan"
    )
    arena_matches: Mapped[List["Arena"]] = relationship(
        back_populates="player", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"Player(puuid={self.puuid!r}, gameName={self.gameName!r}, tagLine={self.tagLine!r})"


class Match(Base):
    """Modèle pour la table all_matches_id"""
    __tablename__ = "all_matches_id"

    matchId: Mapped[str] = mapped_column(String, primary_key=True)
    gameDuration: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    gameCreation: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    queueId: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    gameVersion: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    # Relations
    summoner_rift_participants: Mapped[List["SummonerRift"]] = relationship(
        back_populates="match", cascade="all, delete-orphan"
    )
    aram_participants: Mapped[List["Aram"]] = relationship(
        back_populates="match", cascade="all, delete-orphan"
    )
    arena_participants: Mapped[List["Arena"]] = relationship(
        back_populates="match", cascade="all, delete-orphan"
    )
    remaining: Mapped[Optional["Remaining"]] = relationship(
        back_populates="match", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"Match(matchId={self.matchId!r}, queueId={self.queueId!r})"


class SummonerRift(Base):
    """Modèle pour la table summoner_rift"""
    __tablename__ = "summoner_rift"

    # Clés primaires et étrangères
    matchId: Mapped[str] = mapped_column(
        String, ForeignKey("all_matches_id.matchId"), primary_key=True
    )
    puuid: Mapped[str] = mapped_column(
        String, ForeignKey("players.puuid"), primary_key=True
    )

    # Colonnes communes
    championId: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    championName: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    kills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    deaths: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    assists: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    physicalDamageDealtToChampions: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    magicDamageDealtToChampions: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    trueDamageDealtToChampions: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    totalDamageDealtToChampions: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    totalDamageShieldedOnTeammates: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    totalHealsOnTeammates: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    totalHeal: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    damageSelfMitigated: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    magicDamageTaken: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    physicalDamageTaken: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    trueDamageTaken: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    totalDamageTaken: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    effectiveHealAndShielding: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Pings
    allInPings: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    assistMePings: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    commandPings: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    enemyMissingPings: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    enemyVisionPings: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    holdPings: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    getBackPings: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    needVisionPings: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    onMyWayPings: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    visionClearedPings: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Stats générales
    win: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    fistBumpParticipation: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    damagePerMinute: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    kda: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    multiKillOneSpell: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Colonnes SR/ARAM
    damageDealtToTurrets: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    killingSprees: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    largestKillingSpree: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    largestMultiKill: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    doubleKills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    tripleKills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    quadraKills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    pentaKills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    spell1Casts: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    spell2Casts: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    spell3Casts: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    spell4Casts: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    abilityUses: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    totalMinionsKilled: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    totalTimeSpentDead: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    longestTimeSpentLiving: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    firstBloodKill: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    gameEndedInSurrender: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    goldEarned: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    summoner1Casts: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    summoner1Id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    summoner2Casts: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    summoner2Id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    teamDamagePercentage: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    damageTakenOnTeamPercentage: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    goldPerMinute: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    killParticipation: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    multikillsAfterAggressiveFlash: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    quickFirstTurret: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    skillshotsHit: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    soloKills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    largestCriticalStrike: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    teamId: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Colonnes spécifiques Summoner's Rift
    baronKills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    damageDealtToObjectives: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    dragonKills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    firstTowerKill: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    objectivesStolen: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    turretTakedowns: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    detectorWardsPlaced: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    neutralMinionsKilled: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    sightWardsBoughtInGame: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    visionScore: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    visionScorePerMinute: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    visionWardsBoughtInGame: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    stealthWardsPlaced: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    wardTakedowns: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    wardsPlaced: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    killsOnLanersEarlyJungleAsJungler: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    visionScoreAdvantageLaneOpponent: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    InfernalScalePickup: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    voidMonsterKill: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    buffsStolen: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    controlWardsPlaced: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    quickSoloKills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    scuttleCrabKills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    soloBaronKills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    takedownsAfterGainingLevelAdvantage: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    teamBaronKills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    teamElderDragonKills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    teamRiftHeraldKills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    turretPlatesTaken: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    teamPosition: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    # Relations
    match: Mapped["Match"] = relationship(back_populates="summoner_rift_participants")
    player: Mapped["Player"] = relationship(back_populates="summoner_rift_matches")

    def __repr__(self) -> str:
        return f"SummonerRift(matchId={self.matchId!r}, puuid={self.puuid!r}, championName={self.championName!r})"


class Aram(Base):
    """Modèle pour la table aram"""
    __tablename__ = "aram"

    # Clés primaires et étrangères
    matchId: Mapped[str] = mapped_column(
        String, ForeignKey("all_matches_id.matchId"), primary_key=True
    )
    puuid: Mapped[str] = mapped_column(
        String, ForeignKey("players.puuid"), primary_key=True
    )

    # Colonnes communes (simplifié pour l'exemple - ajoutez toutes les colonnes comme pour SummonerRift)
    championId: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    championName: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    kills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    deaths: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    assists: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    win: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    # Colonne spécifique ARAM
    snowballsHit: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Relations
    match: Mapped["Match"] = relationship(back_populates="aram_participants")
    player: Mapped["Player"] = relationship(back_populates="aram_matches")

    def __repr__(self) -> str:
        return f"Aram(matchId={self.matchId!r}, puuid={self.puuid!r})"


class Arena(Base):
    """Modèle pour la table arena"""
    __tablename__ = "arena"

    # Clés primaires et étrangères
    matchId: Mapped[str] = mapped_column(
        String, ForeignKey("all_matches_id.matchId"), primary_key=True
    )
    puuid: Mapped[str] = mapped_column(
        String, ForeignKey("players.puuid"), primary_key=True
    )

    # Colonnes communes (simplifié)
    championId: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    championName: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    kills: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    deaths: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    assists: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    win: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    # Colonnes spécifiques Arena
    playerAugment1: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    playerAugment2: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    playerAugment3: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    playerAugment4: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    playerSubteamId: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Relations
    match: Mapped["Match"] = relationship(back_populates="arena_participants")
    player: Mapped["Player"] = relationship(back_populates="arena_matches")

    def __repr__(self) -> str:
        return f"Arena(matchId={self.matchId!r}, puuid={self.puuid!r})"


class Remaining(Base):
    """Modèle pour la table remaining"""
    __tablename__ = "remaining"

    matchId: Mapped[str] = mapped_column(
        String, ForeignKey("all_matches_id.matchId"), primary_key=True
    )
    queueId: Mapped[int] = mapped_column(Integer, primary_key=True)

    # Joueurs (16 colonnes dynamiques)
    player1_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player2_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player3_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player4_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player5_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player6_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player7_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player8_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player9_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player10_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player11_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player12_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player13_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player14_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player15_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    player16_puuid: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    # Relation
    match: Mapped["Match"] = relationship(back_populates="remaining")

    def __repr__(self) -> str:
        return f"Remaining(matchId={self.matchId!r}, queueId={self.queueId!r})"