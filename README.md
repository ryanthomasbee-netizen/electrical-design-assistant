# ⚡ Electrical Design Assistant

[![tests](https://github.com/ryanthomasbee-netizen/electrical-design-assistant/actions/workflows/tests.yml/badge.svg)](https://github.com/ryanthomasbee-netizen/electrical-design-assistant/actions/workflows/tests.yml)
[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://kuwait-electrical-design.streamlit.app/)

A web app that does the first-pass electrical design of a small building.
You enter its loads (AC units, lighting, pumps, sockets) and get:

- **Maximum demand** after demand factors, overall power factor and current
- **Main breaker and transformer size**, with spare capacity
- **A breaker and cable for every circuit**, derated for hot ambient
  temperature and grouped cables, and checked for voltage drop
- Quick calculators for **load current** and **power factor correction**

Built with Python and Streamlit. Every calculation has tests checked against
worked examples done by hand.

> **Live demo:** https://kuwait-electrical-design.streamlit.app/

## Why I built it

Sizing a building's supply and cables is usually done by hand or in
spreadsheets that are easy to get wrong. In a hot climate like Kuwait's, with
50 °C summers, cables carry much less current than their catalogue rating,
and missing that leads to overheated cables. This app runs the standard
design steps in one place and shows which check (current or voltage drop)
decided each cable size.

## How the design works

1. **Maximum demand.** Each load's kW × demand factor. Real and reactive power
   are summed separately, then S = √(P² + Q²).
2. **Supply.** The next standard breaker and transformer above the maximum
   demand, plus spare capacity.
3. **Each circuit**, sized for its full load:
   - Design current **Ib**: `I = P / (√3 · V · PF)` (three-phase) or `P / (V · PF)`
   - Breaker **In**: the next standard rating with `In ≥ Ib`
   - Cable rating **Iz** = table rating × temperature factor × grouping factor,
     with `Iz ≥ In` so the breaker protects the cable
   - Voltage drop: `√3 · I · R` (three-phase) or `2 · I · R` (single-phase),
     where `R = ρ · L / A`, kept within the limit (default 3 %)
   - The smallest standard cable that passes both checks is chosen

## Run it on your computer

You need Python 3.10 or newer.

```bash
git clone https://github.com/ryanthomasbee-netizen/electrical-design-assistant.git
cd electrical-design-assistant
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt   # app + test tools
streamlit run app.py
```

## Run the tests

```bash
pytest
```

## Project structure

```
app.py                 Streamlit user interface (no calculations here)
eetoolkit/
    power.py           current, power triangle, PF correction
    loads.py           load schedule, maximum demand, supply sizing
    cables.py          resistance, voltage drop, derating, circuit sizing
    breakers.py        standard breaker selection
    design.py          the whole-building workflow
    data.py            reference tables (ratings, correction factors)
tests/                 pytest tests with hand-worked expected values
```

## Limitations

- Current ratings and correction factors are typical IEC 60364-5-52 values for
  PVC-insulated copper cable, installation method C. Aluminium ratings are
  approximated as 78 % of copper.
- Voltage drop uses conductor resistance only (reactance is ignored, which is
  reasonable for smaller cables).
- Demand factors are entered by the user. Real values come from the local code
  (in Kuwait, the MEW regulations).
- This is a learning and early-design tool, not a replacement for a design
  checked by a qualified engineer.

## Roadmap

- [x] v1: load schedule, maximum demand, breaker and cable sizing with derating
- [ ] v2: PF correction with cost savings and payback, phase balancing
- [ ] v3: PDF design report
- [ ] Short-circuit check for breaker breaking capacity
