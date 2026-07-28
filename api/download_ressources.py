"""
Télécharge et met à jour les données graphiques de LoL via
CDragon et dragontail dans le dossier data.
"""

import subprocess
import requests
import tarfile
from pathlib import Path
from ui.paths import (
    CDRAGON_URL, SNIP_SNIP_EXE, DRAGONTAIL_BASE_DIR, AUGMENTS_ICONS_DIR,
    AUGMENTS_ARENA_JSON, QUEUES_JSON
)


CDRAGON_SNIP_SNIP_DOWNLOADS = [
    {
        "url": f"{CDRAGON_URL}/game/assets/ux/cherry/augments/icons/",
        "destination": AUGMENTS_ICONS_DIR,
        "filter": None,
        "description": "icônes des augmentations du mode arena"
    }
]

CDRAGON_JSON_DOWNLOADS = [
    {
        "url": f"{CDRAGON_URL}/cdragon/arena/fr_fr.json",
        "destination": AUGMENTS_ARENA_JSON.parent,
        "description": "JSON contenant les ids des augmentations du mode arena"
    },
    {
        "url": f"{CDRAGON_URL}/plugins/rcp-be-lol-game-data/global/fr_fr/v1/queues.json",
        "destination": QUEUES_JSON.parent,
        "description": "JSON contenant les ids des modes de jeu ou queues"
    }
]

def get_latest_version() -> str:
    """Récupère la dernière version du dragontail depuis l'API Riot."""
    response = requests.get("https://ddragon.leagueoflegends.com/api/versions.json", timeout=10)
    response.raise_for_status()
    return response.json()[0]

def download_dragontail(version: str):
    """Télécharge et extrait le dragontail si la version n'est pas déjà présente."""
    dest_dir = DRAGONTAIL_BASE_DIR / f"Patch_{version}"
    if dest_dir.exists():
        # print(f"Dragontail '{version}' déjà présent.")
        return

    url = f"https://ddragon.leagueoflegends.com/cdn/dragontail-{version}.tgz"
    archive_path = DRAGONTAIL_BASE_DIR / f"dragontail-{version}.tgz"
    DRAGONTAIL_BASE_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Téléchargement du dragontail {version}...")
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(archive_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)

    print("Extraction...")
    dest_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path) as tar:
        tar.extractall(dest_dir, filter="data")

    archive_path.unlink()  # supprime le .tgz après extraction
    print(f"Dragontail {version} prêt dans {dest_dir}")

def download_cdragon_file(url, destination: Path, description: str = None):
    """Télécharge les fichiers JSON du site CDragon via requests."""
    destination.mkdir(parents=True, exist_ok=True)
    filename = url.split("/")[-1]
    response = requests.get(url)
    response.raise_for_status()
    with open(destination / filename, "wb") as file:
        file.write(response.content)

    print(f"Téléchargement de '{description}' terminé.")

def download_cdragon_directory(url: str, destination: Path, filter: str = None, description: str = None):
    """Télécharge les dossiers contenant les données de LoL sur le site CDragon via snip-snip."""
    destination.mkdir(parents=True, exist_ok=True)
    cmd = [str(SNIP_SNIP_EXE), url, "--output", destination, "--skip", "--overwrite=false"]
    if filter:
        cmd += ["--filter", filter]
    subprocess.run(cmd, check=True)
    print(f"Téléchargement de '{description}' terminé.")

def main():
    """
    Télécharge les dossiers CDragon via snip-snip puis les JSON
    via requests et télécharge la dernière version de dragontail
    """
    for entry in CDRAGON_SNIP_SNIP_DOWNLOADS:
        download_cdragon_directory(
            url=entry["url"],
            destination=entry["destination"],
            filter=entry["filter"],
            description=entry["description"]
        )
    for entry in CDRAGON_JSON_DOWNLOADS:
        download_cdragon_file(
            url=entry["url"],
            destination=entry["destination"],
            description=entry["description"]
        )

    version = get_latest_version()
    download_dragontail(version)

if __name__ == "__main__":
    main()
