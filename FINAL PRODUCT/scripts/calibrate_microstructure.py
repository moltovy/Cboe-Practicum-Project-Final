import sys
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE_DIR))

from src import config


def load_options():
    df = pd.read_csv(config.IBIT_OPTIONS_FILE, parse_dates=["Date", "Expiry Date"], low_memory=False)
    if config.EXCLUDE_WEEKLIES and "Weekly_Monthly" in df.columns:
        df = df[(df["Weekly_Monthly"].isna()) | (df["Weekly_Monthly"].str.lower() != "weekly")]
    df["Bid"] = pd.to_numeric(df["Bid"], errors="coerce")
    df["Ask"] = pd.to_numeric(df["Ask"], errors="coerce")
    df["Strike"] = pd.to_numeric(df["Strike"], errors="coerce")
    df["Mid"] = pd.to_numeric(df.get("Midpoint", (df["Bid"] + df["Ask"]) / 2.0), errors="coerce")
    df["SpreadPct"] = (df["Ask"] - df["Bid"]) / df["Mid"]
    df = df.dropna(subset=["Bid", "Ask", "Mid", "Strike", "DTE"])
    if config.START_DATE:
        df = df[df["Date"] >= pd.to_datetime(config.START_DATE)]
    if config.END_DATE:
        df = df[df["Date"] <= pd.to_datetime(config.END_DATE)]
    return df


def load_spot():
    spot = pd.read_csv(config.IBIT_SPOT_FILE, parse_dates=["Date"])
    spot = spot.rename(columns={"Date": "date", "Close": "spot"})
    spot = spot[["date", "spot"]].dropna()
    return spot.set_index("date")["spot"]


def load_dvol():
    dvol = pd.read_csv(config.DVOL_FILE, parse_dates=["date"])
    dvol = dvol.rename(columns={"close": "dvol", "Close": "dvol"})
    if dvol["dvol"].max() > 2:
        dvol["dvol"] = dvol["dvol"] / 100.0
    return dvol.set_index("date")["dvol"]


def main():
    opts = load_options()
    spot = load_spot()
    dvol = load_dvol()

    opts["spot"] = opts["Date"].map(spot)
    opts["mny"] = opts["Strike"] / opts["spot"]
    opts = opts.dropna(subset=["mny"])
    opts = opts[(opts["DTE"] >= config.MIN_DTE) & (opts["DTE"] <= config.MAX_DTE)]

    # Attach DVOL buckets
    opts["dvol_val"] = opts["Date"].map(dvol)
    opts = opts.dropna(subset=["dvol_val"])

    def bucket(d):
        if d < 0.50:
            return "low"
        elif d < 0.70:
            return "mid"
        else:
            return "high"

    opts["bucket"] = opts["dvol_val"].apply(bucket)

    results = []
    for b in ["low", "mid", "high"]:
        sub = opts[opts["bucket"] == b]
        if sub.empty:
            continue
        atm_mask = (sub["mny"] >= 0.98) & (sub["mny"] <= 1.02)
        put90 = (sub["mny"] >= 0.88) & (sub["mny"] <= 0.92) & (sub["C_P"].str.lower().str.contains("put"))
        atm_iv = sub.loc[atm_mask, "IV"].mean()
        put90_iv = sub.loc[put90, "IV"].mean()
        skew = put90_iv - atm_iv if pd.notna(atm_iv) and pd.notna(put90_iv) else pd.NA
        spread_atm = sub.loc[atm_mask, "SpreadPct"].median()
        spread_otm = sub.loc[put90, "SpreadPct"].median()
        results.append({"bucket": b, "atm_iv": atm_iv, "put90_iv": put90_iv, "skew_put_90": skew, "spread_atm": spread_atm, "spread_otm": spread_otm, "samples": len(sub)})

    out = pd.DataFrame(results)
    out.to_csv(config.VALIDATION_RESULTS_DIR / "microstructure_calibration.csv", index=False)
    print(out)


if __name__ == "__main__":
    main()
