import json
import os
import sqlite3

import requests

DEFAULT_MFL_CONFIG = {
    "league_id": 35574,
    "season": 2026,
    "base_url": "https://api.myfantasyleague.com",
    "db_path": "MFL.db",
    "save_data": 0,
}


def load_mfl_config(config_path=None):
    config = dict(DEFAULT_MFL_CONFIG)

    candidate_paths = []
    if config_path:
        candidate_paths.append(config_path)
    candidate_paths.extend([
        os.path.join(os.getcwd(), "mfl_config.json"),
        os.path.join(os.getcwd(), ".mfl_config.json"),
    ])

    for path in candidate_paths:
        if not path or not os.path.exists(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f) or {}
            if isinstance(loaded, dict):
                config.update(loaded)
        except (OSError, ValueError):
            pass

    env_map = {
        "MFL_LEAGUE_ID": "league_id",
        "MFL_SEASON": "season",
        "MFL_BASE_URL": "base_url",
        "MFL_DB_PATH": "db_path",
        "MFL_SAVE_DATA": "save_data",
    }
    for env_name, key in env_map.items():
        value = os.getenv(env_name)
        if value is None or value == "":
            continue
        if key in {"league_id", "season", "save_data"}:
            try:
                value = int(value)
            except ValueError:
                continue
        config[key] = value

    return config


class MFLClient:
    def __init__(self, league_id=None, season=None, base_url=None, db_path=None, save_data=None, config_path=None):
        config = load_mfl_config(config_path)

        resolved_league_id = config["league_id"] if league_id is None else league_id
        resolved_season = config["season"] if season is None else season
        resolved_base_url = config["base_url"] if base_url is None else base_url
        resolved_db_path = config["db_path"] if db_path is None else db_path
        resolved_save_data = config["save_data"] if save_data is None else save_data

        self.league_id = int(resolved_league_id)
        self.season = int(resolved_season)
        self.base_url = str(resolved_base_url).rstrip("/")
        self.db_path = str(resolved_db_path)
        self.save_data = int(resolved_save_data)

    def _request(self, export_type, **params):
        query = {
            "TYPE": export_type,
            "L": self.league_id,
            "JSON": "1",
            **params,
        }
        url = f"{self.base_url}/{self.season}/export"
        response = requests.get(url, params=query, timeout=30)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def _as_list(value):
        if value is None:
            return []
        if isinstance(value, list):
            return value
        return [value]

    @staticmethod
    def _normalize_record(record):
        if isinstance(record, dict):
            return {str(key): MFLClient._normalize_value(value) for key, value in record.items()}
        if isinstance(record, list):
            return [MFLClient._normalize_record(item) for item in record]
        return record

    @staticmethod
    def _normalize_value(value):
        if isinstance(value, dict):
            return {str(key): MFLClient._normalize_value(item) for key, item in value.items()}
        if isinstance(value, list):
            return [MFLClient._normalize_value(item) for item in value]
        return value

    def _normalize_payload(self, payload):
        if payload is None:
            return {}
        if isinstance(payload, dict):
            if "league" in payload:
                return {"league": self._normalize_record(payload["league"])}
            if "rosters" in payload:
                return {"rosters": self._normalize_record(payload["rosters"])}
            if "players" in payload:
                return {"players": self._normalize_record(payload["players"])}
            if "liveScoring" in payload:
                return {"liveScoring": self._normalize_record(payload["liveScoring"])}
            if "weeklyResults" in payload:
                return {"weeklyResults": self._normalize_record(payload["weeklyResults"])}
            if "standings" in payload:
                return {"standings": self._normalize_record(payload["standings"])}
            if "schedule" in payload:
                return {"schedule": self._normalize_record(payload["schedule"])}
            if "draftResults" in payload:
                return {"draftResults": self._normalize_record(payload["draftResults"])}
            if "futureDraftPicks" in payload:
                return {"futureDraftPicks": self._normalize_record(payload["futureDraftPicks"])}
            if "freeAgents" in payload:
                return {"freeAgents": self._normalize_record(payload["freeAgents"])}
            if "transactions" in payload:
                return {"transactions": self._normalize_record(payload["transactions"])}
            if "adp" in payload:
                return {"adp": self._normalize_record(payload["adp"])}
        return self._normalize_record(payload)

    def get_league(self):
        return self._normalize_payload(self._request("league"))

    def get_rosters(self):
        return self._normalize_payload(self._request("rosters"))

    def get_players(self):
        return self._normalize_payload(self._request("players"))

    def get_live_scoring(self):
        return self._normalize_payload(self._request("liveScoring"))

    def get_weekly_results(self):
        return self._normalize_payload(self._request("weeklyResults"))

    def get_player_scores(self, week=None):
        params = {}
        if week is not None:
            params["W"] = week
        return self._normalize_payload(self._request("playerScores", **params))

    def get_standings(self):
        return self._normalize_payload(self._request("standings"))

    def get_schedule(self):
        return self._normalize_payload(self._request("schedule"))

    def get_draft_results(self):
        return self._normalize_payload(self._request("draftResults"))

    def get_future_draft_picks(self):
        return self._normalize_payload(self._request("futureDraftPicks"))

    def get_free_agents(self):
        return self._normalize_payload(self._request("freeAgents"))

    def get_transactions(self):
        return self._normalize_payload(self._request("transactions"))

    def get_adp(self):
        return self._normalize_payload(self._request("adp"))

    def get_available_exports(self):
        return {
            "League settings": "league",
            "Current rosters": "rosters",
            "Player list": "players",
            "Live scoring": "liveScoring",
            "Weekly results": "weeklyResults",
            "Player scores": "playerScores",
            "Standings": "standings",
            "Schedule": "schedule",
            "Draft results": "draftResults",
            "Future draft picks": "futureDraftPicks",
            "Free agents": "freeAgents",
            "Transactions": "transactions",
            "ADP": "adp",
        }


def get_player_lookup(client):
    payload = client.get_players()
    players = payload.get("players", {}).get("player", [])
    if isinstance(players, dict):
        players = [players]
    if not isinstance(players, list):
        players = []

    lookup = {}
    for player in players:
        if not isinstance(player, dict):
            continue

        player_id = str(player.get("id") or "").strip()
        if not player_id:
            continue

        lookup[player_id] = {
            "player_name": player.get("name") or player.get("fullName") or "Unknown",
            "position": player.get("position") or player.get("pos") or "",
        }

    return lookup


def extract_enriched_player_scores(client, week=None):
    raw_payload = client.get_player_scores(week=week)
    lookup = get_player_lookup(client)

    player_scores = raw_payload.get("playerScores", {})
    raw_scores = player_scores.get("playerScore", []) if isinstance(player_scores, dict) else []
    if isinstance(raw_scores, dict):
        raw_scores = [raw_scores]
    if not isinstance(raw_scores, list):
        raw_scores = []

    rows = []
    for item in raw_scores:
        if not isinstance(item, dict):
            continue

        player_id = str(item.get("id") or "").strip()
        player_meta = lookup.get(player_id, {})
        score = float(item.get("score") or 0)

        rows.append({
            "season_year": client.season,
            "week": player_scores.get("week") if isinstance(player_scores, dict) else week,
            "player_id": player_id,
            "player_name": player_meta.get("player_name", "Unknown"),
            "position": player_meta.get("position", ""),
            "score": score,
        })

    return rows


def save_players_table(client, db_path=None):
    db_path = client.db_path if db_path is None else db_path
    payload = client.get_players()
    players = payload.get("players", {}).get("player", [])
    if isinstance(players, dict):
        players = [players]
    if not isinstance(players, list):
        players = []

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS players (
            player_id TEXT PRIMARY KEY,
            player_name TEXT,
            player_position TEXT
        )
        """
    )

    inserted = 0
    for player in players:
        if not isinstance(player, dict):
            continue

        player_id = str(player.get("id") or "").strip()
        if not player_id:
            continue

        player_name = player.get("name") or player.get("fullName") or "Unknown"
        player_position = player.get("position") or player.get("pos") or ""

        cursor.execute(
            "INSERT OR REPLACE INTO players (player_id, player_name, player_position) VALUES (?, ?, ?)",
            (player_id, player_name, player_position),
        )
        inserted += 1

    conn.commit()
    conn.close()
    return inserted


def save_weekly_player_scores(rows, db_path=None):
    if db_path is None:
        db_path = "weekly_player_scores.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS weekly_player_scores (
            season_year INTEGER,
            week INTEGER,
            player_id TEXT,
            score REAL
        )
        """
    )

    inserted = 0
    for row in rows:
        if row.get("score") == 0.0:
            continue
        season_year = row.get("season_year") or 2026
        cursor.execute(
            "INSERT INTO weekly_player_scores (season_year, week, player_id, score) VALUES (?, ?, ?, ?)",
            (season_year, row["week"], row["player_id"], row["score"]),
        )
        inserted += 1

    conn.commit()
    conn.close()
    return inserted


def get_player_average_scores(db_path="weekly_player_scores.db", season_year=None, week=None):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    query = """
        SELECT
            p.player_id,
            p.player_name,
            p.player_position,
            COUNT(w.score) AS games_played,
            AVG(w.score) AS average_score,
            MIN(w.score) AS min_score,
            MAX(w.score) AS max_score
        FROM players p
        LEFT JOIN weekly_player_scores w
            ON p.player_id = w.player_id
    """
    params = []
    clauses = []

    if season_year is not None:
        clauses.append("w.season_year = ?")
        params.append(season_year)

    if week is not None:
        clauses.append("w.week = ?")
        params.append(week)

    if clauses:
        query += " WHERE " + " AND ".join(clauses)

    query += """
        GROUP BY p.player_id, p.player_name, p.player_position
        ORDER BY average_score DESC
    """

    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(row) for row in rows]


if __name__ == "__main__":
    client = MFLClient()

    if client.save_data == 1:
        week_number = input("Which week would you like to view? (enter 1-17, or press Enter for season): ").strip()

        save_players_table(client)

        if week_number:
            week = int(week_number)
            weekly_scores = extract_enriched_player_scores(client, week=week)
            save_weekly_player_scores(weekly_scores, db_path=client.db_path)
        else:
            season_scores = extract_enriched_player_scores(client)
            save_weekly_player_scores(season_scores, db_path=client.db_path)

        # Example filtered queries:
        # season_rows = get_player_average_scores(db_path=client.db_path, season_year=2023)
        # week_rows = get_player_average_scores(db_path=client.db_path, week=1)
        # season_and_week_rows = get_player_average_scores(db_path=client.db_path, season_year=2023, week=1)