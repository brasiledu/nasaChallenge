"""
Consulta de séries temporais (2010-01 a 2025-08) para Poconé - MT
- Baixa dados diários via Meteomatics Weather API
- Agrega para médias mensais com pandas
- Salva CSV e gera gráficos

Requer variáveis de ambiente:
- MM_USERNAME
- MM_PASSWORD

Execute:
  python timeseries_pocone_monthly.py
"""

import os
import sys
import json
from datetime import datetime

import requests
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

BASE_URL = "https://api.meteomatics.com"
OPTIONALS = "model=mix"

# Local: Poconé - MT
POCONE_LAT = -16.258
POCONE_LON = -56.626
POCONE_LOCATION = f"{POCONE_LAT},{POCONE_LON}"

# Jan/2010 até Ago/2025 (intervalo diário)
START_ISO = "2010-01-01T00:00:00Z"
END_ISO = "2025-08-31T00:00:00Z"
INTERVAL = "P1D"

# Parâmetros (compatíveis com model=mix)
TS_PARAMETERS = [
    "t_2m:C",
    "relative_humidity_2m:p",
    "wind_speed_10m:ms",
    "dew_point_2m:C",
]


def require_credentials() -> tuple[str, str]:
    user = os.getenv("MM_USERNAME")
    pwd = os.getenv("MM_PASSWORD")
    if not user or not pwd:
        print(
            "✖ Credenciais ausentes. Defina MM_USERNAME e MM_PASSWORD no ambiente.",
            file=sys.stderr,
        )
        sys.exit(1)
    return user, pwd


def build_range_datetime(start_iso: str, end_iso: str, interval: str) -> str:
    return f"{start_iso}--{end_iso}:{interval}"


def fetch_timeseries_json(base_url: str, range_datetime: str, parameters: list, location: str, optionals: str, auth_tuple: tuple):
    params_str = ",".join(parameters)
    url = f"{base_url}/{range_datetime}/{params_str}/{location}/json?{optionals}"
    resp = requests.get(url, auth=auth_tuple, timeout=120)
    return url, resp


def response_to_dataframe(resp_json: dict) -> pd.DataFrame:
    data_items = resp_json.get("data", [])
    series_map: dict[str, pd.Series] = {}
    for item in data_items:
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


def monthly_means(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    return df.resample("MS").mean()


def plot_outputs(df_monthly_local: pd.DataFrame):
    if df_monthly_local.empty:
        print("Nenhum dado para plotagem.")
        return

    plt.style.use("seaborn-v0_8")

    # 1) Séries temporais em subplots
    ncols = 1
    nrows = min(4, len(df_monthly_local.columns)) or 1
    fig, axes = plt.subplots(nrows=nrows, ncols=ncols, figsize=(12, 10), sharex=True)
    if nrows == 1:
        axes = [axes]
    for ax, col in zip(axes, df_monthly_local.columns):
        ax.plot(df_monthly_local.index, df_monthly_local[col], label=col)
        ax.set_ylabel(col)
        ax.grid(True, alpha=0.3)
        ax.legend(loc="upper right")
    axes[-1].set_xlabel("Data")
    fig.suptitle("Poconé-MT | Médias Mensais (2010-01 a 2025-08)")
    fig.tight_layout()
    fig.savefig("pocone_monthly_series.png", dpi=150)
    print("Figura salva: pocone_monthly_series.png")

    # 2) Matriz de correlação
    corr = df_monthly_local.corr(numeric_only=True)
    plt.figure(figsize=(8, 6))
    sns.heatmap(corr, annot=True, cmap="coolwarm", fmt=".2f", square=True)
    plt.title("Correlação entre variáveis (médias mensais)")
    plt.tight_layout()
    plt.savefig("pocone_monthly_corr.png", dpi=150)
    print("Figura salva: pocone_monthly_corr.png")

    # 3) Tendência (média móvel 12 meses)
    mm12 = df_monthly_local.rolling(window=12, min_periods=6).mean()
    plt.figure(figsize=(12, 6))
    for col in mm12.columns:
        plt.plot(mm12.index, mm12[col], label=f"{col} (mm12)")
    plt.title("Tendência (Média Móvel 12 meses) - Poconé-MT")
    plt.xlabel("Data")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("pocone_monthly_trend_mm12.png", dpi=150)
    print("Figura salva: pocone_monthly_trend_mm12.png")


def main():
    username, password = require_credentials()

    print("=" * 70)
    print("CONSULTA: Poconé - MT | Médias mensais (2010-01 a 2025-08)")
    print("=" * 70)

    range_dt = build_range_datetime(START_ISO, END_ISO, INTERVAL)
    ts_url, ts_resp = fetch_timeseries_json(
        BASE_URL,
        range_dt,
        TS_PARAMETERS,
        POCONE_LOCATION,
        OPTIONALS,
        (username, password),
    )

    print(f"URL (série temporal):\n{ts_url}\n")
    print(f"Status Code: {ts_resp.status_code}")

    if ts_resp.status_code == 200:
        ts_json = ts_resp.json()
        df_daily = response_to_dataframe(ts_json)
        if df_daily.empty:
            print("Nenhum dado retornado para a série temporal.")
            return

        df_monthly = monthly_means(df_daily)
        df_monthly_local = df_monthly.copy()
        # remover timezone para salvar limpo
        df_monthly_local.index = df_monthly_local.index.tz_convert(None)

        print("Exemplo (5 primeiras linhas - médias mensais):")
        print(df_monthly_local.head())

        out_csv = "pocone_monthly_means_2010_2025.csv"
        df_monthly_local.to_csv(out_csv, index_label="date")
        print(f"Arquivo salvo: {out_csv}")

        plot_outputs(df_monthly_local)
        return

    elif ts_resp.status_code == 401:
        print("\n❌ ERRO DE AUTENTICAÇÃO!")
        print("Verifique MM_USERNAME e MM_PASSWORD no ambiente.")
    else:
        try:
            print(f"\n❌ ERRO: {ts_resp.status_code}")
            print(f"Mensagem: {ts_resp.text}")
        except Exception:
            print(f"\n❌ ERRO: {ts_resp.status_code}")


if __name__ == "__main__":
    main()
