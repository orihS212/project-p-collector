"""
Insère les données stockées en local 'depuis data/matches' dans PostgreSQL
dans le cas d'une création de base de données.
"""

import json
import time
import typer
from pathlib import Path

from database.db import ENGINE, METADATA
from json_to_sql import extract_match_data, extract_participants_data, insert_data_to_sql, match_id_exists


def load_local_matches(base_dir: Path) -> dict[str, dict]:
    """Charge les données de matchs depuis les fichiers JSON locaux."""
    matches: dict[str, dict] = {}

    if base_dir.is_dir():
        json_files = list(base_dir.glob("*.json"))
        print(f"Dossier détecté : {base_dir} ({len(json_files)} fichier(s))")
        for json_file in json_files:
            try:
                with open(json_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                # Le matchId peut être déduit du nom de fichier ou de la clé 'metadata'
                match_id = data.get('metadata', {}).get('matchId', json_file.stem)
                matches[match_id] = data
            except (json.JSONDecodeError, KeyError) as e:
                print(f"Impossible de lire {json_file.name} : {e}")
        print(f"  → {len(matches)} match(s) chargé(s).")
        return matches

    return matches


def main():
    """
    Lit les données de matchs LoL depuis les fichiers JSON locaux
    et les insère dans la base de données PostgreSQL.
    """
    start_global = time.perf_counter()

    METADATA.create_all(ENGINE)
    nbr_match_ignores = nbr_match_ajoutes = nbr_erreurs = 0

    data_dir = Path(__file__).parent.parent / "data" / "matches"

    print("Chargement des données locales...")
    all_matches = load_local_matches(data_dir)

    if not all_matches:
        print(
            f"Erreur : aucune donnée trouvée.\n"
            f"  Vérifiez que le dossier '{data_dir}' existe et contient des fichiers .json,\n"
            f"  ou que le fichier '{data_dir.parent / 'match_data_all.json'}' est présent."
        )
        raise typer.Exit(code=1)

    total_matches = len(all_matches)
    print(f"\nDébut du traitement de {total_matches} match(s).")

    for index, (match_id, data) in enumerate(all_matches.items()):
        print(f"\nTraitement du match {index + 1}/{total_matches}: {match_id}")

        if match_id_exists(match_id):
            nbr_match_ignores += 1
            print(f"Déjà présent en BDD. ({nbr_match_ignores} ignoré(s) au total)")
            continue

        try:
            match_data = extract_match_data(data)
            participants = extract_participants_data(data)
            insert_data_to_sql(match_data, participants)
            nbr_match_ajoutes += 1
            print(f"Inséré. ({nbr_match_ajoutes} ajouté(s) au total)")
        except (KeyError, ValueError) as e:
            nbr_erreurs += 1
            print(f"Données invalides pour {match_id} : {e}")

    elapsed = time.perf_counter() - start_global

    print("\n--- Traitement Terminé ---")
    print(f"Match(s) uniques traités  : {total_matches}")
    print(f"Ajoutés en base           : {nbr_match_ajoutes}")
    print(f"Ignorés (déjà présents)   : {nbr_match_ignores}")
    print(f"Erreurs de données        : {nbr_erreurs}")
    print(f"Temps total               : {elapsed:.2f}s")
    print("--------------------------")


if __name__ == "__main__":
    main()