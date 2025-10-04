"""
Consulta dados diários às 13:00 (hora local America/Cuiaba) para Poconé - MT
Período: 2010-01 a 2025-08
- Busca dados horários em blocos anuais (para evitar payload excessivo)
- Converte para fuso America/Cuiaba e filtra somente 13:00 locais
- Salva em CSV

Credenciais via ambiente:
- MM_USERNAME
- MM_PASSWORD
"""

import os
import sys
from datetime import datetime, timedelta, timezone
from typing import List, Tuple

import requests
import pandas as pd

BASE_URL = "https://api.meteomatics.com"
OPTIONALS = "model=mix"

# Poconé - MT
POCONE_LAT = -16.258
POCONE_LON = -56.626
POCONE_LOCATION = f"{POCONE_LAT},{POCONE_LON}"

# Período
START = datetime(2010, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
END = datetime(2025, 8, 31, 23, 0, 0, tzinfo=timezone.utc)
STEP = "PT1H"  # horário

# Parâmetros compatíveis com model=mix
PARAMETERS = [
    "t_2m:C",
    "relative_humidity_2m:p",
    "wind_speed_10m:ms",
    "wind_dir_10m:d",
    "dew_point_2m:C",
    "precip_1h:mm",
]

OUTPUT_CSV = "pocone_daily_13h_2010_2025.csv"
LOCAL_TZ = "America/Cuiaba"


def require_credentials() -> Tuple[str, str]:
    user = os.getenv("MM_USERNAME")
    pwd = os.getenv("MM_PASSWORD")
    if not user or not pwd:
        print("✖ Defina MM_USERNAME e MM_PASSWORD no ambiente.", file=sys.stderr)
        sys.exit(1)
    return user, pwd


def iso(dt: datetime) -> str:
    # garante ISO8601 com Z
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def year_chunks(start: datetime, end: datetime) -> List[Tuple[datetime, datetime]]:
    chunks: List[Tuple[datetime, datetime]] = []
    cur = datetime(start.year, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    if start > cur:
        cur = start
    while cur <= end:
        year_end = datetime(cur.year, 12, 31, 23, 0, 0, tzinfo=timezone.utc)
        if year_end > end:
            year_end = end
        chunks.append((cur, year_end))
        cur = datetime(cur.year + 1, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    return chunks


def fetch_range(user: str, pwd: str, start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
    params_str = ",".join(PARAMETERS)
    range_dt = f"{iso(start_dt)}--{iso(end_dt)}:{STEP}"
    url = f"{BASE_URL}/{range_dt}/{params_str}/{POCONE_LOCATION}/json?{OPTIONALS}"
    resp = requests.get(url, auth=(user, pwd), timeout=180)
    if resp.status_code != 200:
        raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:500]}")
    data = resp.json()
    # converter para DataFrame
    series_map = {}
    for item in data.get("data", []):
        param = item.get("parameter")
        coords = item.get("coordinates", [])
        if not coords:
            continue
        dates_list = coords[0].get("dates", [])
        if not dates_list:
            continue
        idx = pd.to_datetime([d.get("date") for d in dates_list], utc=True)
        vals = [d.get("value") for d in dates_list]
        series_map[param] = pd.Series(vals, index=idx)
    if not series_map:
        return pd.DataFrame()
    df = pd.DataFrame(series_map).sort_index()
    return df


def filter_local_13h(df_utc: pd.DataFrame) -> pd.DataFrame:
    if df_utc.empty:
        return df_utc
    # converte para timezone local e filtra 13:00
    df_local = df_utc.copy()
    df_local.index = df_local.index.tz_convert(LOCAL_TZ)
    df_13 = df_local[df_local.index.hour == 13]
    # remover tz para salvar
    df_13.index = df_13.index.tz_convert(None)
    return df_13


def main():
    user, pwd = require_credentials()

    frames: List[pd.DataFrame] = []
    for s, e in year_chunks(START, END):
        try:
            df_chunk = fetch_range(user, pwd, s, e)
        except Exception as ex:
            print(f"Falha no bloco {iso(s)} a {iso(e)}: {ex}", file=sys.stderr)
            continue
        frames.append(df_chunk)
        print(f"Bloco coletado: {s.year} ({len(df_chunk)} linhas)")

    if not frames:
        print("Sem dados retornados.")
        return

    df_all = pd.concat(frames, axis=0).sort_index()
    df_13 = filter_local_13h(df_all)

    if df_13.empty:
        print("Sem dados às 13:00 locais.")
        return

    df_13.to_csv(OUTPUT_CSV, index_label="date")
    print(f"CSV salvo: {OUTPUT_CSV} | linhas: {len(df_13)}")


if __name__ == "__main__":
    main()
