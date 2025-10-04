#!/usr/bin/env python3
"""
Versão de TESTE - Coleta apenas alguns meses recentes (2024-2025)
Para coleta completa, use collect_sentinel_images.py
"""

from __future__ import annotations
import os
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List
import requests
from cmr_pantanal_queries import (
    fetch_granules_fallback,
    extract_links,
    download_file,
    normalize_preview_url,
    ensure_dir,
    BOUNDING_BOX,
)

# Configurações - TESTE com dados recentes
START_YEAR = 2024
START_MONTH = 1
END_YEAR = 2025
END_MONTH = 10

BROWSE_BASE_DIR = "sentinel_browse"
INDEX_FILE = "sentinel_index.json"
MAX_IMAGES_PER_MONTH = 2  # Apenas 2 por mês para teste


def month_range(start_year: int, start_month: int, end_year: int, end_month: int):
    """Gera tuplas (ano, mês) para o range especificado."""
    current = datetime(start_year, start_month, 1)
    end = datetime(end_year, end_month, 1)
    
    while current <= end:
        yield current.year, current.month
        if current.month == 12:
            current = datetime(current.year + 1, 1, 1)
        else:
            current = datetime(current.year, current.month + 1, 1)


def get_month_bounds(year: int, month: int) -> tuple[str, str]:
    """Retorna (start_iso, end_iso) para um mês específico."""
    start_date = datetime(year, month, 1)
    
    if month == 12:
        end_date = datetime(year + 1, 1, 1) - timedelta(seconds=1)
    else:
        end_date = datetime(year, month + 1, 1) - timedelta(seconds=1)
    
    start_iso = start_date.strftime("%Y-%m-%dT00:00:00Z")
    end_iso = end_date.strftime("%Y-%m-%dT23:59:59Z")
    
    return start_iso, end_iso


def collect_month_images(year: int, month: int) -> List[Dict[str, Any]]:
    """Coleta imagens de um mês específico."""
    start_iso, end_iso = get_month_bounds(year, month)
    
    print(f"\n🔍 Buscando: {year}-{month:02d}")
    
    try:
        entries = fetch_granules_fallback(start_iso, end_iso)
        print(f"   ✓ Encontrados: {len(entries)} granules")
        
        if not entries:
            return []
        
        images = []
        for i, entry in enumerate(entries[:MAX_IMAGES_PER_MONTH]):
            data_link, browse_link = extract_links(entry)
            browse_url = normalize_preview_url(browse_link)
            
            if not browse_url:
                continue
            
            granule_id = entry.get("granule_ur") or entry.get("id") or f"img_{i}"
            safe_id = "".join(c if c.isalnum() or c in "_-" else "_" for c in granule_id)[:100]
            
            month_dir = os.path.join(BROWSE_BASE_DIR, f"{year}", f"{month:02d}")
            ensure_dir(month_dir)
            
            img_filename = f"{safe_id}.png"
            img_path = os.path.join(month_dir, img_filename)
            
            if not os.path.exists(img_path):
                success = download_file(browse_url, img_path)
                if not success:
                    continue
            else:
                print(f"   ✓ Já existe: {img_filename}")
            
            images.append({
                "id": safe_id,
                "granule_ur": entry.get("granule_ur"),
                "title": entry.get("title"),
                "time_start": entry.get("time_start"),
                "time_end": entry.get("time_end"),
                "browse_url": browse_url,
                "local_path": img_path,
                "relative_path": os.path.join(f"{year}", f"{month:02d}", img_filename),
            })
        
        print(f"   ✓ Imagens coletadas: {len(images)}")
        return images
        
    except Exception as e:
        print(f"   ✗ Erro: {e}")
        return []


def generate_index(data: Dict[str, Any]):
    """Gera arquivo JSON com índice."""
    index_path = os.path.join(BROWSE_BASE_DIR, INDEX_FILE)
    ensure_dir(BROWSE_BASE_DIR)
    
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"\n📄 Índice salvo: {index_path}")


def main():
    print("=" * 70)
    print("🛰️  TESTE - COLETOR SENTINEL-1 (2024-2025)")
    print("=" * 70)
    print(f"Região: {BOUNDING_BOX}")
    print(f"Período: {START_MONTH:02d}/{START_YEAR} → {END_MONTH:02d}/{END_YEAR}")
    print(f"Max imagens/mês: {MAX_IMAGES_PER_MONTH}")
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
    
    print("\n" + "=" * 70)
    print("📊 RESUMO")
    print("=" * 70)
    print(f"Meses processados: {len(index_data['months'])}")
    print(f"Total de imagens: {total_images}")
    if total_images > 0:
        print(f"Média/mês: {total_images / len(index_data['months']):.1f}")
    
    generate_index(index_data)
    
    print("\n✅ Coleta concluída!")
    print(f"   → Abra 'sentinel_viewer.html' no navegador")
    print(f"   → Para coleta completa (2014-2025), use: collect_sentinel_images.py")


if __name__ == "__main__":
    main()
