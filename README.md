# MHD Log Analyzer

Personal tool for analyzing MHD pulls (boost, rail pressure, timing, WGDC, etc.).

## Run it

```bash
cd mhd_analyzer
pip install -r requirements.txt
streamlit run app.py
```

Then open the link it gives you and upload any MHD `.csv` log.

## What it does

- Detects the full-throttle pull automatically
- Shows boost vs target, rail pressure drop, timing pull per cylinder, and WGDC
- Flags issues the same way a tuner analyzer does
- Charts the important channels against RPM
