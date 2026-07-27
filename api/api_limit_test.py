from api.api_calls import get_extended_match_history


puuids = {
    "Ejac Chirac" : "sZ_5zy4OihWQb5P4qohE3AGOH0Pk9IvlRW3Y0V4vKdLjFTVav-vEhC0ceFrSfI_q9BzCGtJGDjuMdg",
    "Duke Caboom" : "ncQgzH1j1lyhJ_tfEcoeAaGNK8FabsrSIg8nBoPJHnXgz2nigWEc7qhJ68EWgizQCZdByv_iE4gKfw",
    "DJ Génial" : "TK6KaZg-Od52mGrUm85ZZUTxhgPSjiY1uM92cKPoN_qjE7FtadTkCkib6bzh8NuGQG0LL0bf_bfjgA",
    "Yugi YOOOOOO" : "8-2i2RC38Wk3hXifJi_Lt4q4YEexReFSFlUWQBNqF8o71kMv_7FhzlUMJYiQn5aZpkQ3IeMAqzFSDg",
    "Full bis aka" : "Qf0ZXTZuRUhTC9OrYisKgCDqxYjUCntxSnoLPj6qBsDUVwW-Sl16UtcLUdgIhmVS-t488fdWlV10-g",
    "TwSS Foozi" : "G-4edZATmKDBSneSNv8hPnKeUZ9kdULgzJ-qscL1tQcDfbhuvFFFYwkoEiqJKuIVWvlCSkj3ulbXsw",
    "PruprUdyr" : "2TECz2BQkcrY_zDXJkVACqdovbfR7LigIcoxD25OJP-Uf01wU2uvcvjc4UepgPCxu4wL3fFByYA6Kw",
}


def main():
    """Teste le nombre d'ID de parties récupérables"""
    result = []
    for gameName, puuid in puuids.items():
        match_history = []
        for start in range(0, 2000, 100):
            matches_ids = get_extended_match_history(puuid, start, 100)
            if matches_ids:
                match_history.extend(matches_ids)
            else:
                break

        count = len(match_history)
        result.append([gameName, count])

    print(result)


if __name__ == "__main__":
    main()