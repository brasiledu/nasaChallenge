"""
Consultas CMR (NASA Earthdata) para Sentinel-1 GRD (ASF) na região de Poconé

- Collection: C1214470488-ASF (Sentinel-1 Radiometrically Terrain Corrected (RTC) ou GRD)
- Bounding Box: -57.30,-16.85,-56.00,-16.00
- Atributos SAR fixos: BEAM_MODE=IW, POLARIZATION=VV+VH, PASS_DIRECTION=DESCENDING

Consultas prontas:
1) Fogo 2020: Antes (junho/2020) e Depois (15/09 a 15/10/2020)
2) Desmatamento: Agosto de cada ano (2019..2025)
3) Mineração: Agosto/2025

Saídas CSV em ./cmr_results/

Observação: Busca CMR não requer login, mas o download dos arquivos exige Earthdata Login.
"""

from __future__ import annotations
import os
import csv
from typing import Dict, Any, List, Tuple
import requests
import io
import ast
from PIL import Image
from urllib.parse import urlparse

CMR_ENDPOINT = "https://cmr.earthdata.nasa.gov/search/granules.json"
COLLECTION_ID = "C1214470488-ASF"
BOUNDING_BOX = "-57.30,-16.85,-56.00,-16.00"
ATTRIBUTES = [
    ("attribute[]", "string,BEAM_MODE,IW"),
    ("attribute[]", "string,POLARIZATION,VV+VH"),
    ("attribute[]", "string,PASS_DIRECTION,DESCENDING"),
]
PAGE_SIZE = 2000  # ajuste se necessário
OUT_DIR = "cmr_results"
BROWSE_DIR = "cmr_browse"

# Conjuntos de atributos alternativos (fallbacks)
FLEX_ATTR_SETS = [
    # 0) Original
    ATTRIBUTES,
    # 1) Sem PASS_DIRECTION
    [("attribute[]", "string,BEAM_MODE,IW"), ("attribute[]", "string,POLARIZATION,VV+VH")],
    # 2) Apenas VV (muitos GRD têm somente VV)
    [("attribute[]", "string,BEAM_MODE,IW"), ("attribute[]", "string,POLARIZATION,VV")],
    # 3) Somente BEAM_MODE=IW
    [("attribute[]", "string,BEAM_MODE,IW")],
    # 4) Sem filtros SAR (qualquer atributo)
    [],
]


# ==== Utilitários para seleção de URL de preview (ASF/OPERA) ====

def _normalize_urls(value: Any) -> List[str]:
    """Normaliza um valor que pode ser string, lista/tupla de strings, ou None em uma lista de strings.
    Também flana listas aninhadas simples.
    """
    if not value:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple, set)):
        out: List[str] = []
        for v in value:
            if isinstance(v, str):
                out.append(v)
            elif isinstance(v, (list, tuple, set)):
                for vv in v:
                    if isinstance(vv, str):
                        out.append(vv)
        return out
    return []


def _pick_first_https(value: Any) -> str | None:
    """A partir de uma string ou lista de strings, retorna a primeira URL http(s) válida, ignorando s3://.
    Prefere as ocorrências no ordenamento original (geralmente high-res antes de low-res/thumbnail).
    """
    for u in _normalize_urls(value):
        if isinstance(u, str) and u.lower().startswith("http"):
            return u
    return None


def normalize_preview_url(value: Any) -> str | None:
    """Normaliza string ou lista de URLs de preview e retorna uma URL HTTPS utilizável.
    - Ignora URIs s3://
    - Se for lista, escolhe a primeira http(s)
    - Se for string começando com '[', tenta interpretar como lista e escolher a primeira http(s)
    """
    if value is None:
        return None
    # Listas/tuplas/conjuntos: escolhe primeira https
    if isinstance(value, (list, tuple, set)):
        return _pick_first_https(value)
    # String única
    if isinstance(value, str):
        s = value.strip()
        if s.lower().startswith("http"):
            return s
        if s.lower().startswith("s3://"):
            return None
        if s.startswith("[") and s.endswith("]"):
            try:
                parsed = ast.literal_eval(s)
                return _pick_first_https(parsed)
            except Exception:
                # fallback: split simples por vírgula
                parts = [p.strip().strip("'\"") for p in s[1:-1].split(",")]
                return _pick_first_https(parts)
    return None


def ensure_outdir():
    os.makedirs(OUT_DIR, exist_ok=True)


def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def build_params(start_iso: str, end_iso: str, attributes: List[Tuple[str, str]] | None = None) -> List[Tuple[str, str]]:
    params: List[Tuple[str, str]] = [
        ("collection_concept_id", COLLECTION_ID),
        ("bounding_box", BOUNDING_BOX),
        ("temporal", f"{start_iso},{end_iso}"),
        ("page_size", str(PAGE_SIZE)),
        ("provider", "ASF"),  # reforça o provedor Alaska Satellite Facility
    ]
    attrs = attributes if attributes is not None else ATTRIBUTES
    params.extend(attrs)
    return params


def fetch_granules(start_iso: str, end_iso: str) -> List[Dict[str, Any]]:
    params = build_params(start_iso, end_iso)
    r = requests.get(CMR_ENDPOINT, params=params, timeout=120)
    r.raise_for_status()
    js = r.json()
    entries = js.get("feed", {}).get("entry", [])
    if not isinstance(entries, list):
        return []
    return entries


def fetch_granules_with_attributes(start_iso: str, end_iso: str, attributes: List[Tuple[str, str]]) -> List[Dict[str, Any]]:
    params = build_params(start_iso, end_iso, attributes)
    r = requests.get(CMR_ENDPOINT, params=params, timeout=120)
    r.raise_for_status()
    js = r.json()
    entries = js.get("feed", {}).get("entry", [])
    if not isinstance(entries, list):
        return []
    return entries


def fetch_granules_fallback(start_iso: str, end_iso: str) -> List[Dict[str, Any]]:
    """Tenta múltiplos conjuntos de atributos até encontrar resultados."""
    for i, attrs in enumerate(FLEX_ATTR_SETS):
        try:
            entries = fetch_granules_with_attributes(start_iso, end_iso, attrs)
        except Exception as e:
            print(f"Falha na tentativa {i} ({len(attrs)} attrs): {e}")
            continue
        print(f"Tentativa {i}: resultados = {len(entries)}")
        if entries:
            return entries
    return []


def extract_links(entry: Dict[str, Any]) -> Tuple[str | None, str | None]:
    data_link = None
    browse_link = None
    for l in entry.get("links", []) or []:
        rel = l.get("rel", "")
        href = l.get("href")
        title = l.get("title", "")
        if href is None:
            continue
        # href pode ser string ou lista; normaliza para string https
        href_norm = normalize_preview_url(href) if isinstance(href, list) or (isinstance(href, str) and href.startswith("[")) else href
        if not href_norm or not isinstance(href_norm, str):
            continue
        if "data#" in rel or (isinstance(title, str) and title.lower() == "download"):
            if data_link is None:
                data_link = href_norm
        if "browse#" in rel or (isinstance(title, str) and "thumbnail" in title.lower()):
            if browse_link is None:
                browse_link = href_norm
    return data_link, browse_link


def write_csv(filename: str, rows: List[Dict[str, Any]]):
    ensure_outdir()
    path = os.path.join(OUT_DIR, filename)
    if not rows:
        # escreve CSV vazio com cabeçalho padrão
        headers = [
            "granule_ur",
            "title",
            "time_start",
            "time_end",
            "data_link",
            "browse_link",
        ]
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
        print(f"CSV salvo (vazio): {path}")
        return
    headers = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)
    print(f"CSV salvo: {path} | linhas: {len(rows)}")


def to_rows(entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for e in entries:
        data_link, browse_link = extract_links(e)
        rows.append(
            {
                "granule_ur": e.get("granule_ur") or e.get("id"),
                "title": e.get("title"),
                "time_start": e.get("time_start"),
                "time_end": e.get("time_end"),
                "data_link": data_link,
                "browse_link": browse_link,
            }
        )
    return rows


def download_file(url: Any, out_path: str) -> bool:
    """Baixa um arquivo a partir de uma URL ou lista de URLs.
    - Se for lista, escolhe o primeiro HTTPS válido e ignora s3://.
    """
    # Seleciona URL final
    final_url: str | None
    if isinstance(url, str):
        final_url = url if url.lower().startswith("http") else None
    else:
        final_url = _pick_first_https(url)

    if not final_url:
        print(f"Nenhuma URL http(s) válida para download: {url}")
        return False

    try:
        r = requests.get(final_url, timeout=120)
        if r.status_code == 200 and r.content:
            ensure_dir(os.path.dirname(out_path))
            with open(out_path, "wb") as f:
                f.write(r.content)
            print(f"Baixado: {out_path}")
            return True
        print(f"Falha download {final_url}: HTTP {r.status_code}")
    except Exception as e:
        print(f"Erro ao baixar {final_url}: {e}")
    return False


def first_with_browse(entries: list[dict[str, any]]) -> dict | None:
    for e in entries:
        data_link, browse_link = extract_links(e)
        if browse_link:
            e["_browse_link"] = browse_link
            return e
    return None


def save_side_by_side(img_left_path: str, img_right_path: str, out_path: str):
    try:
        img_l = Image.open(img_left_path).convert("RGB")
        img_r = Image.open(img_right_path).convert("RGB")
        # igualar alturas
        h = min(img_l.height, img_r.height)
        w_l = int(img_l.width * h / img_l.height)
        w_r = int(img_r.width * h / img_r.height)
        img_l2 = img_l.resize((w_l, h))
        img_r2 = img_r.resize((w_r, h))
        canvas = Image.new("RGB", (w_l + w_r, h), (255, 255, 255))
        canvas.paste(img_l2, (0, 0))
        canvas.paste(img_r2, (w_l, 0))
        ensure_dir(os.path.dirname(out_path))
        canvas.save(out_path, format="PNG")
        print(f"Comparação salva: {out_path}")
    except Exception as e:
        print(f"Erro ao gerar comparação: {e}")


# 1) Hipótese do Fogo 2020

def fire_2020():
    before_start, before_end = "2020-06-01T00:00:00Z", "2020-06-30T23:59:59Z"
    after_start, after_end = "2020-09-15T00:00:00Z", "2020-10-15T23:59:59Z"

    # Busca flexível (fallback) para garantir resultados na América do Sul
    before_entries = fetch_granules_fallback(before_start, before_end)
    after_entries = fetch_granules_fallback(after_start, after_end)

    # CSVs ainda são gravados caso queira tabelas
    write_csv("fire_2020_before.csv", to_rows(before_entries))
    write_csv("fire_2020_after.csv", to_rows(after_entries))

    # Baixar uma imagem browse de cada período e gerar comparação
    ensure_dir(BROWSE_DIR)
    sel_before = first_with_browse(before_entries)
    sel_after = first_with_browse(after_entries)
    if not sel_before or not sel_after:
        print("Não foi possível localizar links de browse para antes/depois.")
        return

    before_url = sel_before.get("_browse_link")
    after_url = sel_after.get("_browse_link")
    if not before_url or not after_url:
        print("Entradas não possuem browse link.")
        return

    before_path = os.path.join(BROWSE_DIR, "fire_2020_before.png")
    after_path = os.path.join(BROWSE_DIR, "fire_2020_after.png")
    comp_path = os.path.join(BROWSE_DIR, "fire_2020_comparison.png")

    ok_b = download_file(before_url, before_path)
    ok_a = download_file(after_url, after_path)
    if ok_b and ok_a:
        save_side_by_side(before_path, after_path, comp_path)


try:
    import asf_search as asf
except Exception:
    asf = None


def _asf_pick_preview(products):
    """Retorna (produto, url_preview) para o primeiro produto com preview.
    Considera chaves que podem ser string ou lista (browse, browse_url, thumbnail, preview)
    e escolhe a primeira URL HTTPS válida, ignorando s3://.
    """
    for p in products or []:
        props = getattr(p, 'properties', {}) or {}
        # múltiplas chaves possíveis, algumas podem ser listas
        value = (
            props.get('browse')
            or props.get('browse_url')
            or props.get('thumbnail')
            or props.get('preview')
        )
        url = _pick_first_https(value)
        if url:
            return p, url
    return None, None


def asf_fire_2020_grd():
    """Busca via asf-search (dataset SENTINEL-1) com filtros IW/GRD/RTC
    para antes (Jun/2020) e depois (Set–Out/2020) e gera comparação PNG.
    """
    if asf is None:
        print("asf-search não instalado. Pulei asf_fire_2020_grd().")
        return

    bbox_vals = [-57.30, -16.85, -56.00, -16.00]

    def do_search(start_iso, end_iso, relax=False):
        opts_kwargs = {
            "maxResults": 250,
            "bbox": bbox_vals,
            "start": start_iso,
            "end": end_iso,
            "dataset": ["SENTINEL-1"],
            # filtros principais
            "beamMode": "IW",
            "processingLevel": ["GRD", "RTC"],
        }
        if not relax:
            opts_kwargs.update({
                "polarization": ["VV", "VH"],
                "flightDirection": "DESCENDING",
            })
        try:
            opts = asf.ASFSearchOptions(**opts_kwargs)
            results = asf.search(opts=opts)
            return results
        except Exception as e:
            print(f"asf-search erro: {e}")
            return []

    print("asf-search | Fogo 2020 (antes)...")
    before_res = do_search("2020-06-01T00:00:00Z", "2020-06-30T23:59:59Z", relax=False)
    p_before, url_before = _asf_pick_preview(before_res)
    if not url_before:
        print("Sem preview no conjunto estrito. Relaxando filtros (removendo direção/pol).")
        before_res = do_search("2020-06-01T00:00:00Z", "2020-06-30T23:59:59Z", relax=True)
        p_before, url_before = _asf_pick_preview(before_res)

    print("asf-search | Fogo 2020 (depois)...")
    after_res = do_search("2020-09-15T00:00:00Z", "2020-10-15T23:59:59Z", relax=False)
    p_after, url_after = _asf_pick_preview(after_res)
    if not url_after:
        print("Sem preview no conjunto estrito. Relaxando filtros (removendo direção/pol).")
        after_res = do_search("2020-09-15T00:00:00Z", "2020-10-15T23:59:59Z", relax=True)
        p_after, url_after = _asf_pick_preview(after_res)

    if not url_before or not url_after:
        print("asf-search: não encontrou previews (browse/thumbnail) para antes/depois.")
        return

    ensure_dir(BROWSE_DIR)
    before_path = os.path.join(BROWSE_DIR, "fire_2020_before_asf.png")
    after_path = os.path.join(BROWSE_DIR, "fire_2020_after_asf.png")
    comp_path = os.path.join(BROWSE_DIR, "fire_2020_comparison_asf.png")

    ok_b = download_file(url_before, before_path)
    ok_a = download_file(url_after, after_path)
    if ok_b and ok_a:
        save_side_by_side(before_path, after_path, comp_path)


# 2) Hipótese de Desmatamento (Série Temporal Agosto)

# def deforestation_series(start_year: int = 2019, end_year: int = 2025):
#     summary: List[Dict[str, Any]] = []
#     for y in range(start_year, end_year + 1):
#         s = f"{y}-08-01T00:00:00Z"
#         e = f"{y}-08-31T23:59:59Z"
#         entries = fetch_granules(s, e)
#         rows = to_rows(entries)
#         write_csv(f"deforestation_aug_{y}.csv", rows)
#         summary.append({"year": y, "count": len(rows)})
#     # resumo por ano
#     write_csv("deforestation_summary.csv", [{"year": r["year"], "count": r["count"]} for r in summary])


# 3) Hipótese de Mineração (Mapeamento Agosto/2025)

def mining_mapping():
    entries = fetch_granules("2025-08-01T00:00:00Z", "2025-08-31T23:59:59Z")
    write_csv("mining_aug_2025.csv", to_rows(entries))


def main():
    ensure_outdir()
    print("Executando consultas CMR para Poconé...")
    fire_2020()
    asf_fire_2020_grd()
    # deforestation_series(2019, 2025)  # Comentado para economizar requisições
    mining_mapping()
    print("Concluído. Verifique as pastas 'cmr_results' e 'cmr_browse'.")


if __name__ == "__main__":
    main()
