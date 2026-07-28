"""
Télécharge les données complètes (matches et timeline) des parties de LoL qui ne sont pas déjà téléchargées.
Il compare la liste des matchs ciblés dans 'match_history.json' avec le registre des matchs déjà récupérés
'matches_registry.json', puis sauvegarde les nouvelles données localement en JSON.
"""

from pathlib import Path
import json

from api.api_calls import get_match_data, get_match_timeline, wait


DIRECTORY_FILEPATH = Path(__file__).resolve().parent.parent / "data"
REGISTRY_FILEPATH = DIRECTORY_FILEPATH / "matches_registry.json"
MATCH_HISTORY_FILEPATH = Path(__file__).resolve().parent.parent / "api" / "match_history.json"
WAIT_TIME = 4


def init_registry() -> list[str]:
    """Crée le fichier de registre s'il n'existe pas et retourne son contenu."""
    REGISTRY_FILEPATH.parent.mkdir(parents=True, exist_ok=True)
    if not REGISTRY_FILEPATH.exists():
        REGISTRY_FILEPATH.write_text("[]", encoding="utf-8")
        return []
    with open(REGISTRY_FILEPATH, "r", encoding="utf-8") as f:
        return json.load(f)


def write_data_to_json(data: dict, timeline_data: dict, match_id: str):
    """Écrit le contenu récupéré dans un fichier JSON."""
    try:
        data_filepath = DIRECTORY_FILEPATH / "matches" / f"{match_id}.json"
        timeline_filepath = DIRECTORY_FILEPATH / "timeline" / f"{match_id}.json"

        data_filepath.parent.mkdir(parents=True, exist_ok=True)
        timeline_filepath.parent.mkdir(parents=True, exist_ok=True)

        with open(data_filepath, "w") as f:
            json.dump(data, f, indent=4)
        with open(timeline_filepath, "w") as f:
            json.dump(timeline_data, f, indent=4)

        print(f"Les données de la partie {match_id} ont bien été sauvegardées.")
        return match_id

    except Exception as e:
        print(f"Une erreur s'est produite : {e}.")


def process_match(match_id: str, match_registry: list[str]) -> bool:
    """Télécharge et sauvegarde un match s'il n'est pas présent dans le registre."""
    if match_id in match_registry:
        print(f"Le match {match_id} est déjà présent dans le registre.")
        return False
    try:
        data = get_match_data(match_id)
        timeline_data = get_match_timeline(match_id)
        write_data_to_json(data, timeline_data, match_id)
        match_registry.append(match_id)
        update_registry(match_registry)
    except Exception as e:
        print(f"Erreur sur le match {match_id} : {e}")
        return False
    finally:
        wait(WAIT_TIME)
    return True


def update_registry(matches_registry: list[str]):
    """Met à jour le registre."""
    with open(REGISTRY_FILEPATH, "w", encoding="utf-8") as f:
        print("Registre mis à jour.")
        json.dump(matches_registry, f, indent=4)


def main():
    """Télécharge les données des parties et de leurs timelines
    puis les enregistre sous la forme de fichiers JSON."""
    match_registry = init_registry()
    nbr_match_ajoutes = nbr_match_ignores = 0

    if not MATCH_HISTORY_FILEPATH.exists():
        print(f"Le fichier {MATCH_HISTORY_FILEPATH} est introuvable.")
        return

    with open(MATCH_HISTORY_FILEPATH, "r", encoding='utf-8') as f:
        matches_to_download = json.load(f)

    for match_id in matches_to_download:
        if process_match(match_id, match_registry):
            nbr_match_ajoutes += 1
        else:
            nbr_match_ignores += 1


    print("\n--- Traitement terminé ---")
    print(f"Matchs téléchargés et ajoutés au registre : {nbr_match_ajoutes}.")
    print(f"Matchs ignorés car déjà présents dans le registre : {nbr_match_ignores}.")
    print("--------------------------")


if __name__ == "__main__":
    main()
