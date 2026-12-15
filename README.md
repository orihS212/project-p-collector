# ProjetP — Collector

Collecteur de données League of Legends : récupère l'historique de matchs des
joueurs suivis via l'API Riot, ainsi que les données de référence du jeu
(summoner spells, runes, augments) via Data Dragon / CDragon, et alimente une
base PostgreSQL (Supabase).

Ce collector est volontairement séparé du client (application PySide6) : il
détient la clé API Riot et les identifiants d'écriture sur la base, et ne
tourne que sur la machine de son propriétaire — jamais packagé ni distribué.

## Prérequis

* Python 3.12+
* Une base PostgreSQL accessible (ce projet est pensé pour Supabase, mais
n'importe quel Postgres fonctionne)
* Une clé API Riot Games ([developer.riotgames.com](https://developer.riotgames.com/))

## Installation

```bash
python -m venv .venv
source .venv/bin/activate  # ou .venv\\Scripts\\activate sous Windows
pip install -r requirements.txt
cp .env.example .env
```

Puis édite `.env` avec tes propres valeurs (voir ci-dessous).

## Variables d'environnement (`.env`)

|Variable|Description|
|-|-|
|`RIOT\_API\_KEY`|Clé API Riot Games|
|`POSTGRES\_USER`|Utilisateur PostgreSQL (droits d'écriture)|
|`POSTGRES\_PASSWORD`|Mot de passe associé|
|`POSTGRES\_HOST`|Hôte de la base (ex: `db.xxxxx.supabase.co`)|
|`POSTGRES\_PORT`|Port PostgreSQL (généralement `5432`)|
|`POSTGRES\_DB`|Nom de la base|
|`TRACKED\_PLAYERS`|Riot ID des joueurs à suivre, séparés par des virgules : `Nom1#Tag1,Nom2#Tag2`|

`.env` est ignoré par Git (`.gitignore`) — ne jamais le committer.

## Structure du projet

```
project-p-collector/
├── config.py                 # config applicative (joueurs suivis, chemins data/)
│
├── scripts/
│   ├── download\_matches\_and\_update\_db.py  # run local complet (tâche planifiée Windows, 19h)
│   └── sync\_players\_and\_matches.py        # run GitHub Actions (toutes les 6 h)
│
├── api/
│   └── api\_calls.py          # tous les appels à l'API Riot Games
│
├── database/
│   ├── db.py                  # connexion (ENGINE, METADATA) + config Postgres
│   ├── migrations/            # SQL appliqué à la main sur Supabase (RLS, fonctions du client)
│   │
│   ├── models/                 # définitions des tables SQLAlchemy (pas d'effet de bord)
│   │   ├── \_\_init\_\_.py          # import explicite de TOUTES les tables (garantit create\_all complet)
│   │   ├── matches.py            # all\_matches\_id, summoner\_rift, aram, arena, remaining
│   │   ├── players.py            # players
│   │   └── reference\_data.py     # summoner\_spells, runes\_reforged, arena\_augments
│   │
│   └── seed/                   # logique de peuplement/synchronisation des données
│       ├── reference\_data.py     # summoner spells / runes / augments (Data Dragon, CDragon)
│       ├── players.py             # joueurs suivis (API Riot)
│       └── matches.py             # matchs (API Riot + cache local + insertion DB)
│
└── data/                      # cache local des matchs bruts (irremplaçables, voir plus bas)
    ├── matches/                 # {matchId}.json
    └── timeline/                # {matchId}.json (timeline, pas encore exploitée)


```

## Utilisation

### Pipeline complet

```bash
python -m scripts.download_matches_and_update_db
```

Enchaîne, dans l'ordre : données de référence → joueurs → matchs des joueurs
suivis (`nbr_game` défini dans le script), avec cache disque dans `data/`.

### Tests

```bash
python -m unittest discover tests
```

### Étapes individuelles

```python
from database.seed.reference\_data import sync\_all\_reference\_data
from database.seed.players import sync\_players
from database.seed.matches import sync\_matches\_from\_api, sync\_matches\_from\_local\_json

sync\_all\_reference\_data()          # summoner\_spells, runes\_reforged, arena\_augments
sync\_players()                     # players (ajout + refresh des pseudos)
sync\_matches\_from\_api(nbr\_game=20) # nouveaux matchs des joueurs suivis


```

## Le dossier `data/` : à ne jamais perdre

`data/matches/` contient les données brutes de chaque match téléchargé depuis
l'API Riot. **Ces données ne sont pas re-téléchargeables** : l'API Riot ne
donne accès qu'aux \~100 matchs les plus récents par joueur, donc un match qui
sort de cette fenêtre est perdu si tu n'as pas gardé le JSON local.

C'est aussi ce qui permet de reconstruire la base sans aucun appel API,
par exemple après un reset accidentel :

```python
from database.seed.reference\_data import sync\_all\_reference\_data
from database.seed.players import sync\_players
from database.seed.matches import sync\_matches\_from\_local\_json

sync\_all\_reference\_data()          # crée aussi les tables manquantes
sync\_players()
sync\_matches\_from\_local\_json()  # relit data/matches/\*.json, zéro appel API
```

`data/` est ignoré par Git (trop volumineux, propre à chaque installation) —
pense à en garder une copie de ton côté (disque externe, cloud storage...).

## Notes

* Le plan gratuit Supabase n'inclut pas de backup automatique. Sauvegarde
manuelle avec les outils PostgreSQL installés localement (mot de passe via
`PGPASSWORD`) :
`pg_dump -h <POSTGRES_HOST> -p 5432 -U <POSTGRES_USER> -F c -f db.backup <POSTGRES_DB>`,
puis `pg_restore --clean --if-exists -h ... -U ... -d <POSTGRES_DB> db.backup` pour restaurer.
* Les tables `summoner\_spells`, `runes\_reforged`, `arena\_augments` sont
entièrement régénérables à tout moment via `sync\_all\_reference\_data()` —
aucune sauvegarde nécessaire pour elles.

