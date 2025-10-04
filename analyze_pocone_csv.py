"""
Analisa o CSV de médias mensais e gera gráficos.

Uso:
  python analyze_pocone_csv.py [caminho_csv]

Padrão:
  caminho_csv = pocone_monthly_means_2010_2025.csv

Saídas:
  - pocone_monthly_series_from_csv.png
  - pocone_corr_from_csv.png
  - pocone_trend_mm12_from_csv.png
  - pocone_yearly_means_2010_2025.csv
"""

import sys
import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


def load_csv(csv_path: str) -> pd.DataFrame:
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Arquivo não encontrado: {csv_path}")
    df = pd.read_csv(csv_path)
    if "date" not in df.columns:
        raise ValueError("CSV deve conter a coluna 'date'.")
    df["date"] = pd.to_datetime(df["date"], errors="coerce", utc=True)
    df = df.set_index("date").sort_index()
    # Converte colunas numéricas
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def save_yearly_means(df: pd.DataFrame, out_csv: str) -> pd.DataFrame:
    if df.empty:
        return df
    yearly = df.resample("YS").mean()
    # remove timezone para salvar limpo
    yearly.index = yearly.index.tz_convert(None)
    yearly.to_csv(out_csv, index_label="date")
    return yearly


def plot_time_series(df: pd.DataFrame, title_suffix: str, outfile: str):
    if df.empty:
        print("Sem dados para plote de séries.")
        return
    plt.style.use("seaborn-v0_8")
    ncols = 1
    nrows = min(4, len(df.columns)) or 1
    fig, axes = plt.subplots(nrows=nrows, ncols=ncols, figsize=(12, 10), sharex=True)
    if nrows == 1:
        axes = [axes]
    for ax, col in zip(axes, df.columns):
        ax.plot(df.index, df[col], label=col)
        ax.set_ylabel(col)
        ax.grid(True, alpha=0.3)
        ax.legend(loc="upper right")
    axes[-1].set_xlabel("Data")
    fig.suptitle(f"Séries Mensais {title_suffix}")
    fig.tight_layout()
    fig.savefig(outfile, dpi=150)
    print(f"Figura salva: {outfile}")


def plot_corr(df: pd.DataFrame, outfile: str):
    if df.empty:
        print("Sem dados para plote de correlação.")
        return
    corr = df.corr(numeric_only=True)
    plt.figure(figsize=(8, 6))
    sns.heatmap(corr, annot=True, cmap="coolwarm", fmt=".2f", square=True)
    plt.title("Correlação entre variáveis (médias mensais)")
    plt.tight_layout()
    plt.savefig(outfile, dpi=150)
    print(f"Figura salva: {outfile}")


def plot_trend_mm12(df: pd.DataFrame, outfile: str):
    if df.empty:
        print("Sem dados para plote de tendência.")
        return
    mm12 = df.rolling(window=12, min_periods=6).mean()
    plt.figure(figsize=(12, 6))
    for col in mm12.columns:
        plt.plot(mm12.index, mm12[col], label=f"{col} (mm12)")
    plt.title("Tendência (Média Móvel 12 meses)")
    plt.xlabel("Data")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(outfile, dpi=150)
    print(f"Figura salva: {outfile}")

# ===== Novos gráficos para médias anuais =====

def plot_time_series_yearly(df_yearly: pd.DataFrame, outfile: str):
    """Plota séries temporais das médias anuais."""
    if df_yearly.empty:
        print("Sem dados anuais para plote de séries.")
        return
    plt.style.use("seaborn-v0_8")
    nrows = min(4, len(df_yearly.columns)) or 1
    fig, axes = plt.subplots(nrows=nrows, ncols=1, figsize=(12, 8), sharex=True)
    if nrows == 1:
        axes = [axes]
    for ax, col in zip(axes, df_yearly.columns):
        ax.plot(df_yearly.index, df_yearly[col], marker='o', label=col)
        ax.set_ylabel(col)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper right')
    axes[-1].set_xlabel('Ano')
    fig.suptitle('Médias Anuais (Poconé-MT)')
    fig.tight_layout()
    fig.savefig(outfile, dpi=150)
    print(f"Figura salva: {outfile}")


def plot_corr_yearly(df_yearly: pd.DataFrame, outfile: str):
    """Plota matriz de correlação baseada em médias anuais."""
    if df_yearly.empty:
        print("Sem dados anuais para plote de correlação.")
        return
    corr = df_yearly.corr(numeric_only=True)
    plt.figure(figsize=(8, 6))
    sns.heatmap(corr, annot=True, cmap='coolwarm', fmt='.2f', square=True)
    plt.title('Correlação entre variáveis (médias anuais)')
    plt.tight_layout()
    plt.savefig(outfile, dpi=150)
    print(f"Figura salva: {outfile}")


def plot_trend_mm3_yearly(df_yearly: pd.DataFrame, outfile: str):
    """Plota tendência das médias anuais usando média móvel de 3 anos."""
    if df_yearly.empty:
        print("Sem dados anuais para plote de tendência.")
        return
    mm3 = df_yearly.rolling(window=3, min_periods=2).mean()
    plt.figure(figsize=(12, 6))
    for col in mm3.columns:
        plt.plot(mm3.index, mm3[col], marker='o', label=f"{col} (mm3)")
    plt.title('Tendência (Média Móvel 3 anos) - Poconé-MT')
    plt.xlabel('Ano')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(outfile, dpi=150)
    print(f"Figura salva: {outfile}")


def main():
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "pocone_daily_13h_2010_2025.csv"
    print(f"Lendo CSV: {csv_path}")
    df = load_csv(csv_path)

    print("Resumo do DataFrame:")
    print(df.describe().T)

    yearly_csv = "pocone_yearly_means_2010_2025.csv"
    yearly = save_yearly_means(df, yearly_csv)
    if not yearly.empty:
        print(f"Médias anuais salvas em: {yearly_csv}")
        # Gráficos anuais
        plot_time_series_yearly(yearly, "pocone_yearly_series_from_csv.png")
        plot_corr_yearly(yearly, "pocone_yearly_corr_from_csv.png")
        plot_trend_mm3_yearly(yearly, "pocone_yearly_trend_mm3_from_csv.png")

    # Plotes mensais (dados originais)
    plot_time_series(df, "(Poconé-MT)", "pocone_monthly_series_from_csv.png")
    plot_corr(df, "pocone_corr_from_csv.png")
    plot_trend_mm12(df, "pocone_trend_mm12_from_csv.png")


if __name__ == "__main__":
    main()
