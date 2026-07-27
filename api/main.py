"""Script obsolète à supprimer."""

import pandas as pd
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
import time

from api.api_calls import get_match_data, get_puuid, get_match_history
from database.players_table import PLAYERS
from database.db import ENGINE, METADATA
from database.tables import match_table, summoner_rift_table, aram_table, arena_table,\
    remaining_table



def df_match_data(data: dict) -> pd.DataFrame:
    """Crée un DataFrame contenant les données du match."""
    match_info = data['info']
    match_data = {
        'matchId': data['metadata']['matchId'],
        'gameDuration': match_info['gameDuration'],
        'gameCreation': match_info['gameCreation'],
        'queueId': match_info['queueId'],
        'gameVersion': match_info['gameVersion']
    }
    match_df = pd.DataFrame([match_data])
    return match_df


def df_participant(data: dict) -> pd.DataFrame:
    """Crée un DataFrame contenant les données du
    match de chaque participant."""
    match_info = data['info']
    participants_data = []
    match_id = data['metadata']['matchId']
    # Boucle sur chaque participant de la partie
    for participant in match_info['participants']:
        challenges = participant.get('challenges', {})
        # Ajoute un dictionnaire contenant les informations de la partie
        # dans la liste participants_data
        participants_data.append({
            'matchId': match_id,
            'puuid': participant.get('puuid'),
            'championId': participant.get('championId'),
            'championName': participant.get('championName'),
            'kills': participant.get('kills'),
            'deaths': participant.get('deaths'),
            'assists': participant.get('assists'),
            'physicalDamageDealtToChampions': participant.get(
                'physicalDamageDealtToChampions'),
            'magicDamageDealtToChampions': participant.get(
                'magicDamageDealtToChampions'),
            'trueDamageDealtToChampions': participant.get(
                'trueDamageDealtToChampions'),
            'totalDamageDealtToChampions': participant.get(
                'totalDamageDealtToChampions'),
            'teamDamagePercentage': challenges.get('teamDamagePercentage'),
            'totalDamageShieldedOnTeammates': participant.get(
                'totalDamageShieldedOnTeammates'),
            'totalHealsOnTeammates': participant.get('totalHealsOnTeammates'),
            'totalHeal': participant.get('totalHeal'),
            'damageSelfMitigated': participant.get('damageSelfMitigated'),
            'physicalDamageTaken': participant.get('physicalDamageTaken'),
            'magicDamageTaken': participant.get('magicDamageTaken'),
            'trueDamageTaken': participant.get('trueDamageTaken'),
            'totalDamageTaken': participant.get('totalDamageTaken'),
            'damageTakenOnTeamPercentage': challenges.get(
                'damageTakenOnTeamPercentage'),
            'effectiveHealAndShielding': challenges.get(
                'effectiveHealAndShielding'),
            'allInPings': participant.get('allInPings'),
            'assistMePings': participant.get('assistMePings'),
            'commandPings': participant.get('commandPings'),
            'enemyMissingPings': participant.get('enemyMissingPings'),
            'enemyVisionPings': participant.get('enemyVisionPings'),
            'holdPings': participant.get('holdPings'),
            'getBackPings': participant.get('getBackPings'),
            'needVisionPings': participant.get('needVisionPings'),
            'onMyWayPings': participant.get('onMyWayPings'),
            'visionClearedPings': participant.get('visionClearedPings'),
            'win': participant.get('win'),
            'fistBumpParticipation': challenges.get('fistBumpParticipation'),
            'damagePerMinute': challenges.get('damagePerMinute'),
            'kda': challenges.get('kda'),
            'killParticipation': challenges.get('killParticipation'),
            'multiKillOneSpell': challenges.get('multiKillOneSpell'),
            'snowballsHit': challenges.get('snowballsHit'),
            'riotIdGameName': participant.get('riotIdGameName'),
            'riotIdTagline': participant.get('riotIdTagline'),
            'summonerLevel': participant.get('summonerLevel'),
            'firstBloodKill': participant.get('firstBloodKill'),
            'soloKills': challenges.get('soloKills'),
            'doubleKills': participant.get('doubleKills'),
            'tripleKills': participant.get('tripleKills'),
            'quadraKills': participant.get('quadraKills'),
            'pentaKills': participant.get('pentaKills'),
            'largestMultiKill': participant.get('largestMultiKill'),
            'killingSprees': challenges.get('killingSprees'),
            'largestKillingSpree': participant.get('largestKillingSpree'),
            'dragonKills': participant.get('dragonKills'),
            'baronKills': participant.get('baronKills'),
            'teamBaronKills': challenges.get('teamBaronKills'),
            'teamElderDragonKills': challenges.get('teamElderDragonKills'),
            'teamRiftHeraldKills': challenges.get('teamRiftHeraldKills'),
            'damageDealtToObjectives': participant.get(
                'damageDealtToObjectives'),
            'firstTowerKill': participant.get('firstTowerKill'),
            'objectivesStolen': participant.get('objectivesStolen'),
            'turretTakedowns': participant.get('turretTakedowns'),
            'detectorWardsPlaced': participant.get('detectorWardsPlaced'),
            'neutralMinionsKilled': participant.get('neutralMinionsKilled'),
            'sightWardsBoughtInGame': participant.get(
                'sightWardsBoughtInGame'),
            'visionScore': participant.get('visionScore'),
            'visionScorePerMinute': challenges.get('visionScorePerMinute'),
            'visionWardsBoughtInGame': participant.get(
                'visionWardsBoughtInGame'),
            'wardsPlaced': participant.get('wardsPlaced'),
            'killsOnLanersEarlyJungleAsJungler': challenges.get(
                'killsOnLanersEarlyJungleAsJungler'),
            'visionScoreAdvantageLaneOpponent': challenges.get(
                'visionScoreAdvantageLaneOpponent'),
            'InfernalScalePickup': challenges.get('InfernalScalePickup'),
            'voidMonsterKill': challenges.get('voidMonsterKill'),
            'buffsStolen': challenges.get('buffsStolen'),
            'controlWardsPlaced': challenges.get('controlWardsPlaced'),
            'quickSoloKills': challenges.get('quickSoloKills'),
            'scuttleCrabKills': challenges.get('scuttleCrabKills'),
            'soloBaronKills': challenges.get('soloBaronKills'),
            'stealthWardsPlaced': challenges.get('stealthWardsPlaced'),
            'takedownsAfterGainingLevelAdvantage': challenges.get(
                'takedownsAfterGainingLevelAdvantage'),
            'turretPlatesTaken': challenges.get('turretPlatesTaken'),
            'wardTakedowns': challenges.get('wardTakedowns'),
            'damageDealtToTurrets': participant.get('damageDealtToTurrets'),
            'totalMinionsKilled': participant.get('totalMinionsKilled'),
            'totalTimeSpentDead': participant.get('totalTimeSpentDead'),
            'longestTimeSpentLiving': participant.get(
                'longestTimeSpentLiving'),
            'gameEndedInSurrender': participant.get('gameEndedInSurrender'),
            'goldEarned': participant.get('goldEarned'),
            'goldPerMinute': challenges.get('goldPerMinute'),
            'summoner1Casts': participant.get('summoner1Casts'),
            'summoner1Id': participant.get('summoner1Id'),
            'summoner2Casts': participant.get('summoner2Casts'),
            'summoner2Id': participant.get('summoner2Id'),
            'teamPosition': participant.get('teamPosition'),
            'multikillsAfterAggressiveFlash': challenges.get(
                'multikillsAfterAggressiveFlash'),
            'quickFirstTurret': challenges.get('quickFirstTurret'),
            'skillshotsHit': challenges.get('skillshotsHit'),
            'largestCriticalStrike': participant.get('largestCriticalStrike'),
            'teamId': participant.get('teamId'),
            'playerAugment1': participant.get('playerAugment1'),
            'playerAugment2': participant.get('playerAugment2'),
            'playerAugment3': participant.get('playerAugment3'),
            'playerAugment4': participant.get('playerAugment4'),
            'playerSubteamId': participant.get('playerSubteamId'),
            'abilityUses': challenges.get('abilityUses'),
            'spell1Casts': participant.get('spell1Casts'),
            'spell2Casts': participant.get('spell2Casts'),
            'spell3Casts': participant.get('spell3Casts'),
            'spell4Casts': participant.get('spell4Casts'),
        })
    df = pd.DataFrame(participants_data)
    return df


def insert_data_to_sql(match_df: pd.DataFrame, map_df: pd.DataFrame):
    """Insère les données du match dans les tables appropriées."""
    with ENGINE.connect() as conn:
        try:
            queue_id = int(match_df['queueId'].iloc[0])
            match_id = match_df['matchId'].iloc[0]
            table = None
            # queueIds de la faille de l'invocateur
            if queue_id in [400, 420, 440, 700]:
                table = summoner_rift_table
            # queueId de l'abime hurlant
            elif queue_id in [450, 720]:
                table = aram_table
            # queueId de l'arène 2v2
            elif queue_id == 1700:
                table = arena_table

            # Insertion des matchs dans 'all_matches_id'
            match_data = match_df.to_dict(orient="records")
            insert_stmt = pg_insert(match_table).values(match_data)
            conn.execute(insert_stmt)

            # Prépare les données à insérer en filtrant
            # les colonnes selon la table
            if table is not None:
                columns = [col.name for col in table.columns if
                           col.name in map_df.columns]
                filtered_df = map_df[columns]
                participants_data = filtered_df.to_dict(orient="records")

            # Insertion dans la table appropriée
                if participants_data:
                    insert_stmt = pg_insert(
                        table).values(participants_data)
                    conn.execute(insert_stmt)
            # Insertion dans la table 'remaining_table'
            else:
                remaining_data = {
                    'matchId': match_id,
                    'queueId': queue_id
                }
                puuids = map_df['puuid'].tolist()
                conn.execute(_insert_remaining_data(remaining_data, puuids))
            conn.commit()

        except Exception as e:
            print(f"Erreur lors de l'insertion : {e}")
            conn.rollback()


def _insert_remaining_data(remaining_data, puuids):
    """Gère la logique de création de colonne des joueurs puis envoie les
    données de la table 'remaining'"""
    # Entrée des colonnes 'player{i}_puuid'
    for i in range(16):
        col_name = f"player{i+1}_puuid"
        if i < len(puuids):
            remaining_data[col_name] = puuids[i]
        else:
            remaining_data[col_name] = None
    return pg_insert(remaining_table).values(remaining_data)


def match_id_exists(match_id: str) -> bool:
    """Vérifie si un matchId existe déjà dans la table all_matches_id."""
    with ENGINE.connect() as conn:
        stmt = select(match_table.c.matchId).where(
            match_table.c.matchId == match_id)
        result = conn.execute(stmt).fetchone()
        return result is not None


def main(nbr_game: int = 5):
    """
    Récupère les données de matchs de League of Legends via l'API Riot
    puis les insère dans une base de données PostgreSQL.
    """
    if not 0 < nbr_game <= 100:
        raise ValueError("Le nombre de parties doit être compris entre 1 et 100")
    # Permet de s'assurer que les tables existent
    METADATA.create_all(ENGINE)

    nbr_match_ignores = nbr_match_ajoutes = 0
    # Set pour éviter les doublons initiaux
    all_match_ids = set()

    print(f"Récupération de {nbr_game} matchIds depuis l'API Riot....")

    for gameName, tagLine in PLAYERS:
        puuid = get_puuid(gameName, tagLine)
        if puuid:
            recent_matches_list = get_match_history(puuid, nbr_game)
            print(f" -> {len(recent_matches_list)} match(s) trouvé(s).")
            all_match_ids.update(recent_matches_list)
            time.sleep(1.3)
        else:
            continue


    # Conversion du set en liste pour l'itération
    match_ids_to_process = list(all_match_ids)
    total_matches = len(match_ids_to_process)
    print(f"\nDébut du traitement de {total_matches} match(s) unique(s).")

    for index, match_id in enumerate(match_ids_to_process):
        print(f"\nTraitement du match {index + 1}/{total_matches}: {match_id}")
        if match_id_exists(match_id):
            nbr_match_ignores += 1
            print(
                f" -> Le match existe déjà. {nbr_match_ignores} match(s) "
                "ignoré(s) au total")
            continue

        print(f" -> Téléchargement des données pour {match_id}...")
        data = get_match_data(match_id)
        time.sleep(1.3)
        match_df = df_match_data(data)
        map_df = df_participant(data)
        insert_data_to_sql(match_df, map_df)
        nbr_match_ajoutes += 1
        print(f" -> Données insérées avec succès. {nbr_match_ajoutes} "
              "matchs ajouté(s) au total")

    print("\n--- Traitement Terminé ---")
    print(f"Nombre total de match IDs uniques trouvés : {total_matches}")
    print(f"Matchs ajoutés à la base de données : {nbr_match_ajoutes}")
    print(f"Matchs ignorés car déjà présents : {nbr_match_ignores}")
    print("--------------------------")


if __name__ == "__main__":
    main()
