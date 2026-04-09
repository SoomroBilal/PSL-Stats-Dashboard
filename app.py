import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from parser import load_all_matches, load_single_match

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="PSL Stats Dashboard",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .metric-card {
        background: #1e1e2e;
        border: 1px solid #313244;
        border-radius: 12px;
        padding: 1rem 1.25rem;
        text-align: center;
    }
    .metric-label { font-size: 12px; color: #a6adc8; margin-bottom: 4px; text-transform: uppercase; letter-spacing: .05em; }
    .metric-value { font-size: 28px; font-weight: 700; color: #cdd6f4; }
    .metric-sub   { font-size: 12px; color: #6c7086; margin-top: 2px; }
    .section-header {
        font-size: 18px; font-weight: 600; color: #cdd6f4;
        border-left: 4px solid #89b4fa; padding-left: 10px;
        margin: 1.5rem 0 1rem;
    }
    div[data-testid="stTabs"] button { font-size: 14px; font-weight: 500; }
</style>
""", unsafe_allow_html=True)

PSL_COLORS = {
    "Islamabad United":    "#e63946",
    "Lahore Qalandars":    "#06d6a0",
    "Karachi Kings":        "#118ab2",
    "Peshawar Zalmi":      "#ffd166",
    "Quetta Gladiators":   "#9b5de5",
    "Multan Sultans":      "#f77f00",
    "default":             "#89b4fa",
}

def team_color(team):
    return PSL_COLORS.get(team, PSL_COLORS["default"])

def metric_card(label, value, sub=""):
    return f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
        <div class="metric-sub">{sub}</div>
    </div>"""

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/en/thumb/0/0c/Pakistan_Super_League_logo.svg/200px-Pakistan_Super_League_logo.svg.png", width=120)
    st.title("PSL Dashboard")
    st.markdown("---")

    data_mode = st.radio("Data source", ["Upload folder path", "Single match file"])

    df = pd.DataFrame()

    if data_mode == "Upload folder path":
        folder = st.text_input("Folder with JSON files", placeholder="/path/to/psl_json/")
        if folder and os.path.isdir(folder):
            with st.spinner("Parsing matches..."):
                df = load_all_matches(folder)
            st.success(f"Loaded {df['match_id'].nunique()} matches")
        elif folder:
            st.error("Folder not found")
    else:
        uploaded = st.file_uploader("Upload a match JSON", type="json")
        if uploaded:
            import tempfile, json
            with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as tmp:
                json.dump(json.load(uploaded), tmp)
                tmp_path = tmp.name
            df = load_single_match(tmp_path)
            st.success("Match loaded!")

    # Demo: auto-load the sample file if it exists
    sample = "/mnt/user-data/uploads/959175.json"
    if df.empty and os.path.exists(sample):
        df = load_single_match(sample)
        st.info("Showing demo match: Islamabad United vs Quetta Gladiators (2016)")

    if not df.empty:
        st.markdown("---")
        st.markdown("**Filters**")
        seasons = sorted(df["season"].unique())
        sel_season = st.multiselect("Season", seasons, default=seasons)
        df = df[df["season"].isin(sel_season)]

        teams = sorted(set(df["team1"].tolist() + df["team2"].tolist()))
        sel_team = st.selectbox("Focus Team (batting)", ["All"] + teams)


# ── Guard ─────────────────────────────────────────────────────────────────────
if df.empty:
    st.markdown("## 🏏 PSL Stats Dashboard")
    st.info("Load your PSL JSON files using the sidebar to get started.")
    st.markdown("""
    **How to use:**
    1. Place all your Cricsheet JSON match files in one folder
    2. Enter the folder path in the sidebar
    3. Explore stats across all tabs

    **Single match demo** is loaded automatically if you have uploaded one file.
    """)
    st.stop()

# ── Derived frames ────────────────────────────────────────────────────────────
batting_df = df[df["is_wide"] == 0].copy()   # legal balls faced
if sel_team != "All":
    bat_focus = batting_df[batting_df["batting_team"] == sel_team]
    bowl_focus = batting_df[batting_df["bowling_team"] == sel_team]
else:
    bat_focus = batting_df
    bowl_focus = batting_df

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Overview", "🏏 Batting", "🎳 Bowling", "📈 Match Analysis", "⚔️ Head to Head"
])


# ════════════════════════════════════════════════════════════════════════════
# TAB 1 — OVERVIEW
# ════════════════════════════════════════════════════════════════════════════
with tab1:
    st.markdown('<div class="section-header">Tournament Overview</div>', unsafe_allow_html=True)

    matches  = df["match_id"].nunique()
    total_runs = batting_df["runs_total"].sum()
    total_wkts = batting_df["is_wicket"].sum()
    boundaries = batting_df["is_boundary"].sum()
    sixes = batting_df["is_six"].sum()

    cols = st.columns(5)
    cards = [
        ("Matches", matches, ""),
        ("Total Runs", f"{total_runs:,}", ""),
        ("Wickets", total_wkts, ""),
        ("Boundaries", boundaries, f"4s + 6s"),
        ("Sixes", sixes, ""),
    ]
    for col, (lbl, val, sub) in zip(cols, cards):
        col.markdown(metric_card(lbl, val, sub), unsafe_allow_html=True)

    st.markdown('<div class="section-header">Team Performance</div>', unsafe_allow_html=True)

    # Wins per team
    match_results = df.drop_duplicates("match_id")[["match_id", "winner", "team1", "team2"]]
    win_counts = match_results["winner"].value_counts().reset_index()
    win_counts.columns = ["team", "wins"]
    win_counts["color"] = win_counts["team"].apply(team_color)

    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(win_counts, x="wins", y="team", orientation="h",
                     color="team", color_discrete_map=PSL_COLORS,
                     title="Wins by Team", template="plotly_dark")
        fig.update_layout(showlegend=False, yaxis_title="", xaxis_title="Wins",
                          plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Run rate by team
        team_runs = batting_df.groupby("batting_team").agg(
            runs=("runs_total", "sum"),
            balls=("runs_total", "count")
        ).reset_index()
        team_runs["run_rate"] = (team_runs["runs"] / team_runs["balls"] * 6).round(2)
        team_runs.columns = ["team", "runs", "balls", "run_rate"]

        fig2 = px.bar(team_runs.sort_values("run_rate", ascending=False),
                      x="team", y="run_rate", color="team",
                      color_discrete_map=PSL_COLORS,
                      title="Average Run Rate by Team", template="plotly_dark")
        fig2.update_layout(showlegend=False, xaxis_title="", yaxis_title="Run Rate",
                           plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig2, use_container_width=True)

    # Phase breakdown
    st.markdown('<div class="section-header">Phase-wise Run Distribution</div>', unsafe_allow_html=True)
    phase_data = batting_df.groupby(["batting_team", "phase"]).agg(
        runs=("runs_total", "sum"),
        wickets=("is_wicket", "sum"),
        balls=("runs_total", "count")
    ).reset_index()
    phase_data["rr"] = (phase_data["runs"] / phase_data["balls"] * 6).round(2)
    phase_order = ["Powerplay", "Middle", "Death"]
    phase_data["phase"] = pd.Categorical(phase_data["phase"], categories=phase_order, ordered=True)
    phase_data = phase_data.sort_values("phase")

    fig3 = px.bar(phase_data, x="batting_team", y="runs", color="phase",
                  barmode="group",
                  color_discrete_sequence=["#89b4fa", "#a6e3a1", "#f38ba8"],
                  title="Runs per Phase by Team", template="plotly_dark")
    fig3.update_layout(xaxis_title="", yaxis_title="Total Runs",
                       plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig3, use_container_width=True)

    # Toss analysis
    st.markdown('<div class="section-header">Toss Analysis</div>', unsafe_allow_html=True)
    match_meta = df.drop_duplicates("match_id")[["match_id","toss_winner","toss_decision","winner"]].dropna()
    match_meta["toss_won_match"] = match_meta["toss_winner"] == match_meta["winner"]
    toss_win_pct = match_meta["toss_won_match"].mean() * 100

    col_a, col_b = st.columns(2)
    with col_a:
        st.metric("Toss winner wins match", f"{toss_win_pct:.1f}%")
        dec_counts = match_meta["toss_decision"].value_counts().reset_index()
        dec_counts.columns = ["decision", "count"]
        fig_t = px.pie(dec_counts, names="decision", values="count",
                       title="Toss Decision Split", template="plotly_dark",
                       color_discrete_sequence=["#89b4fa", "#a6e3a1"])
        fig_t.update_layout(paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_t, use_container_width=True)

    with col_b:
        decision_win = match_meta.groupby("toss_decision")["toss_won_match"].mean().reset_index()
        decision_win.columns = ["decision", "win_rate"]
        decision_win["win_rate"] = (decision_win["win_rate"] * 100).round(1)
        fig_dw = px.bar(decision_win, x="decision", y="win_rate",
                        color="decision", color_discrete_sequence=["#89b4fa", "#a6e3a1"],
                        title="Win Rate by Toss Decision (%)", template="plotly_dark")
        fig_dw.update_layout(showlegend=False, xaxis_title="", yaxis_title="Win %",
                              plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_dw, use_container_width=True)


# ════════════════════════════════════════════════════════════════════════════
# TAB 2 — BATTING
# ════════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown('<div class="section-header">Batting Leaderboard</div>', unsafe_allow_html=True)

    batter_stats = bat_focus.groupby("batter").agg(
        runs=("runs_batter", "sum"),
        balls=("runs_batter", "count"),
        fours=("is_four", "sum"),
        sixes=("is_six", "sum"),
        dismissals=("is_wicket", "sum"),
        innings=("match_id", "nunique"),
    ).reset_index()
    batter_stats["sr"] = (batter_stats["runs"] / batter_stats["balls"] * 100).round(1)
    batter_stats["avg"] = (batter_stats["runs"] / batter_stats["dismissals"].replace(0, 1)).round(1)
    batter_stats = batter_stats[batter_stats["balls"] >= 10].sort_values("runs", ascending=False)

    top_n = st.slider("Show top N batters", 5, 30, 15, key="bat_slider")
    top_bat = batter_stats.head(top_n)

    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(top_bat, x="runs", y="batter", orientation="h",
                     color="sr", color_continuous_scale="Blues",
                     title=f"Top {top_n} Run Scorers (color = Strike Rate)",
                     template="plotly_dark", text="runs")
        fig.update_traces(textposition="outside")
        fig.update_layout(yaxis=dict(autorange="reversed"), yaxis_title="",
                          xaxis_title="Runs", coloraxis_showscale=True,
                          plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig2 = px.scatter(batter_stats[batter_stats["balls"] >= 30],
                          x="sr", y="avg", size="runs", color="runs",
                          hover_name="batter", color_continuous_scale="Viridis",
                          title="Strike Rate vs Average (bubble = total runs)",
                          template="plotly_dark")
        fig2.update_layout(xaxis_title="Strike Rate", yaxis_title="Average",
                           plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig2, use_container_width=True)

    # Phase batting
    st.markdown('<div class="section-header">Phase-wise Batting</div>', unsafe_allow_html=True)
    phase_bat = bat_focus.groupby(["batter", "phase"]).agg(
        runs=("runs_batter", "sum"),
        balls=("runs_batter", "count")
    ).reset_index()
    phase_bat["sr"] = (phase_bat["runs"] / phase_bat["balls"] * 100).round(1)
    phase_bat = phase_bat[phase_bat["balls"] >= 10]
    top_phase_batters = phase_bat.groupby("batter")["runs"].sum().nlargest(12).index
    phase_bat_top = phase_bat[phase_bat["batter"].isin(top_phase_batters)]

    fig3 = px.bar(phase_bat_top, x="batter", y="runs", color="phase",
                  barmode="stack",
                  color_discrete_map={"Powerplay": "#89b4fa", "Middle": "#a6e3a1", "Death": "#f38ba8"},
                  title="Top Batters: Runs by Phase", template="plotly_dark")
    fig3.update_layout(xaxis_title="", yaxis_title="Runs",
                       plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig3, use_container_width=True)

    # Batter deep dive
    st.markdown('<div class="section-header">Individual Batter Deep Dive</div>', unsafe_allow_html=True)
    all_batters = sorted(bat_focus["batter"].unique())
    sel_batter = st.selectbox("Select batter", all_batters)
    b_df = bat_focus[bat_focus["batter"] == sel_batter]

    b_col1, b_col2, b_col3, b_col4 = st.columns(4)
    b_cards = [
        ("Runs", b_df["runs_batter"].sum(), ""),
        ("Balls", len(b_df), ""),
        ("SR", f"{b_df['runs_batter'].sum()/max(len(b_df),1)*100:.1f}", ""),
        ("6s / 4s", f"{b_df['is_six'].sum()} / {b_df['is_four'].sum()}", ""),
    ]
    for col, (lbl, val, sub) in zip([b_col1, b_col2, b_col3, b_col4], b_cards):
        col.markdown(metric_card(lbl, val, sub), unsafe_allow_html=True)

    # Ball-by-ball scoring
    b_df = b_df.copy()
    b_df["ball_num"] = range(1, len(b_df)+1)
    b_df["cum_runs"] = b_df["runs_batter"].cumsum()
    fig_b = px.line(b_df, x="ball_num", y="cum_runs",
                    title=f"{sel_batter} — Cumulative runs (all innings combined)",
                    template="plotly_dark", markers=True)
    fig_b.update_layout(xaxis_title="Ball faced", yaxis_title="Cumulative Runs",
                        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig_b, use_container_width=True)

    st.dataframe(
        batter_stats[["batter","runs","balls","sr","avg","fours","sixes"]].rename(columns={
            "batter": "Player", "runs": "Runs", "balls": "Balls",
            "sr": "SR", "avg": "Avg", "fours": "4s", "sixes": "6s"
        }).reset_index(drop=True),
        use_container_width=True, height=320
    )


# ════════════════════════════════════════════════════════════════════════════
# TAB 3 — BOWLING
# ════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown('<div class="section-header">Bowling Leaderboard</div>', unsafe_allow_html=True)

    # Legal deliveries only for economy
    legal = bowl_focus[(bowl_focus["is_wide"] == 0) & (bowl_focus["is_noball"] == 0)]
    bowler_stats = legal.groupby("bowler").agg(
        wickets=("is_wicket", "sum"),
        runs=("runs_total", "sum"),
        balls=("runs_total", "count"),
        matches=("match_id", "nunique"),
    ).reset_index()
    bowler_stats["overs"] = (bowler_stats["balls"] / 6).round(1)
    bowler_stats["economy"] = (bowler_stats["runs"] / bowler_stats["overs"]).round(2)
    bowler_stats["avg"] = (bowler_stats["runs"] / bowler_stats["wickets"].replace(0, 1)).round(1)
    bowler_stats["sr"] = (bowler_stats["balls"] / bowler_stats["wickets"].replace(0, 1)).round(1)
    bowler_stats = bowler_stats[bowler_stats["balls"] >= 12].sort_values("wickets", ascending=False)

    top_n_b = st.slider("Show top N bowlers", 5, 30, 15, key="bowl_slider")
    top_bowl = bowler_stats.head(top_n_b)

    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(top_bowl, x="wickets", y="bowler", orientation="h",
                     color="economy", color_continuous_scale="Reds_r",
                     title=f"Top {top_n_b} Wicket Takers (color = Economy, lower=better)",
                     template="plotly_dark", text="wickets")
        fig.update_traces(textposition="outside")
        fig.update_layout(yaxis=dict(autorange="reversed"), yaxis_title="",
                          plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig2 = px.scatter(bowler_stats[bowler_stats["balls"] >= 30],
                          x="economy", y="sr", size="wickets", color="wickets",
                          hover_name="bowler", color_continuous_scale="Reds",
                          title="Economy vs Strike Rate (bubble = wickets)",
                          template="plotly_dark")
        fig2.update_layout(xaxis_title="Economy", yaxis_title="Bowling SR (lower=better)",
                           plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig2, use_container_width=True)

    # Wicket types
    st.markdown('<div class="section-header">Dismissal Types</div>', unsafe_allow_html=True)
    dismissals = bowl_focus[bowl_focus["is_wicket"] == 1]["wicket_kind"].value_counts().reset_index()
    dismissals.columns = ["type", "count"]
    fig3 = px.pie(dismissals, names="type", values="count",
                  title="Dismissal Types", template="plotly_dark",
                  color_discrete_sequence=px.colors.qualitative.Pastel)
    fig3.update_layout(paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig3, use_container_width=True)

    # Phase bowling
    st.markdown('<div class="section-header">Phase-wise Bowling Economy</div>', unsafe_allow_html=True)
    phase_bowl = legal.groupby(["bowler", "phase"]).agg(
        runs=("runs_total", "sum"),
        balls=("runs_total", "count"),
        wickets=("is_wicket", "sum")
    ).reset_index()
    phase_bowl["economy"] = (phase_bowl["runs"] / (phase_bowl["balls"] / 6)).round(2)
    phase_bowl = phase_bowl[phase_bowl["balls"] >= 6]
    top_bowlers = phase_bowl.groupby("bowler")["wickets"].sum().nlargest(12).index
    phase_bowl_top = phase_bowl[phase_bowl["bowler"].isin(top_bowlers)]

    fig4 = px.bar(phase_bowl_top, x="bowler", y="economy", color="phase",
                  barmode="group",
                  color_discrete_map={"Powerplay": "#89b4fa", "Middle": "#a6e3a1", "Death": "#f38ba8"},
                  title="Economy by Phase — Top Bowlers", template="plotly_dark")
    fig4.update_layout(xaxis_title="", yaxis_title="Economy",
                       plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig4, use_container_width=True)

    # Bowler matchup heatmap
    st.markdown('<div class="section-header">Bowler vs Batter Matchup</div>', unsafe_allow_html=True)
    matchup = batting_df.groupby(["bowler", "batter"]).agg(
        runs=("runs_batter", "sum"),
        balls=("runs_batter", "count"),
        wickets=("is_wicket", "sum"),
    ).reset_index()
    matchup = matchup[matchup["balls"] >= 5]
    matchup["sr"] = (matchup["runs"] / matchup["balls"] * 100).round(1)

    top_bowlers_mu = matchup.groupby("bowler")["balls"].sum().nlargest(8).index
    top_batters_mu = matchup.groupby("batter")["balls"].sum().nlargest(8).index
    heatmap_data = matchup[
        matchup["bowler"].isin(top_bowlers_mu) &
        matchup["batter"].isin(top_batters_mu)
    ].pivot_table(index="bowler", columns="batter", values="sr", fill_value=0)

    fig5 = px.imshow(heatmap_data, color_continuous_scale="RdYlGn",
                     title="Batter SR against Bowler (green = batter dominates)",
                     template="plotly_dark", aspect="auto")
    fig5.update_layout(paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig5, use_container_width=True)

    st.dataframe(
        bowler_stats[["bowler","wickets","overs","runs","economy","avg","sr"]].rename(columns={
            "bowler":"Player","wickets":"Wkts","overs":"Overs","runs":"Runs",
            "economy":"Econ","avg":"Avg","sr":"SR"
        }).reset_index(drop=True),
        use_container_width=True, height=320
    )


# ════════════════════════════════════════════════════════════════════════════
# TAB 4 — MATCH ANALYSIS
# ════════════════════════════════════════════════════════════════════════════
with tab4:
    st.markdown('<div class="section-header">Match Analysis</div>', unsafe_allow_html=True)

    matches_list = df.drop_duplicates("match_id")[["match_id","date","team1","team2","winner","match_number"]].sort_values("date")
    matches_list["label"] = matches_list.apply(
        lambda r: f"Match {r['match_number']} | {r['team1']} vs {r['team2']} ({r['date'].strftime('%d %b %y') if pd.notna(r['date']) else ''})",
        axis=1
    )
    sel_match_label = st.selectbox("Select Match", matches_list["label"].tolist())
    sel_match_id = matches_list[matches_list["label"] == sel_match_label]["match_id"].values[0]

    m_df = df[df["match_id"] == sel_match_id]
    m_info = m_df.iloc[0]

    st.markdown(f"**Winner:** {m_info['winner']} &nbsp;&nbsp; **Venue:** {m_info['venue']}")

    innings_list = m_df["innings"].unique()
    for inn in sorted(innings_list):
        inn_df = m_df[m_df["innings"] == inn]
        team = inn_df.iloc[0]["batting_team"]
        total_runs = inn_df["runs_total"].sum()
        total_wkts = inn_df["is_wicket"].sum()
        st.markdown(f"#### Innings {inn}: {team} — {total_runs}/{total_wkts}")

    # Over-by-over run chart
    st.markdown('<div class="section-header">Over-by-Over Scoring</div>', unsafe_allow_html=True)
    over_runs = m_df.groupby(["innings", "batting_team", "over"]).agg(
        runs=("runs_total", "sum"),
        wickets=("is_wicket", "sum")
    ).reset_index()

    fig = go.Figure()
    colors_inn = ["#89b4fa", "#f38ba8"]
    for i, (inn_num, group) in enumerate(over_runs.groupby("innings")):
        team_name = group.iloc[0]["batting_team"]
        fig.add_trace(go.Bar(
            x=group["over"] + 1, y=group["runs"],
            name=team_name,
            marker_color=team_color(team_name),
            text=group.apply(lambda r: f"{int(r['runs'])}" + (" 🎯" * int(r['wickets'])), axis=1),
            textposition="outside"
        ))
    fig.update_layout(
        barmode="group", template="plotly_dark",
        title="Runs per Over (🎯 = wicket)",
        xaxis_title="Over", yaxis_title="Runs",
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
    )
    st.plotly_chart(fig, use_container_width=True)

    # Cumulative run comparison
    st.markdown('<div class="section-header">Run Progression</div>', unsafe_allow_html=True)
    cum_fig = go.Figure()
    for inn_num, group in m_df.groupby("innings"):
        team_name = group.iloc[0]["batting_team"]
        over_cum = group.groupby("over")["runs_total"].sum().cumsum().reset_index()
        over_cum.columns = ["over", "cumulative_runs"]
        cum_fig.add_trace(go.Scatter(
            x=over_cum["over"] + 1, y=over_cum["cumulative_runs"],
            mode="lines+markers", name=team_name,
            line=dict(color=team_color(team_name), width=2)
        ))
    cum_fig.update_layout(
        template="plotly_dark", title="Cumulative Run Progression",
        xaxis_title="Over", yaxis_title="Runs",
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
    )
    st.plotly_chart(cum_fig, use_container_width=True)

    # Match scorecard
    st.markdown('<div class="section-header">Match Scorecard</div>', unsafe_allow_html=True)
    for inn in sorted(innings_list):
        inn_df = m_df[(m_df["innings"] == inn) & (m_df["is_wide"] == 0)]
        team = inn_df.iloc[0]["batting_team"] if len(inn_df) > 0 else ""
        st.markdown(f"**{team} — Batting**")
        bat_sc = inn_df.groupby("batter").agg(
            runs=("runs_batter", "sum"),
            balls=("runs_batter", "count"),
            fours=("is_four", "sum"),
            sixes=("is_six", "sum"),
        ).reset_index()
        bat_sc["SR"] = (bat_sc["runs"] / bat_sc["balls"] * 100).round(1)
        bat_sc = bat_sc.sort_values("runs", ascending=False)
        st.dataframe(bat_sc.rename(columns={
            "batter": "Batter", "runs": "R", "balls": "B", "fours": "4s", "sixes": "6s"
        }).reset_index(drop=True), use_container_width=True, height=250)

        bowl_sc = inn_df.groupby("bowler").agg(
            runs=("runs_total", "sum"),
            balls=("runs_total", "count"),
            wickets=("is_wicket", "sum"),
        ).reset_index()
        bowl_sc["overs"] = (bowl_sc["balls"] / 6).round(1)
        bowl_sc["economy"] = (bowl_sc["runs"] / bowl_sc["overs"]).round(2)
        st.markdown(f"**{team} — Bowling (opposition)**")
        st.dataframe(bowl_sc[["bowler","overs","runs","wickets","economy"]].rename(columns={
            "bowler": "Bowler", "overs": "O", "runs": "R", "wickets": "W", "economy": "Econ"
        }).sort_values("W", ascending=False).reset_index(drop=True), use_container_width=True, height=220)


# ════════════════════════════════════════════════════════════════════════════
# TAB 5 — HEAD TO HEAD
# ════════════════════════════════════════════════════════════════════════════
with tab5:
    st.markdown('<div class="section-header">Head to Head</div>', unsafe_allow_html=True)

    all_teams = sorted(set(df["team1"].tolist() + df["team2"].tolist()))
    col_a, col_b = st.columns(2)
    with col_a:
        team_a = st.selectbox("Team A", all_teams, index=0)
    with col_b:
        remaining = [t for t in all_teams if t != team_a]
        team_b = st.selectbox("Team B", remaining, index=0)

    h2h = df[
        ((df["team1"] == team_a) & (df["team2"] == team_b)) |
        ((df["team1"] == team_b) & (df["team2"] == team_a))
    ]

    if h2h.empty:
        st.warning("No matches found between these two teams in the loaded data.")
    else:
        h2h_matches = h2h.drop_duplicates("match_id")
        wins_a = (h2h_matches["winner"] == team_a).sum()
        wins_b = (h2h_matches["winner"] == team_b).sum()
        no_result = h2h_matches[~h2h_matches["winner"].isin([team_a, team_b])].shape[0]
        total_h2h = h2h_matches.shape[0]

        c1, c2, c3, c4 = st.columns(4)
        c1.markdown(metric_card("Total Matches", total_h2h), unsafe_allow_html=True)
        c2.markdown(metric_card(f"{team_a} Wins", wins_a), unsafe_allow_html=True)
        c3.markdown(metric_card(f"{team_b} Wins", wins_b), unsafe_allow_html=True)
        c4.markdown(metric_card("No Result", no_result), unsafe_allow_html=True)

        # Win donut
        donut = go.Figure(go.Pie(
            labels=[team_a, team_b, "No Result"],
            values=[wins_a, wins_b, no_result],
            hole=0.55,
            marker_colors=[team_color(team_a), team_color(team_b), "#45475a"]
        ))
        donut.update_layout(template="plotly_dark", title="Win Distribution",
                            paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(donut, use_container_width=True)

        # Batting comparison in H2H
        st.markdown('<div class="section-header">Batting Comparison</div>', unsafe_allow_html=True)
        h2h_bat = h2h[(h2h["is_wide"] == 0)]
        for team in [team_a, team_b]:
            team_bat = h2h_bat[h2h_bat["batting_team"] == team]
            avg_rr = team_bat["runs_total"].sum() / max(team_bat["runs_total"].count() / 6, 1)
            st.markdown(f"**{team}** — Avg RR vs {team_b if team == team_a else team_a}: `{avg_rr:.2f}`")

        h2h_phase = h2h_bat.groupby(["batting_team", "phase"]).agg(
            runs=("runs_total", "sum"),
            balls=("runs_total", "count"),
        ).reset_index()
        h2h_phase["rr"] = (h2h_phase["runs"] / h2h_phase["balls"] * 6).round(2)

        fig_h2h = px.bar(
            h2h_phase[h2h_phase["batting_team"].isin([team_a, team_b])],
            x="phase", y="rr", color="batting_team",
            barmode="group",
            color_discrete_map={team_a: team_color(team_a), team_b: team_color(team_b)},
            title=f"Run Rate by Phase: {team_a} vs {team_b}",
            template="plotly_dark",
            category_orders={"phase": ["Powerplay", "Middle", "Death"]}
        )
        fig_h2h.update_layout(xaxis_title="Phase", yaxis_title="Run Rate",
                               plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_h2h, use_container_width=True)
