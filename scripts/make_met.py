"""Build the GLM met driver for the Salton Sea from CIMIS Oasis (#136) hourly data.

Usage:
    python scripts/make_met.py data/forcing/Cleaned_CIMIS_Oasis_hourly_March1toSep3_2024.xlsx \
        sims/salton_sea/bcs/met_salton.csv

Output columns (GLM 3.3, lw_type = 'LW_IN', time_fmt 'YYYY-MM-DD hh:mm:ss', timezone = -8):
    time, ShortWave (W/m2), LongWave (W/m2, incoming), AirTemp (C), RelHum (%),
    WindSpeed (m/s, 2 m), Rain (m/day), Snow (m/day)

Decisions (all logged in sims/salton_sea/RUN_LOG.md):
  * CIMIS hours are hour-ENDING in PST (0100..2400). Each value is the mean (or total)
    over the previous hour. GLM applies a met row from its time stamp forward, so rows
    are stamped at the START of the averaging interval: Hour 0100 -> 00:00, 2400 -> 23:00.
  * Gaps <= 3 h are linearly interpolated (inside the record only). Trailing missing
    hours (2024-09-03 13:00 onward) are dropped, so the record ends 2024-09-03 12:00 PST.
  * Incoming longwave: Brutsaert (1975) clear-sky emissivity with a Crawford & Duchon
    (1999) cloud fraction from the daytime SW deficit (daily mean, applied to the whole day).
  * Wind is left at the 2 m station value; scale it with wind_factor in glm3.nml.
"""
import sys
import numpy as np
import pandas as pd

SIGMA = 5.67e-8
LAT, LON = 33.53, -116.16   # CIMIS Oasis #136: approximate, VERIFY from station metadata
TAU_CLEAR = 0.75            # clear-sky transmissivity for the cloud-fraction estimate
MAX_GAP_H = 3

COLS = {  # cleaned CIMIS file, inspected 2026-12-09
    "date": "time", "hour": "Hour (PST)",
    "sw": "Sol Rad (W/sq.m)", "t": "Air Temp (C)", "rh": "Rel Hum (%)",
    "u": "Wind Speed (m/s)", "p": "Precip (mm)",
}


def main(src, dst):
    df = pd.read_excel(src)
    hr = df[COLS["hour"]].astype(int) // 100                      # 1..24 (hour ending)
    t_start = pd.to_datetime(df[COLS["date"]]).dt.normalize() + pd.to_timedelta(hr - 1, unit="h")
    met = pd.DataFrame({k: df[COLS[k]].values for k in ["sw", "t", "rh", "u", "p"]},
                       index=t_start).sort_index()
    met = met[~met.index.duplicated()].asfreq("h")

    # report gaps before filling
    miss = met.isna().any(axis=1)
    runs = (miss != miss.shift()).cumsum()[miss]
    for _, g in runs.groupby(runs):
        print(f"gap: {g.index[0]}  {len(g)} h")

    met = met.interpolate(limit=MAX_GAP_H, limit_area="inside")
    last_ok = met.dropna().index.max()
    first_ok = met.dropna().index.min()
    met = met.loc[first_ok:last_ok]
    if met.isna().any().any():
        raise SystemExit("gaps longer than %d h remain inside the record" % MAX_GAP_H)

    # solar geometry at the middle of each hour, PST (standard meridian -120)
    mid = met.index + pd.Timedelta("30min")
    doy = mid.dayofyear.values
    B = 2 * np.pi * (doy - 81) / 364
    eot = 9.87 * np.sin(2 * B) - 7.53 * np.cos(B) - 1.5 * np.sin(B)           # minutes
    solar_t = mid.hour.values + mid.minute.values / 60 + (LON + 120) / 15 + eot / 60
    decl = np.deg2rad(23.44) * np.sin(2 * np.pi * (284 + doy) / 365)
    lat = np.deg2rad(LAT)
    cosz = (np.sin(lat) * np.sin(decl)
            + np.cos(lat) * np.cos(decl) * np.cos(np.deg2rad(15 * (solar_t - 12))))
    sw_clear = 1361 * TAU_CLEAR * np.clip(cosz, 0, None)

    # cloud fraction from daytime SW deficit (sun > ~10 deg), daily mean
    cf = pd.Series(np.where(cosz > 0.17, np.clip(1 - met.sw / sw_clear, 0, 1), np.nan),
                   index=met.index)
    cf_day = cf.groupby(met.index.date).transform("mean").ffill().bfill()

    Tk = met.t + 273.15
    e_hpa = 6.108 * np.exp(17.27 * met.t / (met.t + 237.3)) * met.rh / 100
    eps_clr = 1.24 * (e_hpa / Tk) ** (1 / 7)
    lw_in = (cf_day + (1 - cf_day) * eps_clr) * SIGMA * Tk ** 4

    out = pd.DataFrame({
        "time": met.index.strftime("%Y-%m-%d %H:%M:%S"),
        "ShortWave": met.sw.clip(lower=0).round(1).values,
        "LongWave": lw_in.round(1).values,
        "AirTemp": met.t.round(2).values,
        "RelHum": met.rh.clip(1, 100).round(1).values,
        "WindSpeed": met.u.clip(lower=0).round(2).values,
        "Rain": (met.p.clip(lower=0) / 1000 * 24).round(5).values,   # mm/h -> m/day
        "Snow": 0.0,
    })
    out.to_csv(dst, index=False)
    print(f"wrote {dst}: {out.time.iloc[0]} to {out.time.iloc[-1]}, {len(out)} rows")
    print("daily-mean cloud fraction: mean %.2f, days > 0.3: %d"
          % (cf_day.resample('D').first().mean(), (cf_day.resample('D').first() > 0.3).sum()))
    print(out.drop(columns="time").describe().round(2).to_string())
    return out


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
