import json
import os
import glob
import pandas as pd


def parse_match(filepath):
    with open(filepath) as f:
        data = json.load(f)

    info = data["info"]
    match_id = os.path.splitext(os.path.basename(filepath))[0]
    teams = info["teams"]
    date = info["dates"][0] if info.get("dates") else None
    venue = info.get("venue", "Unknown")
    season = info.get("season", "Unknown")
    outcome = info.get("outcome", {})
    winner = outcome.get("winner", "No result")
    toss = info.get("toss", {})
    event = info.get("event", {})
    match_number = event.get("match_number", None)

    rows = []
    for innings_idx, innings in enumerate(data.get("innings", [])):
        batting_team = innings["team"]
        bowling_team = teams[0] if teams[1] == batting_team else teams[1]

        for over_data in innings.get("overs", []):
            over_num = over_data["over"]
            for ball_idx, delivery in enumerate(over_data.get("deliveries", [])):
                wickets = delivery.get("wickets", [])
                wicket_kind = wickets[0]["kind"] if wickets else None
                player_out = wickets[0]["player_out"] if wickets else None
                extras = delivery.get("extras", {})

                rows.append({
                    "match_id": match_id,
                    "match_number": match_number,
                    "date": date,
                    "season": season,
                    "venue": venue,
                    "team1": teams[0],
                    "team2": teams[1],
                    "winner": winner,
                    "toss_winner": toss.get("winner"),
                    "toss_decision": toss.get("decision"),
                    "innings": innings_idx + 1,
                    "batting_team": batting_team,
                    "bowling_team": bowling_team,
                    "over": over_num,
                    "ball": ball_idx,
                    "batter": delivery.get("batter"),
                    "bowler": delivery.get("bowler"),
                    "non_striker": delivery.get("non_striker"),
                    "runs_batter": delivery["runs"]["batter"],
                    "runs_extras": delivery["runs"]["extras"],
                    "runs_total": delivery["runs"]["total"],
                    "is_wicket": 1 if wickets else 0,
                    "wicket_kind": wicket_kind,
                    "player_out": player_out,
                    "extras_type": list(extras.keys())[0] if extras else None,
                    "is_wide": 1 if "wides" in extras else 0,
                    "is_noball": 1 if "noballs" in extras else 0,
                    "is_boundary": 1 if delivery["runs"]["batter"] in [4, 6] else 0,
                    "is_six": 1 if delivery["runs"]["batter"] == 6 else 0,
                    "is_four": 1 if delivery["runs"]["batter"] == 4 else 0,
                    # Phase
                    "phase": (
                        "Powerplay" if over_num < 6
                        else "Middle" if over_num < 15
                        else "Death"
                    ),
                })
    return rows


def load_all_matches(folder):
    all_rows = []
    files = glob.glob(os.path.join(folder, "*.json"))
    for fp in files:
        try:
            all_rows.extend(parse_match(fp))
        except Exception as e:
            print(f"Skipping {fp}: {e}")
    df = pd.DataFrame(all_rows)
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
    return df


def load_single_match(filepath):
    rows = parse_match(filepath)
    df = pd.DataFrame(rows)
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
    return df
