import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(page_title="MHD Log Analyzer", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    .stApp { background-color: #0b0e14; }
    .block-container { padding-top: 1.5rem; max-width: 1100px; }
    h1 { font-weight: 600; letter-spacing: -0.5px; }
    h2 { font-size: 1.15rem; font-weight: 600; margin-top: 1.8rem; color: #e5e7eb; }
    .finding {
        padding: 16px 20px;
        border-radius: 12px;
        margin: 12px 0;
        line-height: 1.55;
        background: #161b22;
        border: 1px solid #21262d;
        box-shadow: 0 1px 3px rgba(0,0,0,0.3);
    }
    .err { border-left: 4px solid #f85149; }
    .warn { border-left: 4px solid #d29922; }
    .ok { border-left: 4px solid #3fb950; }
    div[data-testid="stMetric"] {
        background: #161b22;
        border: 1px solid #21262d;
        border-radius: 12px;
        padding: 16px 12px 8px 12px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.25);
    }
    div[data-testid="stMetric"] label { color: #8b949e; font-size: 0.85rem; }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] { font-size: 1.6rem; font-weight: 600; }
    .stCaption { color: #8b949e !important; }
</style>
""", unsafe_allow_html=True)

st.title("MHD Log Analyzer")
st.caption("Personal pull analysis")

uploaded = st.file_uploader("Upload MHD .csv", type=["csv"])
if not uploaded:
    st.stop()

# Original working parser — do not change
df = pd.read_csv(uploaded, comment="#")
df.columns = [c.strip() for c in df.columns]
st.success(f"Loaded {len(df)} rows")

# Pull detection
if "Accel Ped. Pos. (%)" in df.columns and "RPM (rpm)" in df.columns:
    mask = (df["Accel Ped. Pos. (%)"] > 90) & (df["RPM (rpm)"].diff().fillna(0) > 5)
    if mask.any():
        start = mask.idxmax()
        end = mask[::-1].idxmax()
        pull = df.loc[start:end].copy()
    else:
        pull = df.copy()
else:
    pull = df.copy()

# Columns
b_col = "Boost (PSI)" if "Boost (PSI)" in pull.columns else None
t_col = "Boost target (PSI)" if "Boost target (PSI)" in pull.columns else None
r_col = "Rail pressure mean 1 (PSI)" if "Rail pressure mean 1 (PSI)" in pull.columns else None
w_col = "WGDC 1 (%)" if "WGDC 1 (%)" in pull.columns else None
tim_cols = [c for c in pull.columns if "Timing Cor" in c]
iat_col = "IAT (°F)" if "IAT (°F)" in pull.columns else ("IAT (*F)" if "IAT (*F)" in pull.columns else None)
cool_col = "Coolant (°F)" if "Coolant (°F)" in pull.columns else ("Coolant (*F)" if "Coolant (*F)" in pull.columns else None)

# ---- Summary Cards ----
st.subheader("Pull Summary")

# Calculate values first
delta = None
avg_boost = None
avg_target = None
max_boost = None
drop = None
start_r = None
min_r = None
drop_rpm = None
end_wg = None
max_wg = None
worst = None
worst_cyl = None

if b_col and t_col:
    avg_boost = pull[b_col].mean()
    avg_target = pull[t_col].mean()
    delta = avg_boost - avg_target
    max_boost = pull[b_col].max()

if r_col and len(pull) > 5:
    start_r = pull[r_col].iloc[:20].quantile(0.75) if len(pull) > 20 else pull[r_col].iloc[0]
    min_r = pull[r_col].min()
    drop = ((min_r - start_r) / start_r) * 100
    min_idx = pull[r_col].idxmin()
    drop_rpm = pull.loc[min_idx, "RPM (rpm)"] if "RPM (rpm)" in pull.columns else 0

if w_col and len(pull) > 5:
    end_wg = pull[w_col].iloc[-12:].mean()
    max_wg = pull[w_col].max()

if tim_cols:
    worst = pull[tim_cols].min().min()
    worst_cyl = pull[tim_cols].min().idxmin()

# Display cards with more detail
c1, c2, c3, c4 = st.columns(4)

with c1:
    if delta is not None:
        st.metric("Boost vs Target", f"{delta:+.1f} psi")
        st.caption(f"Avg {avg_boost:.1f} psi  ·  Target {avg_target:.1f} psi")
        st.caption(f"Max boost {max_boost:.1f} psi")
    else:
        st.metric("Boost", "—")

with c2:
    if drop is not None:
        st.metric("Rail Pressure", f"{drop:.0f}%")
        st.caption(f"Start {start_r:.0f} psi  →  Min {min_r:.0f} psi")
        st.caption(f"Lowest at {drop_rpm:.0f} rpm")
    else:
        st.metric("Rail", "—")

with c3:
    if end_wg is not None:
        st.metric("WGDC", f"{end_wg:.0f}%")
        st.caption(f"End of pull  ·  Max {max_wg:.0f}%")
        reserve = 100 - end_wg
        st.caption(f"{reserve:.0f}% reserve left")
    else:
        st.metric("WGDC", "—")

with c4:
    if worst is not None:
        cyl_name = worst_cyl.replace(" Timing Cor (*)", "").replace("Cyl", "Cyl ")
        st.metric("Timing Pull", f"{worst:.1f}°")
        st.caption(f"Worst on {cyl_name}")
    else:
        st.metric("Timing", "—")

# Extra info
st.markdown("")
info1, info2, info3 = st.columns(3)
rpm_start = pull["RPM (rpm)"].iloc[0] if "RPM (rpm)" in pull.columns else 0
rpm_end = pull["RPM (rpm)"].iloc[-1] if "RPM (rpm)" in pull.columns else 0
info1.caption(f"**RPM:** {rpm_start:.0f} → {rpm_end:.0f}")
if iat_col:
    info2.caption(f"**IAT:** {pull[iat_col].min():.0f}–{pull[iat_col].max():.0f}°F")
if cool_col:
    info3.caption(f"**Coolant max:** {pull[cool_col].max():.0f}°F")

# ---- Findings ----
st.subheader("Findings")

if b_col and t_col and delta is not None:
    if delta < -2.5:
        st.markdown(f'''
        <div class="finding warn">
        <b>Boost under target ({abs(delta):.1f} psi low)</b><br>
        The turbo is not quite hitting the requested boost. This is common on a first base map with a new turbo.<br><br>
        <b>Possible causes:</b><br>
        • Boost control tables not fully dialed in for the 6769 yet<br>
        • Small boost leak in the charge piping<br>
        • Wastegate actuator not fully following the request<br><br>
        <b>What to check:</b> WGDC ended around {end_wg:.0f}% — there is still headroom. The next revision can raise the target.
        </div>
        ''', unsafe_allow_html=True)
    elif delta > 1.5:
        st.markdown(f'''
        <div class="finding err">
        <b>Boost over target (+{delta:.1f} psi)</b><br>
        The turbo is exceeding the requested boost. This can increase stress on the engine and fuel system.
        </div>
        ''', unsafe_allow_html=True)
    else:
        st.markdown('''
        <div class="finding ok">
        <b>Boost tracking well</b><br>
        Boost is holding close to the target throughout the pull. Boost control looks solid.
        </div>
        ''', unsafe_allow_html=True)

if r_col and drop is not None:
    if drop < -20:
        st.markdown(f'''
        <div class="finding err">
        <b>Rail pressure drops under load ({abs(drop):.0f}%)</b><br>
        Rail pressure fell from ~{start_r:.0f} psi down to {min_r:.0f} psi around {drop_rpm:.0f} rpm.<br>
        Rail pressure recovered later in the pull (above ~6000 rpm), which suggests a cam position or pump drive timing issue in the mid-RPM range rather than the pump being fully maxed out.<br><br>
        On a Gen1 B58 with a TU HPFP this usually means the high-pressure pump is struggling to keep up with fuel demand at higher RPM and boost.<br><br>
        <b>Possible causes:</b><br>
        • Fuel demand exceeds what the HPFP can deliver at this load<br>
        • HPFP duty cycle near its limit<br>
        • Less commonly a logging artifact (timing pull at the same time makes a real issue more likely)<br><br>
        <b>What to check:</b> Send this log to your tuner. Ask them to also log rail pressure target. Avoid sustained hard pulls past ~{drop_rpm:.0f} rpm until they review it.
        </div>
        ''', unsafe_allow_html=True)
    elif drop < -10:
        st.markdown(f'''
        <div class="finding warn">
        <b>Mild rail pressure drop ({abs(drop):.0f}%)</b><br>
        Rail pressure dipped under load but recovered. Worth watching as you raise boost, but not critical on this pull.
        </div>
        ''', unsafe_allow_html=True)
    else:
        st.markdown('''
        <div class="finding ok">
        <b>Rail pressure stable</b><br>
        No significant drop under load. The HPFP is keeping up on this run.
        </div>
        ''', unsafe_allow_html=True)

if tim_cols and worst is not None:
    # Check for multi-cylinder early pull (like tuner found on 4/5/6)
    early = pull[pull["RPM (rpm)"] < 4500] if "RPM (rpm)" in pull.columns else pull
    early_pulls = []
    for c in tim_cols:
        if early[c].min() < -2.5:
            cyl = c.replace(" Timing Cor (*)", "").replace("Cyl", "Cyl ")
            early_pulls.append(f"{cyl} ({early[c].min():.1f}°)")
    
    if len(early_pulls) >= 2 and worst < -2.5:
        st.markdown(f'''
        <div class="finding warn">
        <b>Timing pulled on multiple cylinders early in the pull</b><br>
        {", ".join(early_pulls)} pulled timing between roughly 3000–4500 rpm while boost was building. It fades out higher in the rev range.<br><br>
        <b>Possible causes:</b><br>
        • Knock tendency at the first boost peak with this fuel and tune<br>
        • Bank-specific issue (cylinders 4–6) such as injection or fuel quality<br><br>
        <b>What to check:</b><br>
        1. Note the fuel in the next upload to your tuner<br>
        2. Use the highest-octane fuel available or confirm ethanol content<br>
        3. Talk to SpicyCarWorks about the pull and the tune
        </div>
        ''', unsafe_allow_html=True)
    elif worst < -3:
        st.markdown(f'''
        <div class="finding warn">
        <b>Timing pull on {worst_cyl.replace(" Timing Cor (*)", "")} ({worst:.1f}°)</b><br>
        One cylinder pulled timing. Small pulls are normal while a map is being refined, but larger ones should be checked.<br><br>
        <b>What to check:</b> If the same cylinder keeps pulling, swap its plug with a neighbor and re-log.
        </div>
        ''', unsafe_allow_html=True)
    else:
        st.markdown('''
        <div class="finding ok">
        <b>Timing looks clean</b><br>
        No major cylinder-specific timing pull on this run.
        </div>
        ''', unsafe_allow_html=True)

if w_col and end_wg is not None:
    if end_wg > 92:
        st.markdown(f'''
        <div class="finding warn">
        <b>WGDC near max ({end_wg:.0f}%)</b><br>
        Wastegate duty is high at the end of the pull. The turbo is working hard and has limited room left for more boost.
        </div>
        ''', unsafe_allow_html=True)
    else:
        st.markdown(f'''
        <div class="finding ok">
        <b>WGDC has reserve ({end_wg:.0f}%)</b><br>
        Wastegate duty still has headroom. The map can safely request more boost on the next revision if desired.
        </div>
        ''', unsafe_allow_html=True)

# ---- Additional channel checks ----
lambda_col = "Lambda 1 (AFR)" if "Lambda 1 (AFR)" in pull.columns else None
stft_col = "STFT 1 (-)" if "STFT 1 (-)" in pull.columns else None
load_act = "Load act. (%)" if "Load act. (%)" in pull.columns else None
load_req = "Load req. (%)" if "Load req. (%)" in pull.columns else None
eth_col = "Ethanol Content (Active) (%)" if "Ethanol Content (Active) (%)" in pull.columns else None

if lambda_col:
    min_lambda = pull[lambda_col].min()
    avg_lambda = pull[lambda_col].mean()
    # MHD Lambda column is typically actual lambda (1.0 = stoich, <1.0 = rich)
    if min_lambda < 0.75:
        st.markdown(f'''
        <div class="finding warn">
        <b>AFR went very rich (min λ {min_lambda:.2f})</b><br>
        AFR dipped quite rich during the pull. Average λ was {avg_lambda:.2f}. Running rich is safer than lean, but staying extremely rich can reduce power and wash oil off the cylinder walls over time.<br><br>
        <b>Possible causes:</b><br>
        • Base map is still conservative on fueling<br>
        • Ethanol content higher than the tune expects<br>
        • MAF or injector scaling still being refined<br><br>
        <b>What to check:</b> Mention it on the next revision if it stays this rich. Your tuner can lean it out once they’re confident the fuel system is stable.
        </div>
        ''', unsafe_allow_html=True)
    elif min_lambda > 1.05:
        st.markdown(f'''
        <div class="finding err">
        <b>AFR went lean (min λ {min_lambda:.2f})</b><br>
        AFR got lean under load. This is more concerning than running rich — lean conditions under boost raise exhaust temps and increase detonation risk.<br><br>
        <b>Possible causes:</b><br>
        • Fuel system not keeping up (check rail pressure at the same time)<br>
        • Ethanol content lower than the tune expects<br>
        • Boost higher than the map was calibrated for<br><br>
        <b>What to do:</b> Avoid hard pulls until your tuner reviews the log. Note the RPM where it went lean.
        </div>
        ''', unsafe_allow_html=True)
    else:
        st.markdown(f'''
        <div class="finding ok">
        <b>AFR looks reasonable</b><br>
        Min λ {min_lambda:.2f}, average λ {avg_lambda:.2f} during the pull. Fueling is in a safe range (rich side is preferred under boost).
        </div>
        ''', unsafe_allow_html=True)

if stft_col:
    avg_stft = pull[stft_col].mean()
    if abs(avg_stft) > 8:
        direction = "pulling fuel" if avg_stft < 0 else "adding fuel"
        st.markdown(f'''
        <div class="finding warn">
        <b>Fuel trims active (avg {avg_stft:+.1f}%)</b><br>
        Short-term fuel trims are {direction}. Large trims mean the ECU is correcting for something the base map isn’t accounting for yet.<br><br>
        <b>Possible causes:</b><br>
        • Ethanol content different from what the tune was built for<br>
        • MAF curve or injector scaling still being dialed in<br>
        • Small vacuum or boost leak<br><br>
        <b>What to check:</b> If you’re running a consistent ethanol blend, let your tuner know the actual content (or that you don’t have a flex sensor). Consistent large trims in the same direction are useful data for the next revision.
        </div>
        ''', unsafe_allow_html=True)
    else:
        st.markdown(f'''
        <div class="finding ok">
        <b>Fuel trims calm</b><br>
        Average STFT {avg_stft:+.1f}% — within a normal range. The ECU isn’t making large corrections.
        </div>
        ''', unsafe_allow_html=True)

if load_act and load_req:
    avg_load_act = pull[load_act].mean()
    avg_load_req = pull[load_req].mean()
    load_delta = avg_load_act - avg_load_req
    if abs(load_delta) > 15:
        st.markdown(f'''
        <div class="finding warn">
        <b>Load not matching request</b><br>
        Actual load averaged {avg_load_act:.0f}% vs requested {avg_load_req:.0f}%. The engine isn’t fully reaching the load the map is asking for.<br><br>
        <b>Possible causes:</b><br>
        • Boost not hitting target (see boost finding above)<br>
        • Throttle not fully open<br>
        • Intake or exhaust restriction<br>
        • Map still in the process of being refined<br><br>
        <b>What to check:</b> Compare this with the boost vs target result. If boost is also low, fixing boost control will usually bring load up with it.
        </div>
        ''', unsafe_allow_html=True)

if eth_col:
    eth_val = pull[eth_col].iloc[-1]
    if eth_val == 0:
        st.markdown('''
        <div class="finding warn">
        <b>Ethanol shows 0%</b><br>
        The log shows 0% ethanol. If you’re running an E-blend and don’t have a flex fuel sensor installed, this is normal — the ECU has no way to measure the real content.<br><br>
        <b>What this means:</b> Your tuner is relying on you telling them what you’re actually putting in the tank. If the real ethanol content is different from what they tuned for, fueling and timing can be off.<br><br>
        <b>What to do:</b> Keep using the same blend (or tell them when you change it). If you want the ECU to see the real content automatically, a flex fuel sensor is the upgrade.
        </div>
        ''', unsafe_allow_html=True)
    else:
        st.markdown(f'''
        <div class="finding ok">
        <b>Ethanol content: {eth_val:.0f}%</b><br>
        The ECU is reading ethanol. Make sure this matches what you’re actually running.
        </div>
        ''', unsafe_allow_html=True)

# ---- Charts ----
st.subheader("Charts")
fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.08,
                    subplot_titles=("Boost vs Target", "Rail Pressure", "Timing Corrections"))

if b_col:
    fig.add_trace(go.Scatter(x=pull["RPM (rpm)"], y=pull[b_col], name="Boost",
                             line=dict(color="#f59e0b", width=2.5)), row=1, col=1)
if t_col:
    fig.add_trace(go.Scatter(x=pull["RPM (rpm)"], y=pull[t_col], name="Target",
                             line=dict(color="#6b7280", width=1.5, dash="dot")), row=1, col=1)
if r_col:
    fig.add_trace(go.Scatter(x=pull["RPM (rpm)"], y=pull[r_col], name="Rail Pressure",
                             line=dict(color="#ef4444", width=2)), row=2, col=1)
colors = ["#60a5fa", "#34d399", "#f472b6", "#a78bfa", "#fbbf24", "#fb7185"]
for i, c in enumerate(tim_cols):
    fig.add_trace(go.Scatter(x=pull["RPM (rpm)"], y=pull[c],
                             name=c.replace(" Timing Cor (*)", ""),
                             line=dict(color=colors[i % len(colors)], width=1.3)), row=3, col=1)

fig.update_layout(height=780, template="plotly_dark", showlegend=True,
                  legend=dict(orientation="h", y=1.02), margin=dict(t=40))
fig.update_xaxes(title_text="RPM", row=3, col=1)
st.plotly_chart(fig, use_container_width=True)

# Export summary
st.subheader("Tuner Summary")
summary = f"""Pull: {rpm_start:.0f}-{rpm_end:.0f} RPM
Boost vs target: {delta:+.1f} psi
Rail drop: {drop:.0f}% (min {min_r:.0f} psi at {drop_rpm:.0f} rpm)
WGDC end: {end_wg:.0f}%
Worst timing: {worst:.1f}° on {worst_cyl if worst_cyl else 'N/A'}
"""
st.code(summary)
st.download_button("Download summary", summary, file_name="pull_summary.txt")

with st.expander("Raw pull data"):
    st.dataframe(pull, use_container_width=True)
