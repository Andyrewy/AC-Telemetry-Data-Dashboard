import streamlit as st
import pandas as pd
import altair as alt
import time
from ac_bridge import get_physics, get_graphics, get_static

# Helper function for timing
def format_time(ms):
    if ms <= 0: return "--:--.---"
    seconds = (ms / 1000) % 60
    minutes = (ms / (1000 * 60)) % 60
    return f"{int(minutes)}:{seconds:06.3f}"

# UI setup
st.set_page_config(page_title="Race Telemetry", layout="wide")
st.title("🏁 Professional Telemetry Database")

# THE SIDEBAR SELECTOR
with st.sidebar:
    st.header("Session History")
    lap_options = ["None"] # Default
    if 'lap_history' in st.session_state:
        lap_options = list(st.session_state.lap_history.keys())
    
    selected_lap = st.selectbox("Select Lap to Analyze", options=lap_options)
    
    if st.button("Clear All Data"):
        st.session_state.lap_history = {}
        st.rerun()

# Top Row Metrics (Live)
col1, col2, col3, col4, col5 = st.columns(5)
speed_metric = col1.empty()
dist_metric = col2.empty()
lap_count_metric = col3.empty()
live_time_metric = col4.empty()
last_time_metric = col5.empty()

st.divider()

# Static Graph Placeholders
st.subheader(f"Analyzing: {selected_lap}")
speed_ph = st.empty()
throttle_ph = st.empty()
brake_ph = st.empty()
gear_ph = st.empty()

#Initialize session state
if 'lap_history' not in st.session_state:
    st.session_state.lap_history = {}
if 'current_lap_data' not in st.session_state:
    st.session_state.current_lap_data = {"Distance": [], "Speed": [], "Throttle": [], "Brake": [], "Gear": []}
if 'current_lap_num' not in st.session_state:
    st.session_state.current_lap_num = -1

# Live loop
last_ui_update = time.time()

while True:
    phys = get_physics()
    gfx = get_graphics()
    stat = get_static()
    
    if phys and gfx and stat and stat.trackSPlineLength > 0:
        track_length = stat.trackSPlineLength
        current_distance = track_length * gfx.normalizedCarPosition 
        clean_speed = phys.speedKmh if phys.speedKmh > 5 else 0

        # Initialize Lap
        if st.session_state.current_lap_num == -1:
            st.session_state.current_lap_num = gfx.completedLaps

        # storage trigger
        if gfx.completedLaps > st.session_state.current_lap_num:
            buffer = st.session_state.current_lap_data
            if len(buffer["Distance"]) > 50: # Ensure valid lap
                lap_time_str = format_time(gfx.iLastTime)
                lap_label = f"Lap {gfx.completedLaps} ({lap_time_str})"
                
                # Save to permanent history
                st.session_state.lap_history[lap_label] = pd.DataFrame(buffer)
            
            # Reset Buffer for New Lap
            st.session_state.current_lap_data = {k: [] for k in buffer}
            st.session_state.current_lap_num = gfx.completedLaps
            st.rerun() # Refresh to update the dropdown list

        # Record only forward distance
        data = st.session_state.current_lap_data
        # Only record if we've moved forward at least 1 meter
        if not data["Distance"] or (current_distance - data["Distance"][-1]) >= 1.0:
            data["Distance"].append(current_distance)
            data["Speed"].append(clean_speed)
            data["Throttle"].append(phys.gas)
            data["Brake"].append(phys.brake)
            data["Gear"].append(phys.gear - 1)

        # Render Data
        if selected_lap != "None" and selected_lap in st.session_state.lap_history:
            df = st.session_state.lap_history[selected_lap]
            
            base = alt.Chart(df).encode(
                x=alt.X('Distance:Q', scale=alt.Scale(domain=[0, track_length]), title="Distance (m)")
            ).properties(height=180)

            speed_ph.altair_chart(base.mark_line(color="#1f77b4").encode(y=alt.Y('Speed:Q')), use_container_width=True)
            throttle_ph.altair_chart(base.mark_area(color="#2ca02c", opacity=0.4).encode(y=alt.Y('Throttle:Q')), use_container_width=True)
            brake_ph.altair_chart(base.mark_area(color="#d62728", opacity=0.4).encode(y=alt.Y('Brake:Q')), use_container_width=True)
            gear_ph.altair_chart(base.mark_line(color="#ff7f0e", interpolate="step-after").encode(y=alt.Y('Gear:Q')), use_container_width=True)

        # Live Metrics
        now = time.time()
        if now - last_ui_update >= 0.1:
            speed_metric.metric("Speed", f"{clean_speed:.1f}")
            dist_metric.metric("Progress", f"{current_distance:.0f}m")
            lap_count_metric.metric("Session Laps", str(gfx.completedLaps))
            live_time_metric.metric("Live", format_time(gfx.iCurrentTime))
            last_time_metric.metric("Last", format_time(gfx.iLastTime))
            last_ui_update = now

    time.sleep(0.01)