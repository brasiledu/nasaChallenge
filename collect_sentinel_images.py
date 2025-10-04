#!/usr/bin/env python3
"""
Coleta imagens Sentinel-1 (ASF/CMR) para Poconé-MT de 2020-2025

- Organiza por ano/mês
- Baixa imagens browse/thumbnail
- Gera índice JSON para o frontend

Nota: Sentinel-1A lançado em 03/04/2014. Aqui focamos no período 2020-2025.
"""

from __future__ import annotations
import os
import json
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List
import requests
from urllib.parse import urlparse
from cmr_pantanal_queries import (
    fetch_granules_fallback,
    extract_links,
    download_file,
    normalize_preview_url,
    ensure_dir,
    BOUNDING_BOX,
)

# Tentativa de usar asf-search para previews mais confiáveis
try:
    import asf_search as asf
except Exception:
    asf = None

# Configurações
START_YEAR = 2020  # Período solicitado 2020-2025
START_MONTH = 1    # Janeiro/2020
END_YEAR = 2025
END_MONTH = 10     # Outubro/2025 (atual)

BROWSE_BASE_DIR = "sentinel_browse"
INDEX_FILE = "sentinel_index.json"
# Apenas 1 imagem por mês
MAX_IMAGES_PER_MONTH = 1
# Ponto/tile preferido (exemplo enviado pelo usuário)
PREFERRED_TILE_SUBSTR = "T039-082798-IW1"


def month_range(start_year: int, start_month: int, end_year: int, end_month: int):
    """Gera tuplas (ano, mês) para o range especificado."""
    current = datetime(start_year, start_month, 1)
    end = datetime(end_year, end_month, 1)
    
    while current <= end:
        yield current.year, current.month
        # Próximo mês
        if current.month == 12:
            current = datetime(current.year + 1, 1, 1)
        else:
            current = datetime(current.year, current.month + 1, 1)


def get_month_bounds(year: int, month: int) -> tuple[str, str]:
    """Retorna (start_iso, end_iso) para um mês específico."""
    start_date = datetime(year, month, 1)
    
    # Último dia do mês
    if month == 12:
        end_date = datetime(year + 1, 1, 1) - timedelta(seconds=1)
    else:
        end_date = datetime(year, month + 1, 1) - timedelta(seconds=1)
    
    start_iso = start_date.strftime("%Y-%m-%dT00:00:00Z")
    end_iso = end_date.strftime("%Y-%m-%dT23:59:59Z")
    
    return start_iso, end_iso


# ===== Utilitários internos =====

def _pick_first_https_from_any(value: Any) -> str | None:
    """Aceita string/lista e retorna a primeira URL http(s)."""
    if not value:
        return None
    if isinstance(value, str):
        return value if value.lower().startswith("http") else None
    if isinstance(value, (list, tuple, set)):
        for v in value:
            if isinstance(v, str) and v.lower().startswith("http"):
                return v
    return None


def _ext_from_url(url: str) -> str:
    try:
        ext = os.path.splitext(urlparse(url).path)[1].lower()
        if ext in (".png", ".jpg", ".jpeg"):
            return ext
    except Exception:
        pass
    return ".jpg"


def _mid_month_datetime(year: int, month: int) -> datetime:
    """Retorna aproximadamente o meio do mês (dia 15 às 12:00 UTC)."""
    return datetime(year, month, 15, 12, 0, 0, tzinfo=timezone.utc)


# ===== Coleta via ASF (preferencial) =====

def asf_collect_month_images(year: int, month: int) -> List[Dict[str, Any]]:
    """Usa asf-search para coletar 1 preview representativo do mês.
    Prioriza o tile PREFERRED_TILE_SUBSTR e escolhe a cena mais próxima do meio do mês.
    """
    if asf is None:
        return []

    start_iso, end_iso = get_month_bounds(year, month)

    def do_search(relax: bool):
        opts_kwargs = {
            "maxResults": 250,
            "bbox": [float(v) for v in BOUNDING_BOX.split(',')],
            "start": start_iso,
            "end": end_iso,
            "dataset": ["SENTINEL-1"],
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
            return asf.search(opts=opts)
        except Exception:
            return []

    # Tenta conjunto estrito, depois relaxado
    results = do_search(relax=False) or do_search(relax=True)
    if not results:
        return []

    target = _mid_month_datetime(year, month)

    def product_time(props: dict) -> datetime | None:
        for k in ("startTime", "startDate", "processingDate"):
            v = props.get(k)
            if not v:
                continue
            try:
                # normaliza para timezone-aware em UTC
                dt = datetime.fromisoformat(v.replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.astimezone(timezone.utc)
            except Exception:
                continue
        return None

    # 1) Filtra pelo tile preferido
    preferred = []
    others = []
    for p in results:
        props = getattr(p, 'properties', {}) or {}
        ident = (
            props.get('productIdentifier')
            or props.get('sceneName')
            or props.get('fileID')
            or ''
        )
        # chaves possíveis com string/lista
        value = (
            props.get('browse')
            or props.get('browse_url')
            or props.get('thumbnail')
            or props.get('preview')
        )
        url = _pick_first_https_from_any(value)
        if not url:
            continue
        (preferred if PREFERRED_TILE_SUBSTR in ident else others).append((p, url))

    def pick_best(candidates: List[tuple]) -> tuple | None:
        if not candidates:
            return None
        # Escolhe pela data mais próxima do meio do mês
        scored = []
        for p, url in candidates:
            props = getattr(p, 'properties', {}) or {}
            t = product_time(props) or target
            scored.append((abs((t - target).total_seconds()), p, url))
        scored.sort(key=lambda x: x[0])
        return scored[0][1], scored[0][2]

    chosen = pick_best(preferred) or pick_best(others)
    if not chosen:
        return []

    p, url = chosen
    props = getattr(p, 'properties', {}) or {}

    granule_id = (
        props.get('sceneName') or props.get('fileID') or props.get('productIdentifier') or f"s1_{year}{month:02d}"
    )
    safe_id = "".join(c if c.isalnum() or c in "_-" else "_" for c in granule_id)[:120]

    month_dir = os.path.join(BROWSE_BASE_DIR, f"{year}", f"{month:02d}")
    ensure_dir(month_dir)

    ext = _ext_from_url(url)
    img_filename = f"{safe_id}{ext}"
    img_path = os.path.join(month_dir, img_filename)

    if not os.path.exists(img_path):
        ok = download_file(url, img_path)
        if not ok:
            return []

    return [{
        "id": safe_id,
        "granule_ur": props.get('fileID') or props.get('sceneName'),
        "title": props.get('productIdentifier') or props.get('sceneName'),
        "time_start": props.get('startTime') or props.get('startDate'),
        "time_end": props.get('stopTime') or props.get('stopDate'),
        "browse_url": url,
        "local_path": img_path,
        "relative_path": os.path.join(f"{year}", f"{month:02d}", img_filename),
    }]


# ===== Coleta via CMR (fallback) =====

def cmr_collect_month_images(year: int, month: int) -> List[Dict[str, Any]]:
    start_iso, end_iso = get_month_bounds(year, month)
    print(f"\n🔍 Buscando (CMR): {year}-{month:02d} ({start_iso} → {end_iso})")
    try:
        entries = fetch_granules_fallback(start_iso, end_iso)
        print(f"   ✓ CMR: {len(entries)} granules")
        if not entries:
            return []

        # separa preferidos (tile) e demais
        preferred_entries = []
        other_entries = []
        for e in entries:
            title = e.get("title") or e.get("granule_ur") or ""
            (preferred_entries if (title and PREFERRED_TILE_SUBSTR in title) else other_entries).append(e)

        target = _mid_month_datetime(year, month)

        def entry_time(e: dict) -> datetime:
            for k in ("time_start", "beginningDateTime", "start_time"):
                v = e.get(k)
                if v:
                    try:
                        dt = datetime.fromisoformat(v.replace("Z", "+00:00"))
                        if dt.tzinfo is None:
                            dt = dt.replace(tzinfo=timezone.utc)
                        return dt.astimezone(timezone.utc)
                    except Exception:
                        pass
            return target

        def pick_best_entry(candidates: List[dict]) -> dict | None:
            if not candidates:
                return None
            scored = []
            for e in candidates:
                _, browse_link = extract_links(e)
                browse_url = normalize_preview_url(browse_link)
                if not browse_url:
                    continue
                t = entry_time(e)
                scored.append((abs((t - target).total_seconds()), e, browse_url))
            if not scored:
                return None
            scored.sort(key=lambda x: x[0])
            # cola a url escolhida na entrada para reaproveitar
            e, browse_url = scored[0][1], scored[0][2]
            e["_chosen_browse_url"] = browse_url
            return e

        chosen = pick_best_entry(preferred_entries) or pick_best_entry(other_entries)
        if not chosen:
            return []

        browse_url = chosen.get("_chosen_browse_url")
        granule_id = chosen.get("granule_ur") or chosen.get("id") or f"img_{year}{month:02d}"
        safe_id = "".join(c if c.isalnum() or c in "_-" else "_" for c in granule_id)[:100]
        month_dir = os.path.join(BROWSE_BASE_DIR, f"{year}", f"{month:02d}")
        ensure_dir(month_dir)
        ext = _ext_from_url(browse_url)
        img_filename = f"{safe_id}{ext}"
        img_path = os.path.join(month_dir, img_filename)
        if not os.path.exists(img_path):
            success = download_file(browse_url, img_path)
            if not success:
                return []
        return [{
            "id": safe_id,
            "granule_ur": chosen.get("granule_ur"),
            "title": chosen.get("title"),
            "time_start": chosen.get("time_start"),
            "time_end": chosen.get("time_end"),
            "browse_url": browse_url,
            "local_path": img_path,
            "relative_path": os.path.join(f"{year}", f"{month:02d}", img_filename),
        }]
    except Exception as e:
        print(f"   ✗ Erro CMR: {e}")
        return []


def collect_month_images(year: int, month: int) -> List[Dict[str, Any]]:
    """Coleta imagem representativa de um mês tentando ASF primeiro, CMR depois."""
    print(f"\n🗓️  Mês: {year}-{month:02d}")
    # Tenta ASF (preferencial)
    images = asf_collect_month_images(year, month)
    if images:
        print(f"   ✓ ASF: 1 preview selecionado (tile='{PREFERRED_TILE_SUBSTR}' priorizado)")
        return images
    # Fallback CMR
    images = cmr_collect_month_images(year, month)
    if images:
        print(f"   ✓ CMR: 1 preview selecionado (tile='{PREFERRED_TILE_SUBSTR}' priorizado)")
    return images


def generate_index(data: Dict[str, Any]):
    """Gera arquivo JSON com índice de todas as imagens."""
    index_path = os.path.join(BROWSE_BASE_DIR, INDEX_FILE)
    ensure_dir(BROWSE_BASE_DIR)
    
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"\n📄 Índice salvo: {index_path}")


def main():
    print("=" * 70)
    print("🛰️  COLETOR DE IMAGENS SENTINEL-1 - POCONÉ/MT")
    print("=" * 70)
    print(f"Região: {BOUNDING_BOX}")
    print(f"Período: {START_MONTH:02d}/{START_YEAR} → {END_MONTH:02d}/{END_YEAR}")
    print(f"1 imagem por mês (priorizando tile: {PREFERRED_TILE_SUBSTR})")
    print(f"Diretório: {BROWSE_BASE_DIR}/")
    if asf is None:
        print("Aviso: asf-search não instalado. Usarei fallback CMR (pode resultar em 0 previews).")
    print("=" * 70)
    
    index_data = {
        "metadata": {
            "region": "Poconé-MT",
            "bbox": BOUNDING_BOX,
            "start_year": START_YEAR,
            "start_month": START_MONTH,
            "end_year": END_YEAR,
            "end_month": END_MONTH,
            "generated_at": datetime.now().isoformat(),
            "max_images_per_month": MAX_IMAGES_PER_MONTH,
            "preferred_tile": PREFERRED_TILE_SUBSTR,
        },
        "months": {}
    }
    
    total_images = 0
    
    for year, month in month_range(START_YEAR, START_MONTH, END_YEAR, END_MONTH):
        images = collect_month_images(year, month)
        
        month_key = f"{year}-{month:02d}"
        index_data["months"][month_key] = {
            "year": year,
            "month": month,
            "count": len(images),
            "images": images,
        }
        
        total_images += len(images)
    
    # Estatísticas
    print("\n" + "=" * 70)
    print("📊 RESUMO")
    print("=" * 70)
    print(f"Total de meses processados: {len(index_data['months'])}")
    print(f"Total de imagens coletadas: {total_images}")
    print(f"Média de imagens/mês: {total_images / max(1, len(index_data['months'])):.1f}")
    
    # Salva índice
    generate_index(index_data)
    
    print("\n✅ Coleta concluída!")
    print(f"   → Abra 'sentinel_viewer.html' para visualizar")


if __name__ == "__main__":
    main()
