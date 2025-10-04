"""
Script para testar a API da Meteomatics
Obtém dados meteorológicos em tempo real para Cuiabá, MT
"""

import requests
from datetime import datetime
import json
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Configurações da API
BASE_URL = "https://api.meteomatics.com"

# Credenciais (você precisará substituir com suas credenciais)
USERNAME = "audero_eduardo"  # Substitua com seu usuário da Meteomatics
PASSWORD = "deZ19KNMSlroM7UYy09w"    # Substitua com sua senha da Meteomatics

# Parâmetros da requisição
# Cuiabá, MT - Brasil
LATITUDE = -15.6014
LONGITUDE = -56.0979
LOCATION = f"{LATITUDE},{LONGITUDE}"

# Data/hora - "now" para tempo atual
DATETIME = "now"

# Parâmetros meteorológicos que queremos obter
PARAMETERS = [
    "t_2m:C",                    # Temperatura a 2m em Celsius
    "relative_humidity_2m:p",    # Umidade relativa em %
    "precip_1h:mm",              # Precipitação na última hora em mm
    "wind_speed_10m:ms",         # Velocidade do vento a 10m em m/s
    "wind_dir_10m:d",            # Direção do vento em graus
    "wind_gusts_10m_1h:ms",      # Rajadas de vento
    "weather_symbol_1h:idx",     # Símbolo do tempo
    # "pressure_msl:hPa",        # Pressão ao nível do mar - NÃO disponível no modelo mix
    "dew_point_2m:C",            # Ponto de orvalho
    "sunshine_duration_1h:min",  # Duração de sol na última hora
]

# Juntar parâmetros com vírgula
PARAMS_STR = ",".join(PARAMETERS)

# Formato de resposta
FORMAT = "json"

# Opcionais
OPTIONALS = "model=mix"

# Construir URL completa
url = f"{BASE_URL}/{DATETIME}/{PARAMS_STR}/{LOCATION}/{FORMAT}?{OPTIONALS}"

print("=" * 70)
print("TESTE DA API METEOMATICS")
print("=" * 70)
print(f"\nCidade: Cuiabá, MT")
print(f"Coordenadas: {LATITUDE}, {LONGITUDE}")
print(f"Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
print("\n" + "=" * 70)
print("URL DA REQUISIÇÃO:")
print("=" * 70)
print(f"\n{url}\n")
print("=" * 70)
print("ESTRUTURA DA URL:")
print("=" * 70)
print(f"Base: {BASE_URL}")
print(f"DateTime: {DATETIME}")
print(f"Parâmetros: {PARAMS_STR}")
print(f"Localização: {LOCATION}")
print(f"Formato: {FORMAT}")
print(f"Opcionais: {OPTIONALS}")
print("\n" + "=" * 70)

# Fazer a requisição
try:
    print("Fazendo requisição à API...")
    response = requests.get(
        url,
        auth=(USERNAME, PASSWORD),
        timeout=30
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        print("\n" + "=" * 70)
        print("RESPOSTA DA API (JSON):")
        print("=" * 70)
        data = response.json()
        print(json.dumps(data, indent=2, ensure_ascii=False))
        
        # Extrair e mostrar dados de forma mais legível
        print("\n" + "=" * 70)
        print("DADOS METEOROLÓGICOS DE CUIABÁ:")
        print("=" * 70)
        
        if "data" in data:
            for param_data in data["data"]:
                param_name = param_data.get("parameter", "Desconhecido")
                coordinates = param_data.get("coordinates", [{}])[0]
                dates = coordinates.get("dates", [{}])[0]
                value = dates.get("value")
                
                # Traduzir nomes dos parâmetros
                param_translations = {
                    "t_2m:C": "Temperatura (°C)",
                    "relative_humidity_2m:p": "Umidade Relativa (%)",
                    "precip_1h:mm": "Precipitação 1h (mm)",
                    "wind_speed_10m:ms": "Velocidade do Vento (m/s)",
                    "wind_dir_10m:d": "Direção do Vento (°)",
                    "wind_gusts_10m_1h:ms": "Rajadas de Vento (m/s)",
                    "weather_symbol_1h:idx": "Símbolo do Tempo",
                    "dew_point_2m:C": "Ponto de Orvalho (°C)",
                    "sunshine_duration_1h:min": "Duração de Sol (min)",
                }
                
                translated_name = param_translations.get(param_name, param_name)
                print(f"{translated_name}: {value}")
        
        print("=" * 70)
        
    elif response.status_code == 401:
        print("\n❌ ERRO DE AUTENTICAÇÃO!")
        print("Verifique suas credenciais (USERNAME e PASSWORD)")
        print("Você precisa criar uma conta em: https://www.meteomatics.com/")
        
    else:
        print(f"\n❌ ERRO: {response.status_code}")
        print(f"Mensagem: {response.text}")
        
except requests.exceptions.RequestException as e:
    print(f"\n❌ ERRO NA REQUISIÇÃO: {e}")
    
except Exception as e:
    print(f"\n❌ ERRO INESPERADO: {e}")

# ===== Utilitários para séries temporais (Pandas) =====

def build_range_datetime(start_iso: str, end_iso: str, interval: str) -> str:
    """Monta o validdatetime no formato start--end:interval (ex.: P1D para diário)."""
    return f"{start_iso}--{end_iso}:{interval}"


def fetch_timeseries_json(base_url: str, range_datetime: str, parameters: list, location: str, optionals: str, auth_tuple: tuple):
    """Faz a requisição de série temporal e retorna o JSON da API Meteomatics."""
    params_str = ",".join(parameters)
    url = f"{base_url}/{range_datetime}/{params_str}/{location}/json?{optionals}"
    resp = requests.get(url, auth=auth_tuple, timeout=60)
    return url, resp


def response_to_dataframe(resp_json: dict) -> pd.DataFrame:
    """Converte a resposta JSON da Meteomatics em um DataFrame (índice datetime, colunas = parâmetros)."""
    data_items = resp_json.get("data", [])
    series_map = {}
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
    """Agrega a série temporal para médias mensais (início do mês como índice)."""
    if df.empty:
        return df
    # Reamostragem mensal (MS = Month Start)
    return df.resample('MS').mean()

# ===== Consulta temporal: Poconé - MT (2010-01 a 2025-08) =====
try:
    print("\n" + "=" * 70)
    print("CONSULTA: Poconé - MT | Médias mensais (2010-01 a 2025-08)")
    print("=" * 70)

    POCONE_LAT = -16.258
    POCONE_LON = -56.626
    POCONE_LOCATION = f"{POCONE_LAT},{POCONE_LON}"

    START_ISO = "2010-01-01T00:00:00Z"
    END_ISO = "2025-08-31T00:00:00Z"
    INTERVAL = "P1D"  # diário para reduzir volume e permitir média mensal estável

    TS_PARAMETERS = [
        "t_2m:C",
        "relative_humidity_2m:p",
        "wind_speed_10m:ms",
        "dew_point_2m:C",
        # Adicione mais se necessário, evitando parâmetros não suportados pelo model=mix
    ]

    range_dt = build_range_datetime(START_ISO, END_ISO, INTERVAL)
    ts_url, ts_resp = fetch_timeseries_json(
        BASE_URL,
        range_dt,
        TS_PARAMETERS,
        POCONE_LOCATION,
        OPTIONALS,
        (USERNAME, PASSWORD),
    )

    print(f"URL (série temporal):\n{ts_url}\n")
    print(f"Status Code: {ts_resp.status_code}")

    if ts_resp.status_code == 200:
        ts_json = ts_resp.json()
        df_daily = response_to_dataframe(ts_json)
        if df_daily.empty:
            print("Nenhum dado retornado para a série temporal.")
        else:
            df_monthly = monthly_means(df_daily)
            df_monthly_local = df_monthly.copy()
            df_monthly_local.index = df_monthly_local.index.tz_convert(None)

            print("Exemplo (5 primeiras linhas - médias mensais):")
            print(df_monthly_local.head())

            out_csv = "pocone_monthly_means_2010_2025.csv"
            df_monthly_local.to_csv(out_csv, index_label="date")
            print(f"\nArquivo salvo: {out_csv}")

            # ====== Visualizações ======
            plt.style.use('seaborn-v0_8')

            # 1) Séries temporais em subplots
            nrows = max(1, min(4, len(df_monthly_local.columns)))
            fig, axes = plt.subplots(nrows=nrows, ncols=1, figsize=(12, 10), sharex=True)
            if nrows == 1:
                axes = [axes]
            for ax, col in zip(axes, df_monthly_local.columns):
                ax.plot(df_monthly_local.index, df_monthly_local[col], label=col)
                ax.set_ylabel(col)
                ax.grid(True, alpha=0.3)
                ax.legend(loc='upper right')
            axes[-1].set_xlabel('Data')
            fig.suptitle('Poconé-MT | Médias Mensais (2010-01 a 2025-08)')
            fig.tight_layout()
            fig.savefig('pocone_monthly_series.png', dpi=150)
            print("Figura salva: pocone_monthly_series.png")

            # 2) Matriz de correlação
            corr = df_monthly_local.corr(numeric_only=True)
            plt.figure(figsize=(8, 6))
            sns.heatmap(corr, annot=True, cmap='coolwarm', fmt='.2f', square=True)
            plt.title('Correlação entre variáveis (médias mensais)')
            plt.tight_layout()
            plt.savefig('pocone_monthly_corr.png', dpi=150)
            print("Figura salva: pocone_monthly_corr.png")

            # 3) Tendência (média móvel 12 meses)
            mm12 = df_monthly_local.rolling(window=12, min_periods=6).mean()
            plt.figure(figsize=(12, 6))
            for col in mm12.columns:
                plt.plot(mm12.index, mm12[col], label=f"{col} (mm12)")
            plt.title('Tendência (Média Móvel 12 meses) - Poconé-MT')
            plt.xlabel('Data')
            plt.legend()
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            plt.savefig('pocone_monthly_trend_mm12.png', dpi=150)
            print("Figura salva: pocone_monthly_trend_mm12.png")
    else:
        print(f"\n❌ ERRO: {ts_resp.status_code}")
        print(f"Mensagem: {ts_resp.text}")

except requests.exceptions.RequestException as e:
    print(f"\n❌ ERRO NA REQUISIÇÃO (Poconé): {e}")
except Exception as e:
    print(f"\n❌ ERRO INESPERADO (Poconé): {e}")

# ===== Consulta diária às 13:00 locais (Poconé - MT | 2010-01 a 2025-08) =====
try:
    print("\n" + "=" * 70)
    print("CONSULTA: Poconé - MT | Diária às 13:00 (2010-01 a 2025-08)")
    print("=" * 70)

    POCONE_LAT = -16.258
    POCONE_LON = -56.626
    POCONE_LOCATION = f"{POCONE_LAT},{POCONE_LON}"

    # Parâmetros a coletar às 13h locais (compatíveis com model=mix)
    P13_PARAMETERS = [
        "t_2m:C",
        "relative_humidity_2m:p",
        "wind_speed_10m:ms",
        "wind_dir_10m:d",
        "dew_point_2m:C",
        "precip_1h:mm",
        "wind_gusts_10m_1h:ms",
        "weather_symbol_1h:idx",
        "sunshine_duration_1h:min",
    ]

    # Período completo em blocos anuais (requisições mais leves)
    from datetime import timezone
    START_Y = 2010
    END_Y = 2025
    OUT_CSV_13H = 'pocone_daily_13h_2010_2025.csv'

    def iso(dt):
        return dt.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

    # Acumular dados horários de todos os anos
    frames = []
    for year in range(START_Y, END_Y + 1):
        s = datetime(year, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
        e = datetime(year, 12, 31, 23, 0, 0, tzinfo=timezone.utc)
        if year == END_Y:
            # limitar até agosto de 2025
            e = datetime(2025, 8, 31, 23, 0, 0, tzinfo=timezone.utc)
        range_dt = f"{iso(s)}--{iso(e)}:PT1H"
        params_str = ",".join(P13_PARAMETERS)
        optionals_tz = OPTIONALS + "&tz=America/Cuiaba"
        url = f"{BASE_URL}/{range_dt}/{params_str}/{POCONE_LOCATION}/json?{optionals_tz}"
        print(f"Coletando {year}: {url}")
        resp = requests.get(url, auth=(USERNAME, PASSWORD), timeout=180)
        print(f"Status Code {year}: {resp.status_code}")
        if resp.status_code != 200:
            print(f"Aviso: falha ao coletar {year}: {resp.text[:300]}")
            continue
        js = resp.json()
        df_chunk = response_to_dataframe(js)
        frames.append(df_chunk)

    if frames:
        df_hourly_all = pd.concat(frames, axis=0).sort_index()
        # Converter para horário local e filtrar 13:00
        df_local = df_hourly_all.copy()
        df_local.index = df_local.index.tz_convert('America/Cuiaba')
        df_13 = df_local[df_local.index.hour == 13]
        # Remover timezone para salvar limpo
        df_13.index = df_13.index.tz_convert(None)
        # Salvar CSV
        df_13.to_csv(OUT_CSV_13H, index_label='date')
        print(f"CSV salvo: {OUT_CSV_13H} | linhas: {len(df_13)}")
    else:
        print("Nenhum dado horário retornado.")

except requests.exceptions.RequestException as e:
    print(f"\n❌ ERRO NA REQUISIÇÃO (13h): {e}")
except Exception as e:
    print(f"\n❌ ERRO INESPERADO (13h): {e}")

print("\n" + "=" * 70)
print("NOTAS:")
print("=" * 70)
print("1. Você precisa de credenciais válidas da Meteomatics")
print("2. Crie uma conta em: https://www.meteomatics.com/")
print("3. Substitua USERNAME e PASSWORD no script")
print("4. A API pode ter limite de requisições dependendo do seu plano")
print("=" * 70)
