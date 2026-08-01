"""Point d'entrée pour GitHub Actions (Une fois toutes les six heures)."""

from database.seed.players import sync_players
from database.seed.matches import sync_matches_from_api

if __name__ == "__main__":
    sync_players()
    sync_matches_from_api(nbr_game=10, save_to_disk=False)
