"""
Point d'import unique et explicite de toutes les tables du projet.

Ce fichier garantit que METADATA.create_all() créera bien
l'intégralité du schéma, quel que soit le script lancé — plus besoin de
compter sur un import "accidentel" via une autre chaîne de dépendances.

Toute nouvelle table doit être ajoutée ici pour être prise en compte.
"""

from database.models.matches import (
    match_table,
    summoner_rift_table,
    aram_table,
    arena_table,
    remaining_table
)
from database.models.players import players_table, players_ranks_table
from database.models.reference_data import (
    summoner_spells_table,
    runes_reforged_table,
    augments_table
)

__all__ = [
    "match_table",
    "summoner_rift_table",
    "aram_table",
    "arena_table",
    "remaining_table",
    "players_table",
    "players_ranks_table",
    "summoner_spells_table",
    "runes_reforged_table",
    "augments_table"
]
