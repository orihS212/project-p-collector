# ProjetP — Collector

Collecteur de données League of Legends : récupère l'historique de matchs des
joueurs suivis via l'API Riot, ainsi que les données de référence du jeu
(summoner spells, runes, augments) via Data Dragon / CDragon, et alimente une
base PostgreSQL (Supabase).

Ce collector est volontairement séparé du client (application PySide6) : il
détient la clé API Riot et les identifiants d'écriture sur la base, et ne
tourne que sur la machine de son propriétaire — jamais packagé ni distribué.

## Prérequis

- Python 3.11+
- Une base PostgreSQL accessible (ce projet est pensé pour Supabase, mais
  n'importe quel Postgres fonctionne)
- Une clé API Riot Games ([developer.riotgames.com](https://developer.riotgames.com/))

## Installation

```bash
python -m venv .venv
source .venv/bin/activate  # ou .venv\Scripts\activate sous Windows
pip install -r requirements.txt
cp .env.example .env
```

Puis édite `.env` avec tes propres valeurs (voir ci-dessous).

## Variables d'environnement (`.env`)

| Variable | Description |
|---|---|
| `RIOT_API_KEY` | Clé API Riot Games |
| `POSTGRES_USER` | Utilisateur PostgreSQL (droits d'écriture) |
| `POSTGRES_PASSWORD` | Mot de passe associé |
| `POSTGRES_HOST` | Hôte de la base (ex: `db.xxxxx.supabase.co`) |
| `POSTGRES_PORT` | Port PostgreSQL (généralement `5432`) |
| `POSTGRES_DB` | Nom de la base |
| `TRACKED_PLAYERS` | Riot ID des joueurs à suivre, séparés par des virgules : `Nom1#Tag1,Nom2#Tag2` |

`.env` est ignoré par Git (`.gitignore`) — ne jamais le committer.

## Structure du projet

```
project-p-collector/
├── pipeline.py              # point d'entrée unique : lance le pipeline complet
├── config.py                 # config applicative (joueurs suivis, chemins data/)
│
├── api/
│   └── api_calls.py          # tous les appels à l'API Riot Games
│
├── database/
│   ├── db.py                  # connexion (ENGINE, METADATA) + config Postgres
│   ├── db_utils.py            # classe générique DatabaseUtils (backup/restore, table_exists...)
│   ├── schema.py               # init_schema() : crée les tables manquantes
│   │
│   ├── models/                 # définitions des tables SQLAlchemy (pas d'effet de bord)
│   │   ├── __init__.py          # import explicite de TOUTES les tables (garantit create_all complet)
│   │   ├── matches.py            # all_matches_id, summoner_rift, aram, arena, remaining
│   │   ├── players.py            # players
│   │   └── reference_data.py     # summoner_spells, runes_reforged, arena_augments
│   │
│   └── seed/                   # logique de peuplement/synchronisation des données
│       ├── reference_data.py     # summoner spells / runes / augments (Data Dragon, CDragon)
│       ├── players.py             # joueurs suivis (API Riot)
│       └── matches.py             # matchs (API Riot + cache local + insertion DB)
│
└── data/                      # cache local des matchs bruts (irremplaçables, voir plus bas)
    ├── matches/                 # {matchId}.json
    ├── timeline/                # {matchId}.json (timeline, pas encore exploitée)
    └── matches_registry.json    # registre des matchs déjà téléchargés
```

## Utilisation

### Pipeline complet

```bash
python pipeline.py
```

Enchaîne, dans l'ordre : données de référence → joueurs → matchs des joueurs
suivis (dernier `nbr_game` défini dans `pipeline.py`).

### Étapes individuelles

```python
from database.seed.reference_data import sync_all_reference_data
from database.seed.players import sync_players
from database.seed.matches import sync_matches_from_api, sync_matches_from_local_json

sync_all_reference_data()          # summoner_spells, runes_reforged, arena_augments
sync_players()                     # players (ajout + refresh des pseudos)
sync_matches_from_api(nbr_game=20) # nouveaux matchs des joueurs suivis
```

## Le dossier `data/` : à ne jamais perdre

`data/matches/` contient les données brutes de chaque match téléchargé depuis
l'API Riot. **Ces données ne sont pas re-téléchargeables** : l'API Riot ne
donne accès qu'aux ~100 matchs les plus récents par joueur, donc un match qui
sort de cette fenêtre est perdu si tu n'as pas gardé le JSON local.

C'est aussi ce qui permet de reconstruire la base sans aucun appel API,
par exemple après un reset accidentel :

```python
from database.schema import init_schema
from database.seed.reference_data import sync_all_reference_data
from database.seed.players import sync_players
from database.seed.matches import sync_matches_from_local_json

init_schema()
sync_all_reference_data()
sync_players()
sync_matches_from_local_json()  # relit data/matches/*.json, zéro appel API
```

`data/` est ignoré par Git (trop volumineux, propre à chaque installation) —
pense à en garder une copie de ton côté (disque externe, cloud storage...).

## Notes

- Le plan gratuit Supabase n'inclut pas de backup automatique. `database/db_utils.py`
  fournit `POSTGRES.back_up_database()` / `POSTGRES.restore_database()` pour
  une sauvegarde manuelle ponctuelle (nécessite `pg_dump`/`pg_restore` installés
  localement).
- Les tables `summoner_spells`, `runes_reforged`, `arena_augments` sont
  entièrement régénérables à tout moment via `sync_all_reference_data()` —
  aucune sauvegarde nécessaire pour elles.
