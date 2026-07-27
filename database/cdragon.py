"""
Récupère et maintient à jour les tables concernant les données
de League of Legends issues du dossier dragontail à chaque mise à jour.
"""
import json
from sqlalchemy import insert

from database.db import ENGINE
from ui.constants import RUNES_REFORGED_JSON, SUMMONER_SPELLS_JSON
from ui.paths import AUGMENTS_ARENA_JSON
from database.tables import summoner_spells_table, runes_reforged_table, augments_table
from database.players_table import check_table_exists


def create_augments_table(ENGINE):
    if not check_table_exists("augments"):
        print("Création de la table 'augments'")
        augments_table.create(ENGINE)
        with open(AUGMENTS_ARENA_JSON, encoding="utf-8") as f:
            data = json.load(f)

        with ENGINE.connect() as conn:
            conn.execute(insert(augments_table), [
                {'id': augment["id"],
                 'name': augment["name"],
                 'icon_small': augment["iconSmall"],
                 'icon_large': augment["iconLarge"],
                 'description': augment["desc"],
                 } for augment in data["augments"]
            ])
            conn.commit()
    else:
        print("La Table 'augments' existe déjà.")

def create_runes_reforged_table(ENGINE):
    if not check_table_exists("runes_reforged"):
        print("Création de la table 'runes_reforged'")
        runes_reforged_table.create(ENGINE)
        with open(RUNES_REFORGED_JSON, encoding="utf-8") as f:
            data = json.load(f)

        rows = []

        for style in data: # Rune majeure (ex: Domination, Sorcery…)
            rows.append({
                "id": style["id"],
                "key": style["key"],
                "icon": style["icon"],
                "is_style": True,
            })

            for slot in style["slots"]: # Runes mineures dans chaque slot
                for rune in slot["runes"]:
                    rows.append({
                        "id": rune["id"],
                        "key": rune["key"],
                        "icon": rune["icon"],
                        "is_style": False,
                    })

        with ENGINE.connect() as conn:
            conn.execute(insert(runes_reforged_table), rows)
            conn.commit()
    else:
        print("La Table 'runes_reforged' existe déjà.")

def create_summoner_spells_table(ENGINE):
    if not check_table_exists("summoner_spells"):
        print("Création de la table 'summoner_spells'")
        summoner_spells_table.create(ENGINE)
        with open(SUMMONER_SPELLS_JSON, encoding="utf-8") as f:
            data = json.load(f)

        with ENGINE.connect() as conn:
            conn.execute(insert(summoner_spells_table), [
                {"id": int(spell["key"]), "name": spell["id"]}
                for spell in data["data"].values()
            ])
            conn.commit()
    else:
        print("La Table 'summoner_spells' existe déjà.")


def main():
    create_augments_table(ENGINE)
    create_runes_reforged_table(ENGINE)
    create_summoner_spells_table(ENGINE)

if __name__ == '__main__':
    main()
