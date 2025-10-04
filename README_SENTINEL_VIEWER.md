# 🛰️ Sentinel-1 Viewer - Poconé/MT

Projeto web para visualização de imagens Sentinel-1 da região de Poconé-MT (2020-2025), com 1 imagem representativa por mês.

## 📋 Sobre o Projeto

Este projeto faz parte do **NASA Space Apps Challenge 2024** e permite visualizar imagens de satélite Sentinel-1 (SAR) da região do Pantanal de Poconé-MT ao longo do tempo.

### 🎯 Funcionalidades

- ✅ Visualização por ano e mês (1 imagem/mês)
- ✅ Modo de comparação lado a lado (antes/depois)
- ✅ Interface web responsiva e moderna
- ✅ Organização automática de imagens por período
- ✅ Índice JSON para navegação rápida
- ✅ Priorização de um tile/ponto fixo (consistência espacial)

### 📊 Dados

- **Satélite**: Sentinel-1 (ESA)
- **Região**: Poconé-MT, Brasil
- **Bounding Box**: -57.30,-16.85,-56.00,-16.00
- **Período**: Janeiro/2020 a Outubro/2025
- **Fonte**: NASA Earthdata CMR + Alaska Satellite Facility (ASF)

> ⚠️ Nota: Sentinel-1A foi lançado em 03/04/2014. Neste projeto usamos apenas 2020–2025.

## 🚀 Como Usar

### Passo 1: Coletar Imagens (2020–2025, 1 por mês)

Execute o script Python para baixar as imagens e gerar o índice:

```bash
python3 collect_sentinel_images.py
```

O script irá:
1. Buscar granules Sentinel-1 na API CMR/ASF para cada mês (2020–2025)
2. Selecionar apenas **1 imagem por mês**, priorizando um tile fixo
3. Organizar em pastas: `sentinel_browse/YYYY/MM/`
4. Gerar índice JSON: `sentinel_browse/sentinel_index.json`

**Configurações principais no script `collect_sentinel_images.py`:**
- `MAX_IMAGES_PER_MONTH = 1` (fixo neste projeto)
- `START_YEAR = 2020`, `START_MONTH = 1`
- `END_YEAR = 2025`, `END_MONTH = 10`
- `PREFERRED_TILE_SUBSTR = "T039-082798-IW1"` ← tile/ponto preferido

> Exemplo de arquivo desejado (abril/2020):  
> `sentinel_browse/2020/04/OPERA_L2_RTC-S1_T039-082798-IW1_20200427T092647Z_20250910T123741Z_S1A_30_v1_0.png`

Se não houver imagem do tile preferido em um mês, o script escolhe a cena com preview mais próxima do meio do mês (dia 15) dentre os demais tiles disponíveis.

### Passo 2: Visualizar

Abra o arquivo no navegador (idealmente via servidor HTTP local):

```bash
python3 -m http.server 8000
# Depois acesse: http://localhost:8000/sentinel_viewer.html
```

### Passo 3: Navegar

1. Selecione o **ano**
2. Selecione o **mês** (ou deixe “Todos os meses” para o ano)
3. Clique em **"🔍 Carregar Imagens"**
4. As imagens serão exibidas em um grid responsivo

### Modo Comparação

1. Clique em **"⚖️ Modo Comparação"**
2. Clique em uma imagem (adiciona ao slot esquerdo)
3. Clique em outra imagem (slot direito)
4. Compare lado a lado; use **"🗑️ Limpar Comparação"** para reiniciar

## 📁 Estrutura de Arquivos

```
nasaChallenge/
├── collect_sentinel_images.py    # Script de coleta (1 imagem/mês, tile preferido)
├── sentinel_viewer.html          # Interface web
├── cmr_pantanal_queries.py       # Funções auxiliares (já existente)
└── sentinel_browse/              # Gerado pelo script
    ├── sentinel_index.json       # Índice de todas as imagens
    ├── 2020/
    │   ├── 01/
    │   ├── 02/
    │   └── ...
    ├── 2021/
    └── ...
```

## 🔧 Dependências

### Python
```bash
pip install requests pillow
pip install asf-search  # Opcional, melhora a busca de previews
```

As funções auxiliares são importadas de `cmr_pantanal_queries.py` (já existente no projeto).

### Frontend
Sem dependências externas (HTML5 + CSS3 + JavaScript vanilla).

## 🎨 Personalização

- Alterar tile preferido:
  ```python
  PREFERRED_TILE_SUBSTR = "T039-082798-IW1"
  ```
- Alterar período:
  ```python
  START_YEAR = 2020; START_MONTH = 1
  END_YEAR = 2025;   END_MONTH = 10
  ```

## 🐛 Troubleshooting

- "Índice não encontrado" → Execute `collect_sentinel_images.py` primeiro
- Imagens não aparecem → Verifique `sentinel_browse/` e sirva via HTTP (evite file://)
- Poucos meses com imagem do tile preferido → Script faz fallback para o mais próximo do meio do mês

## 📚 Referências

- NASA Earthdata CMR — https://cmr.earthdata.nasa.gov/
- ASF DAAC — https://search.asf.alaska.edu/
- Sentinel‑1 — https://sentinels.copernicus.eu/

## 📝 Licença

Projeto para o NASA Space Apps Challenge 2024.  
Dados Sentinel‑1: © ESA — Processamento: Alaska Satellite Facility (ASF DAAC)
