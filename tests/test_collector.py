"""Tests du collector, sans réseau ni base : python -m unittest discover tests"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# Valeurs factices : aucun test ne contacte Riot ni la base.
for key, value in {"RIOT_API_KEY": "test", "POSTGRES_USER": "test", "POSTGRES_PASSWORD": "test",
                   "POSTGRES_HOST": "localhost", "POSTGRES_PORT": "5432", "POSTGRES_DB": "test"}.items():
    os.environ.setdefault(key, value)

import requests
from sqlalchemy.dialects import postgresql

from api import api_calls
from config import DATA_MATCHES_DIR
from database.models import summoner_rift_table, aram_table, arena_table
from database.seed import matches, players


def _participant(puuid: str) -> dict:
    return {
        "puuid": puuid, "championName": "Ahri", "championId": 103, "kills": 5, "deaths": 2, "assists": 7,
        "win": True, "item0": 3089, "summoner1Id": 4, "summoner2Id": 14,
        "challenges": {"kda": 6.0, "damagePerMinute": 812.5},
        "perks": {"styles": [{"style": 8100, "selections": [{"perk": 8112}]}, {"style": 8200}]},
        "notAColumn": "ignoré",
    }


SAMPLE_MATCH = {
    "metadata": {"matchId": "EUW1_1"},
    "info": {"queueId": 420, "gameDuration": 1800, "gameCreation": 1, "participants": [_participant("a")]},
}


def _response(status: int, body: dict | None = None) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(body or {}).encode()
    return response


class ParserTest(unittest.TestCase):
    def test_participant_row_flattens_challenges_and_runes(self):
        [row] = matches._extract_participant_rows(SAMPLE_MATCH, summoner_rift_table)
        self.assertEqual(row["matchId"], "EUW1_1")
        self.assertEqual(row["championName"], "Ahri")
        self.assertEqual(row["kda"], 6.0)              # vient de "challenges"
        self.assertEqual(row["keystone"], 8112)        # vient de perks.styles[0].selections[0]
        self.assertEqual(row["primaryStyle"], 8100)
        self.assertEqual(row["subStyle"], 8200)
        self.assertNotIn("notAColumn", row)

    def test_queue_routing(self):
        self.assertIs(matches._choose_participant_table(420), summoner_rift_table)
        self.assertIs(matches._choose_participant_table(450), aram_table)
        self.assertIs(matches._choose_participant_table(1700), arena_table)
        self.assertIsNone(matches._choose_participant_table(1750))  # voulu : va dans "remaining"

    def test_real_cached_ranked_match_still_parses(self):
        """Détecte un champ renommé par Riot, à partir d'un vrai match du cache local."""
        files = sorted(DATA_MATCHES_DIR.glob("*.json"), reverse=True)[:300] if DATA_MATCHES_DIR.is_dir() else []
        data = next((d for d in (json.loads(f.read_text(encoding="utf-8")) for f in files)
                     if d.get("info", {}).get("queueId") == 420), None)
        if data is None:
            self.skipTest("pas de match classé dans le cache local data/matches")
        rows = matches._extract_participant_rows(data, summoner_rift_table)
        self.assertEqual(len(rows), 10)
        for column in ("puuid", "championName", "kda", "damagePerMinute", "keystone", "subStyle", "win"):
            self.assertTrue(all(row[column] is not None for row in rows), f"colonne vide : {column}")

    def test_local_cache_missing_or_truncated_file_means_download_again(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(matches, "DATA_MATCHES_DIR", Path(tmp)):
            (Path(tmp) / "EUW1_ok.json").write_text(json.dumps(SAMPLE_MATCH), encoding="utf-8")
            (Path(tmp) / "EUW1_cut.json").write_text('{"metadata": {"matchId"', encoding="utf-8")
            self.assertEqual(matches._load_local_matches("EUW1_ok"), SAMPLE_MATCH)
            self.assertIsNone(matches._load_local_matches("EUW1_cut"))
            self.assertIsNone(matches._load_local_matches("EUW1_absent"))

    def test_insert_match_ignores_duplicates(self):
        engine = mock.MagicMock()
        with mock.patch.object(matches, "ENGINE", engine):
            matches.insert_match(SAMPLE_MATCH)
        conn = engine.begin.return_value.__enter__.return_value
        statements = [str(c.args[0].compile(dialect=postgresql.dialect())) for c in conn.execute.call_args_list]
        self.assertEqual(len(statements), 2)
        self.assertTrue(all("ON CONFLICT DO NOTHING" in s for s in statements))


@mock.patch.object(api_calls.time, "sleep")
class CallApiTest(unittest.TestCase):
    def test_retries_network_and_server_errors(self, sleep):
        side_effect = [requests.ConnectionError(), _response(503), _response(200, {"ok": True})]
        with mock.patch.object(api_calls.requests, "get", side_effect=side_effect) as get:
            self.assertEqual(api_calls._call_api("url"), {"ok": True})
        self.assertEqual(get.call_args.kwargs["timeout"], 10)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [1, 2])

    def test_client_error_is_raised_at_once(self, sleep):
        with mock.patch.object(api_calls.requests, "get", return_value=_response(404)) as get:
            with self.assertRaises(requests.HTTPError):
                api_calls._call_api("url")
        self.assertEqual(get.call_count, 1)

    def test_gives_up_with_none(self, sleep):
        with mock.patch.object(api_calls.requests, "get", return_value=_response(503)):
            self.assertIsNone(api_calls._call_api("url", max_retries=3))


class RanksTest(unittest.TestCase):
    def test_ranks_kept_when_riot_does_not_answer(self):
        engine = mock.MagicMock()
        with mock.patch.object(players, "ENGINE", engine), mock.patch.object(players, "get_ranked_data", return_value=None):
            players.upsert_ranks("puuid")
        engine.begin.assert_not_called()

    def test_unranked_player_is_cleared(self):
        engine = mock.MagicMock()
        with mock.patch.object(players, "ENGINE", engine), mock.patch.object(players, "get_ranked_data", return_value=[]):
            players.upsert_ranks("puuid")
        engine.begin.assert_called_once()


if __name__ == "__main__":
    unittest.main()
