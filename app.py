"""Electrical Design Assistant - Streamlit web app.

Run locally with:   streamlit run app.py

This file only handles the screen: inputs and displaying results.
All calculations live in the eetoolkit package and are covered by tests.
"""
import pandas as pd
import streamlit as st

from eetoolkit.design import DesignSettings, design_building
from eetoolkit.loads import COLUMNS, loads_from_rows
from eetoolkit.power import capacitor_kvar, line_current

st.set_page_config(page_title="Electrical Design Assistant", page_icon="⚡", layout="wide")

st.title("⚡ Electrical Design Assistant")
st.caption(
    "Enter a building's loads to get its maximum demand, supply size, and a "
    "breaker and cable for every circuit, with derating for hot climates."
)

# ---- Sidebar: design settings -------------------------------------------------
with st.sidebar:
    st.header("Design settings")
    line_v = st.number_input("Three-phase voltage (V, line to line)", value=415, min_value=100)
    phase_v = st.number_input("Single-phase voltage (V)", value=240, min_value=100)
    ambient = st.slider("Ambient temperature (°C)", 10, 60, 50,
                        help="Kuwait summer design is often taken as 50 °C. "
                             "Hotter air means a cable can carry less current.")
    material = st.selectbox("Conductor", ["copper", "aluminium"])
    max_drop = st.number_input("Max voltage drop (%)", value=3.0, min_value=0.5, step=0.5)
    spare = st.slider("Spare capacity on main supply (%)", 0, 50, 20) / 100

settings = DesignSettings(line_voltage=line_v, phase_voltage=phase_v, ambient_c=ambient,
                          material=material, max_drop_pct=max_drop, spare=spare)

design_tab, calc_tab, about_tab = st.tabs(["Building design", "Quick calculators", "How it works"])

# ---- Tab 1: building design ---------------------------------------------------
SAMPLE_BUILDING = pd.DataFrame([
    ["Split AC units", 3.5, 8, 0.85, 1.0, 3, 25, 3],
    ["Central chiller", 45, 1, 0.85, 1.0, 3, 60, 1],
    ["Lighting", 6, 1, 0.95, 0.9, 3, 30, 3],
    ["Socket outlets", 2, 6, 0.9, 0.5, 1, 20, 3],
    ["Water heater", 3, 2, 1.0, 0.6, 1, 15, 1],
    ["Water pump", 7.5, 2, 0.82, 0.8, 3, 40, 1],
], columns=COLUMNS)


def show_design():
    st.subheader("1 · Load schedule")
    st.write("Edit the sample building or add your own rows. "
             "Each row is one circuit from the main panel.")
    table = st.data_editor(
        SAMPLE_BUILDING,
        num_rows="dynamic",
        hide_index=True,
        column_config={
            "Load": st.column_config.TextColumn(required=True),
            "kW per unit": st.column_config.NumberColumn(min_value=0.01, format="%.2f"),
            "Qty": st.column_config.NumberColumn(min_value=1, step=1, default=1),
            "PF": st.column_config.NumberColumn(min_value=0.1, max_value=1.0, step=0.01,
                                             default=0.9),
            "Demand factor": st.column_config.NumberColumn(
                min_value=0.1, max_value=1.0, step=0.05, default=1.0,
                help="Share of this load running at the building's peak (1 = all of it)."),
            "Phases": st.column_config.SelectboxColumn(options=[1, 3], required=True,
                                                   default=3),
            "Cable length (m)": st.column_config.NumberColumn(min_value=1, default=20),
            "Grouped circuits": st.column_config.NumberColumn(
                min_value=1, max_value=20, step=1, default=1,
                help="How many circuits run bunched together with this cable."),
        },
    )

    try:
        loads = loads_from_rows(table.to_dict("records"))
        if not loads:
            st.info("Add at least one load to see the design.")
            return
        result = design_building(loads, settings)
    except ValueError as err:
        st.error(f"Check your inputs: {err}")
        return

    st.subheader("2 · Building demand and supply")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Connected load", f"{result.connected_kw:.1f} kW")
    c2.metric("Maximum demand", f"{result.demand.kw:.1f} kW",
              help="Connected load after demand factors.")
    c3.metric("Apparent power", f"{result.demand.kva:.1f} kVA")
    c4.metric("Overall power factor", f"{result.demand.pf:.2f}")

    c5, c6, c7 = st.columns(3)
    c5.metric("Demand current", f"{result.demand.current_a:.1f} A")
    c6.metric("Main breaker", f"{result.supply.main_breaker_a} A",
              help=f"Includes {spare:.0%} spare capacity.")
    c7.metric("Transformer / supply", f"{result.supply.transformer_kva} kVA")

    if result.demand.pf < 0.9:
        st.warning(f"Overall power factor is {result.demand.pf:.2f}. Many utilities "
                   "expect 0.9 or better. See the PF correction calculator.")

    st.subheader("3 · Circuit breakers and cables")
    st.write(f"Cables derated for {ambient} °C and grouping. "
             f"Voltage drop limit {max_drop}%.")
    rows = []
    for c in result.circuits:
        rows.append({
            "Load": c.name,
            "Design current (A)": round(c.design_current_a, 1),
            "Breaker (A)": c.breaker_a,
            "Cable (mm²)": f"{c.cable_mm2:g}" if c.ok else "No fit",
            "Cable rating after derating (A)": c.cable_rating_a if c.ok else None,
            "Voltage drop (%)": round(c.voltage_drop_pct, 2) if c.ok else None,
            "Size set by": c.limited_by or "-",
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True)

    for name in result.problems:
        st.error(f"{name}: no standard cable up to 240 mm² passes. Shorten the run, "
                 "use parallel cables, or split the load.")

    st.caption("Ratings use typical IEC 60364-5-52 values for PVC copper cable. "
               "For learning and early design only: a real installation must follow "
               "the applicable standard and utility rules, checked by a qualified engineer.")


with design_tab:
    show_design()

# ---- Tab 2: quick calculators ---------------------------------------------------
with calc_tab:
    left, right = st.columns(2)

    with left:
        st.subheader("Load current")
        p = st.number_input("Power (kW)", value=50.0, min_value=0.1, key="ic_p")
        pf = st.number_input("Power factor", value=0.85, min_value=0.1, max_value=1.0, key="ic_pf")
        ph = st.radio("System", [3, 1], format_func=lambda x: f"{x}-phase", horizontal=True)
        v = line_v if ph == 3 else phase_v
        st.metric("Current", f"{line_current(p, v, pf, ph):.1f} A")
        st.latex(r"I = \frac{P}{\sqrt{3}\,V_L\,PF}" if ph == 3 else r"I = \frac{P}{V\,PF}")

    with right:
        st.subheader("Power factor correction")
        p2 = st.number_input("Real power (kW)", value=100.0, min_value=0.1, key="pf_p")
        pf_now = st.number_input("Present PF", value=0.75, min_value=0.1, max_value=1.0)
        pf_target = st.number_input("Target PF", value=0.95, min_value=0.1, max_value=1.0)
        st.metric("Capacitor bank needed", f"{capacitor_kvar(p2, pf_now, pf_target):.1f} kVAR")
        st.latex(r"Q_c = P\,(\tan\varphi_1 - \tan\varphi_2)")

# ---- Tab 3: explanation ------------------------------------------------------
with about_tab:
    st.markdown("""
**Step 1: Maximum demand.** Not everything in a building runs at once. Each load's
power is multiplied by a *demand factor*. Real (kW) and reactive (kVAR) power are
added separately, then combined: S = √(P² + Q²).

**Step 2: Supply.** The main breaker and transformer are the next standard sizes
above the maximum demand, plus spare capacity for future loads.

**Step 3: Each circuit.** Every circuit is sized for its full load (no demand factor):
1. Design current **Ib** from the load's power.
2. Breaker **In**: the next standard rating with In ≥ Ib.
3. Cable rating **Iz** = table rating × temperature factor × grouping factor.
   The cable must have Iz ≥ In so the breaker protects it.
4. Voltage drop at Ib must stay within the limit.

The smallest standard cable that passes both checks is chosen. "Size set by" shows
which check decided it.
""")
