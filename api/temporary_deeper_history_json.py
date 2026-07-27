"""Script temporaire permettant de remonter jusqu'au parties les plus anciennes."""

import json
from pathlib import Path

from api.api_calls import get_puuid, get_extended_match_history
from database.players_table import PLAYERS

FILEPATH = Path(__file__).parent / "match_history.json"


def write_match_history(match_history: list, gameName: str, tagLine: str) -> int:
    """Écrit l'ID des parties dans un fichier JSON tout en vérifiant si
    elles n'y sont pas déjà."""
    try:
        FILEPATH.parent.mkdir(parents=True, exist_ok=True)
        # Vérification de l'existence du JSON et création dans le cas échéant
        if not FILEPATH.exists():
            with open(FILEPATH, "w") as f:
                json.dump([], f, indent=4)

        with open(FILEPATH, "r+") as f:
            try:
                data = json.load(f)
            # Si le fichier est vide, on commence avec une liste vide
            except json.JSONDecodeError:
                data = []

            new_matches = [
                match for match in match_history if match not in data]
            if new_matches:
                if len(new_matches) == 1:
                    print(
                        "Une nouvelle partie a été trouvée et va être ajouté "
                        f"pour {gameName}#{tagLine} : {new_matches}.")

                else:
                    print(
                        f"{len(new_matches)} nouvelles parties ont été "
                        f"trouvées et vont être ajoutés pour {gameName}: "
                        f"{new_matches}.")

                data.extend(new_matches)
                # Trie la liste avant de la sauvegarder dans le JSON
                data.sort()
                # Replace le curseur au début du fichier
                f.seek(0)
                json.dump(data, f, indent=4)
                f.truncate()
                return len(new_matches)
            else:
                print(
                    "Aucune nouvelle partie n'a été trouvée pour "
                    f"{gameName}.")
                return 0
    except Exception as e:
        print(f"An error occurred: {e}")


def main(users: list):
    """Récupère l'ID des parties des joueurs listés
    et les enregistrent dans un fichier JSON."""
    number_new_matches = 0
    for gameName, tagLine in users:
        puuid = get_puuid(gameName, tagLine)
        if puuid:
            match_history = []
            for start in range(0, 2000, 100):
                matches_ids = get_extended_match_history(puuid, start, 100)
                match_history.extend(matches_ids)
            number_new_matches += write_match_history(match_history, gameName, tagLine)
        else:
            print(
                f"Impossible de récupérer le puuid pour '{gameName}#"
                f"{tagLine}.")
    print("\n--- Résumé ---")
    if number_new_matches == 0:
        print("Aucun nouveau match trouvé.")
    elif number_new_matches == 1:
        print("1 match ajouté")
    else:
        print(f"{number_new_matches} match(s) ajouté(s)")
    print("Fin de la mise à jour du fichier JSON")


if __name__ == "__main__":
    main(PLAYERS)
