"""
Point d'entrée pour GitHub Actions : ne lance QUE la synchro des joueurs
et des matchs (pas les données de référence, qui n'ont pas besoin d'être
rafraîchies aussi souvent).
"""

from database.seed.players import sync_players
from database.seed.matches import sync_matches_from_api

if __name__ == "__main__":
    sync_players()
    sync_matches_from_api(nbr_game=10, save_to_disk=False)
