import streamlit as st
import pandas as pd

st.set_page_config(page_title="World Cup 2026 Predictor", page_icon="🏆", layout="wide")

# ---------------------------------------------------------
# 1. INITIALIZE DATABASE (In-Memory for Demo, can be linked to a CSV/DB)
# ---------------------------------------------------------
if "players" not in st.session_state:
    st.session_state.players = [f"Player {i}" for i in range(1, 16)]

# Generate the 104 matches for 2026
if "matches" not in st.session_state:
    group_stages = []
    for letter in "ABCDEFGHIJKL":
        for g_num in range(1, 7):
            group_stages.append(f"Group {letter}")
            
    stages = group_stages + ["Round of 32"]*16 + ["Round of 16"]*8 + ["Quarter-Final"]*4 + ["Semi-Final"]*2 + ["Third Place"]*1 + ["Final"]*1
    
    matches_df = pd.DataFrame({
        "Match ID": range(1, 105),
        "Stage": stages,
        "Home Team": [f"Team {i*2-1}" if i <= 72 else f"Winner M{i-32}" for i in range(1, 105)],
        "Away Team": [f"Team {i*2}" if i <= 72 else f"Winner M{i-31}" for i in range(1, 105)],
        "Actual Home": [None] * 104,
        "Actual Away": [None] * 104
    })
    st.session_state.matches = matches_df

# Generate predictions matrix: Rows = Matches, Columns = Player_Home, Player_Away
if "predictions" not in st.session_state:
    preds = {}
    for p in st.session_state.players:
        preds[f"{p}_Home"] = [None] * 104
        preds[f"{p}_Away"] = [None] * 104
    st.session_state.predictions = pd.DataFrame(preds)

# Point Rules
if "rules" not in st.session_state:
    st.session_state.rules = {
        "Group Stage": {"exact": 3, "diff": 2, "winner": 1},
        "Round of 32": {"exact": 4, "diff": 3, "winner": 2},
        "Round of 16": {"exact": 5, "diff": 4, "winner": 2},
        "Quarter-Final": {"exact": 6, "diff": 4, "winner": 3},
        "Semi-Final": {"exact": 8, "diff": 5, "winner": 4},
        "Third Place": {"exact": 8, "diff": 5, "winner": 4},
        "Final": {"exact": 10, "diff": 6, "winner": 5},
    }

# ---------------------------------------------------------
# 2. SCORING MATH ENGINE
# ---------------------------------------------------------
def calculate_points(act_h, act_a, pred_h, pred_a, stage):
    if pd.isna(act_h) or pd.isna(act_a) or pd.isna(pred_h) or pd.isna(pred_a):
        return 0
    
    # Normalize Group stage names
    rule_stage = "Group Stage" if "Group" in stage else stage
    rule = st.session_state.rules.get(rule_stage, {"exact": 0, "diff": 0, "winner": 0})
    
    # 1. Exact Match
    if act_h == pred_h and act_a == pred_a:
        return rule["exact"]
    # 2. Goal Difference Match
    if (act_h - act_a) == (pred_h - pred_a):
        return rule["diff"]
    # 3. Correct Winner (Tendency)
    if (act_h > act_a and pred_h > pred_a) or (act_h < act_a and pred_h < pred_a) or (act_h == act_a and pred_h == pred_a):
        return rule["winner"]
    
    return 0

# ---------------------------------------------------------
# 3. WEB INTERFACE LAYOUT
# ---------------------------------------------------------
st.title("🏆 FIFA World Cup 2026™ Predictor App")

menu = ["Leaderboard", "Enter Predictions", "Admin (Actual Scores)", "Point Settings"]
choice = st.sidebar.radio("Navigate Application", menu)

# --- CONFIG / SETTINGS TAB ---
if choice == "Point Settings":
    st.header("⚙️ Configure Point Multipliers per Round")
    st.write("Adjust how much weight deep knockout matches hold compared to the Group Stage.")
    
    for stage, values in st.session_state.rules.items():
        st.subheader(stage)
        col1, col2, col3 = st.columns(3)
        with col1:
            st.session_state.rules[stage]["exact"] = st.number_input(f"Exact Score ({stage})", value=values["exact"], key=f"ex_{stage}")
        with col2:
            st.session_state.rules[stage]["diff"] = st.number_input(f"Goal Difference ({stage})", value=values["diff"], key=f"df_{stage}")
        with col3:
            st.session_state.rules[stage]["winner"] = st.number_input(f"Winner / Tendency ({stage})", value=values["winner"], key=f"wn_{stage}")

# --- ADMIN PANEL ---
elif choice == "Admin (Actual Scores)":
    st.header("🎛️ Admin: Input Live Match Results")
    st.write("Enter the official final scores below to dynamically update everyone's points.")
    
    m_id = st.selectbox("Select Match to Update", st.session_state.matches["Match ID"])
    row = st.session_state.matches[st.session_state.matches["Match ID"] == m_id].iloc[0]
    
    st.write(f"**Current Context:** {row['Stage']} | {row['Home Team']} vs {row['Away Team']}")
    
    col1, col2 = st.columns(2)
    with col1:
        act_h = st.number_input(f"Actual Goals: {row['Home Team']}", min_value=0, step=1, value=int(row['Actual Home']) if pd.notna(row['Actual Home']) else 0)
    with col2:
        act_a = st.number_input(f"Actual Goals: {row['Away Team']}", min_value=0, step=1, value=int(row['Actual Away']) if pd.notna(row['Actual Away']) else 0)
        
    if st.button("Save Official Score"):
        st.session_state.matches.loc[st.session_state.matches["Match ID"] == m_id, "Actual Home"] = act_h
        st.session_state.matches.loc[st.session_state.matches["Match ID"] == m_id, "Actual Away"] = act_a
        st.success("Leaderboard updated completely!")

# --- USER PREDICTIONS PANEL ---
elif choice == "Enter Predictions":
    st.header("✍️ Submit Your Score Predictions")
    
    active_user = st.selectbox("Who is predicting right now?", st.session_state.players)
    filter_stage = st.selectbox("Filter by Tournament Round", ["All"] + list(st.session_state.rules.keys()))
    
    df_m = st.session_state.matches
    if filter_stage != "All":
        if filter_stage == "Group Stage":
            df_m = df_m[df_m["Stage"].str.contains("Group")]
        else:
            df_m = df_m[df_m["Stage"] == filter_stage]
            
    st.write("Enter your predicted full-time regular scorelines below:")
    
    for idx, row in df_m.iterrows():
        m_num = row["Match ID"]
        col_lbl, col_h, col_a = st.columns([2, 1, 1])
        
        with col_lbl:
            st.write(f"**M{m_num} ({row['Stage']})** \n {row['Home Team']} vs {row['Away Team']}")
        with col_h:
            cur_h = st.session_state.predictions.at[idx, f"{active_user}_Home"]
            val_h = st.number_input(f"Home Score", min_value=0, step=1, value=int(cur_h) if pd.notna(cur_h) else 0, key=f"h_{active_user}_{m_num}")
            st.session_state.predictions.at[idx, f"{active_user}_Home"] = val_h
        with col_a:
            cur_a = st.session_state.predictions.at[idx, f"{active_user}_Away"]
            val_a = st.number_input(f"Away Score", min_value=0, step=1, value=int(cur_a) if pd.notna(cur_a) else 0, key=f"a_{active_user}_{m_num}")
            st.session_state.predictions.at[idx, f"{active_user}_Away"] = val_a
        st.divider()

# --- LIVE LEADERBOARD ---
elif choice == "Leaderboard":
    st.header("📊 Live Group Leaderboard standings")
    
    # Calculate totals for every single player dynamically
    standings = []
    
    for player in st.session_state.players:
        total_pts = 0
        for idx, row in st.session_state.matches.iterrows():
            act_h = row["Actual Home"]
            act_a = row["Actual Away"]
            pred_h = st.session_state.predictions.at[idx, f"{player}_Home"]
            pred_a = st.session_state.predictions.at[idx, f"{player}_Away"]
            
            total_pts += calculate_points(act_h, act_a, pred_h, pred_a, row["Stage"])
            
        standings.append({"Player": player, "Total Points": total_pts})
        
    leaderboard_df = pd.DataFrame(standings).sort_values(by="Total Points", ascending=False).reset_index(drop=True)
    leaderboard_df.index += 1
    leaderboard_df.index.name = "Rank"
    
    st.table(leaderboard_df)
    
    # Show clean overview layout of match logs below table
    st.subheader("📋 Match Logs & Registered Scores")
    st.dataframe(st.session_state.matches, use_container_width=True, hide_index=True)