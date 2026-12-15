import requests
import time
import os
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("RIOT_API_KEY")
if not API_KEY:
    raise ValueError("Clé API non trouvée. Veuillez définir 'RIOT_API_KEY' "
                     "dans la variable environment.")

HEADERS = {"X-Riot-Token": API_KEY}


def wait(seconds: float = 1.3):
    """Force le script à s'arrêter pendant un temps de 1.3 seconde par défault."""
    time.sleep(seconds)


def get_puuid(game_name: str, tag_line: str) -> str | None:
    """Récupère le puuid via le nom du joueur."""
    try:
        url_puuid = (
            "https://europe.api.riotgames.com/riot/account/v1/accounts/"
            f"by-riot-id/{game_name}/{tag_line}"
        )
        print(f"Requête PUUID pour '{game_name}#{tag_line}' ...")
        time.sleep(0.2)
        return _call_api(url_puuid).get("puuid")
    except requests.exceptions.RequestException as e:
        if e.response is not None and e.response.status_code == 404:
            print(f"PUUID non trouvé (404) pour {game_name}#{tag_line}.")
        else:
            print(
                f"Erreur lors de la récupération du PUUID pour '{game_name}#"
                f"{tag_line}': {e}"
            )
        return None


def get_game_name_and_tag_line(puuid):
    """Récupère le gameName et le tagLine depuis le puuid."""
    url = f"https://europe.api.riotgames.com/riot/account/v1/accounts/by-puuid/{puuid}"
    data = _call_api(url)
    game_name = data.get("gameName")
    tag_line = data.get("tagLine")
    return game_name, tag_line


def get_match_history(puuid: str, nbr_game: int = 10) -> list:
    """Récupère l'id des parties égales à nbr_games via le puuid."""
    if not 0 <= nbr_game <= 100:
        print(
            "Avertissement: nbr_game doit être entre 1 et 100.")
        nbr_game = 100
    try:
        url_history = (
            "https://europe.api.riotgames.com/lol/match/v5/matches/"
            f"by-puuid/{puuid}/ids?start=0&count={nbr_game}"
        )
        print(
            f"Requête des {nbr_game} derniers matchs ...")
        time.sleep(0.2)
        return _call_api(url_history)
    except requests.exceptions.RequestException as e:
        print(f"Error getting match history for {puuid}: {e}")
        return []


def get_extended_match_history(puuid: str, start: int = 0, nbr_game: int = 100) -> list | None:
    """Récupère l'id des parties égales à nbr_games via le puuid.
    Permet de remonter plus loins dans les parties (supposé jusqu'à 2000)
    """
    try:
        url_history = (
            "https://europe.api.riotgames.com/lol/match/v5/matches/"
            f"by-puuid/{puuid}/ids?start={start}&count={nbr_game}"
        )
        print(
            f"Requête des matchs {start} à {start+nbr_game}...")
        time.sleep(1.2)
        return _call_api(url_history)
    except requests.exceptions.RequestException as e:
        print(f"Error getting match history for {puuid}: {e}")
        return []


def get_match_data(matchId: str) -> dict | None:
    """Récupère les données d'une partie sous forme de dictionnaire."""
    try:
        url_match_data = (
            f"https://europe.api.riotgames.com/lol/match/v5/matches/"
            f"{matchId}"
        )
        return _call_api(url_match_data)
    except requests.exceptions.RequestException as e:
        print(
            "Erreur lors de la récupération des données pour le match"
            f"{matchId} : {e}."
        )
        return None


def get_match_timeline(matchId: str) -> dict | None:
    """Récupère les données timeline d'une partie sous forme de dictionnaire."""
    try:
        url_match_data = (
            f"https://europe.api.riotgames.com/lol/match/v5/matches/"
            f"{matchId}/timeline"
        )
        return _call_api(url_match_data)
    except requests.exceptions.RequestException as e:
        print(
            "Erreur lors de la récupération des données pour le match"
            f"{matchId} : {e}."
        )
        return None


def get_summoner_infos(puuid: str):
    """Retourne des informations sur l'invocateur à l'aide de son PUUID."""
    try:
        url_summoner_info = f"https://euw1.api.riotgames.com/lol/summoner/v4/summoners/by-puuid/{puuid}"
        return _call_api(url_summoner_info)
    except requests.exceptions.RequestException as e:
        print(f"Erreur lors de la récupération des données pour le joueur {puuid} : {e}.")
        return None


def _call_api(url: str, max_retries: int = 5):
    """Permet d'envoyer les requêtes API et d'attendre si le nombre maximum
    de requêtes a été atteint."""
    for attempt in range(max_retries):
        try:
            response = requests.get(url, headers=HEADERS, timeout=10)
        except requests.exceptions.RequestException as e:
            # Coupure réseau ou délai dépassé : temporaire, on réessaie.
            print(f"Erreur réseau ({e.__class__.__name__}) pour {url}. Nouvel essai dans {2 ** attempt} s.")
            time.sleep(2 ** attempt)
            continue

        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", 60))
            print(f"Limite de taux atteinte. Nouvel essai dans {retry_after} secondes.")
            time.sleep(retry_after)
            continue
        if response.status_code >= 500:
            print(f"Erreur serveur Riot ({response.status_code}) pour {url}. Nouvel essai dans {2 ** attempt} s.")
            time.sleep(2 ** attempt)
            continue

        response.raise_for_status()  # 4xx : erreur définitive, laissée à l'appelant
        return response.json()

    print(f"Échec après {max_retries} tentatives pour {url}.")
    return None


def get_ranked_data(puuid: str) -> list[dict]:
    rank_url = f"https://euw1.api.riotgames.com/lol/league/v4/entries/by-puuid/{puuid}"
    return _call_api(rank_url)


if __name__ == "__main__":
    puuid = "sZ_5zy4OihWQb5P4qohE3AGOH0Pk9IvlRW3Y0V4vKdLjFTVav-vEhC0ceFrSfI_q9BzCGtJGDjuMdg"
    print(get_ranked_data(puuid))