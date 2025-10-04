# NASA Space Apps 2024 — Pantanal (Poconé/MT)

Integração Meteomatics (clima) + NASA Earthdata CMR/ASF (Sentinel‑1) + Visualizadores Web para estudo de fogo (2020), desmatamento e mineração no Pantanal de Poconé‑MT.


## Sumário
- Visão geral do projeto
- Estrutura do repositório
- Configuração do ambiente
- Meteomatics — séries históricas (2010–2025)
- NASA CMR/ASF — buscas Sentinel‑1 (2019–2025)
- Visualizadores Web
- Dados gerados
- Próximos passos
- Créditos e licenças


## Visão geral
- Coleta climática (2010–2025) com Meteomatics para Poconé‑MT
- Busca de granules Sentinel‑1 (GRD/RTC) via CMR/ASF na BBox: `-57.30,-16.85,-56.00,-16.00`
- Análises e gráficos de clima; comparação antes/depois do fogo de 2020
- Visualizador Web das imagens (índice JSON + navegação por ano/mês; modo comparação)
- A partir de agora: política de 1 imagem representativa por mês (2020–2025), priorizando o tile `T039-082798-IW1`


## Estrutura do repositório
```
nasaChallenge/
├── cmr_pantanal_queries.py       # Consultas CMR/ASF (fogo, desmatamento, mineração)
├── cmr_viewer.html               # Painel simples para CSVs + previews
├── sentinel_viewer.html          # Visualizador Web interativo (índice JSON)
├── collect_sentinel_images.py    # Coleta previews e gera sentinel_browse/sentinel_index.json
├── collect_sentinel_test.py      # Amostra de coleta rápida
├── test_meteomatics_api.py       # Integração Meteomatics (exemplos + séries)
├── timeseries_pocone_monthly.py  # Séries mensais Meteorológicas (standalone)
├── timeseries_pocone_daily_13h.py# Séries diárias 13h locais (standalone)
├── analyze_pocone_csv.py         # Análise/plot a partir de CSVs
├── README_METEOMATICS.md         # Guia específico Meteomatics
├── README_SENTINEL_VIEWER.md     # Guia do visualizador Sentinel‑1
├── cmr_results/                  # Saídas CSV das buscas CMR/ASF
├── cmr_browse/                   # Previews baixados (PNG) e comparações
├── csv/                          # Saídas Meteomatics (CSV)
└── images/                       # Gráficos gerados
```


## Configuração do ambiente
1) Python 3.10+
2) Crie venv e instale dependências
```bash
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -U requests pandas matplotlib seaborn pillow asf-search
```
3) Credenciais Meteomatics (se usar Meteomatics):
- Defina variáveis de ambiente `MM_USERNAME` e `MM_PASSWORD`


## Meteomatics — séries históricas (2010–2025)
Scripts principais:
- `test_meteomatics_api.py` (exemplos; consultas “now”; séries diárias 13h; mensais)
- `timeseries_pocone_monthly.py` (standalone; médias mensais 2010–2025)
- `timeseries_pocone_daily_13h.py` (standalone; diárias 13h locais, America/Cuiaba)
- `analyze_pocone_csv.py` (gráficos: séries, correlação, tendência mm12, médias anuais)

Parâmetros finalizados (compatíveis com model=mix):
- t_2m:C, relative_humidity_2m:p, wind_speed_10m:ms, wind_dir_10m:d, dew_point_2m:C,
  precip_1h:mm, wind_gusts_10m_1h:ms, weather_symbol_1h:idx, sunshine_duration_1h:min

Saídas principais:
- `csv/pocone_daily_13h_2010_2025.csv`
- `csv/pocone_monthly_means_2010_2025.csv`
- Gráficos em `images/`


## NASA CMR/ASF — buscas Sentinel‑1 (2019–2025)
Arquivo: `cmr_pantanal_queries.py`
- Coleção: `C1214470488-ASF`
- BBox: `-57.30,-16.85,-56.00,-16.00`
- Filtros SAR padrão: BEAM_MODE=IW, POLARIZATION=VV+VH, PASS_DIRECTION=DESCENDING
- Fallback flexível de atributos (5 níveis) para maximizar resultados na América do Sul

Funções:
- `fire_2020()`: busca Jun/2020 (antes) e Set–Out/2020 (depois), exporta CSVs e gera comparação de previews
- `asf_fire_2020_grd()`: usa `asf-search` (GRD/RTC) com relaxamento de filtros se necessário; gera `fire_2020_*_asf.png`
- `deforestation_series()`: (comentada por padrão) gera CSVs de Agosto/2019–2025
- `mining_mapping()`: gera `cmr_results/mining_aug_2025.csv`

Saídas:
- `cmr_results/fire_2020_before.csv`, `cmr_results/fire_2020_after.csv`
- `cmr_browse/fire_2020_before_asf.png`, `fire_2020_after_asf.png`, `fire_2020_comparison_asf.png`
- `cmr_results/mining_aug_2025.csv`

Execução rápida:
```bash
python3 cmr_pantanal_queries.py
```


## Visualizadores Web
1) `cmr_viewer.html` — Painel baseado em CSVs
- Lê CSVs em `cmr_results/` e exibe links e previews quando disponíveis
- Seções: Fogo 2020 (antes/depois) e Mineração (Ago/2025)

2) `sentinel_viewer.html` — Visualizador interativo por ano/mês
- Requer índice JSON gerado por `collect_sentinel_images.py`
- Pastas de saída: `sentinel_browse/YYYY/MM/*.png`
- Recurso: Modo comparação (lado a lado) de quaisquer duas imagens carregadas
- Política atual: **1 imagem/mês (2020–2025)** priorizando tile `T039-082798-IW1`; fallback escolhe a cena mais próxima do meio do mês

Servidor local para abrir os HTMLs:
```bash
python3 -m http.server 8000
# Acesse: http://localhost:8000/cmr_viewer.html
# ou:     http://localhost:8000/sentinel_viewer.html
```

Gerar índice e previews (configurado para 2020–2025, 1 img/mês):
```bash
python3 collect_sentinel_images.py
```
O script cria `sentinel_browse/sentinel_index.json` e baixa uma imagem por mês.


## Dados gerados (amostras)
- `csv/`
  - `pocone_daily_13h_2010_2025.csv`
  - `pocone_monthly_means_2010_2025.csv`
- `cmr_results/`
  - `fire_2020_before.csv`, `fire_2020_after.csv`
  - `mining_aug_2025.csv`
- `cmr_browse/`
  - `fire_2020_before_asf.png`, `fire_2020_after_asf.png`, `fire_2020_comparison_asf.png`
- `sentinel_browse/`
  - `sentinel_index.json`
  - `2020/01/*.png`, `2020/02/*.png`, ... (1 por mês)


## Próximos passos
- Adicionar seletor CMR vs ASF no `cmr_viewer.html`
- Reativar/expandir `deforestation_series()` com lógica de preview/download
- Cruzar séries climáticas (Meteomatics) com métricas de textura/retroespalhamento SAR
- Melhorar robustez do parser CSV/JSON e paginação


## Créditos e licenças
- Dados Sentinel‑1: © ESA — Processamento: Alaska Satellite Facility (ASF DAAC)
- CMR: NASA Earthdata CMR
- Uso acadêmico para Space Apps 2024 — ver termos das APIs usadas
