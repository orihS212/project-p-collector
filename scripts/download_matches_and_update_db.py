"""Point d'entrée pour le planificateur de tâches Windows (Une fois par jour à 19h)."""

from database.seed.reference_data import sync_all_reference_data
from database.seed.players import sync_players
from database.seed.matches import sync_matches_from_api

if __name__ == "__main__":
    sync_all_reference_data()
    sync_players()
    sync_matches_from_api(nbr_game=20, save_to_disk=True)
