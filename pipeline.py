"""
Point d'entrée unique du collector.
"""

from database.seed.reference_data import sync_all_reference_data
from database.seed.players import sync_players
from database.seed.matches import sync_matches_from_api, sync_matches_from_local_json

if __name__ == "__main__":
    sync_all_reference_data()
    sync_players()
    sync_matches_from_api(nbr_game=15)
    # sync_matches_from_local_json()