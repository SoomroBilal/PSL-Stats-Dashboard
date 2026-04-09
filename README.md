# 🏏 PSL Stats Dashboard

An interactive Streamlit dashboard for Pakistan Super League (PSL) cricket statistics, built from Cricsheet JSON data.

## Setup

```bash
pip install streamlit plotly pandas
```

## Run

```bash
streamlit run app.py
```

Then open http://localhost:8501 in your browser.

## Loading Your Data

**Option 1 — Full season (recommended):**
1. Place all your PSL Cricsheet JSON files in one folder (e.g. `psl_2025/`)
2. In the sidebar, select "Upload folder path"
3. Enter the folder path, e.g. `/Users/you/Downloads/psl_2025`

**Option 2 — Single match:**
1. Select "Single match file" in the sidebar
2. Upload any individual JSON file

## Dashboard Tabs

| Tab | What you'll find |
|-----|-----------------|
| 📊 Overview | Wins, run rates, phase breakdowns, toss analysis |
| 🏏 Batting | Leaderboard, SR vs Avg scatter, phase splits, individual deep-dives |
| 🎳 Bowling | Wicket takers, economy, dismissal types, bowler-batter heatmap |
| 📈 Match Analysis | Over-by-over charts, run progression, full scorecard |
| ⚔️ Head to Head | Win splits, phase-wise run rate comparison between any two teams |

## Data Format

Expects Cricsheet JSON format (https://cricsheet.org/downloads/). Each file is one match.
PSL files are under "Pakistan Super League" on the Cricsheet website.

## File Structure

```
psl_dashboard/
├── app.py        ← Main Streamlit app
├── parser.py     ← JSON parser & data loader
└── README.md     ← This file
```
