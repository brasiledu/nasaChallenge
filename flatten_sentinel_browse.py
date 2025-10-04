#!/usr/bin/env python3
"""
Move todas as imagens de sentinel_browse/YYYY/MM/... para a raiz de cada ano: sentinel_browse/YYYY/.
Atualiza sentinel_browse/sentinel_index.json ajustando os relative_path para o novo local.

Uso:
  python3 flatten_sentinel_browse.py
"""
from __future__ import annotations
import os
import json
import shutil
from typing import List

BASE = "sentinel_browse"
INDEX = os.path.join(BASE, "sentinel_index.json")
IMG_EXTS = {".png", ".jpg", ".jpeg"}


def is_year_dir(name: str) -> bool:
    return len(name) == 4 and name.isdigit()


def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def list_image_files(root: str) -> List[str]:
    files = []
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            ext = os.path.splitext(fn)[1].lower()
            if ext in IMG_EXTS:
                files.append(os.path.join(dirpath, fn))
    return files


def flatten_year(year_path: str) -> int:
    moved = 0
    for dirpath, _, filenames in os.walk(year_path):
        if dirpath == year_path:
            continue  # já é a raiz do ano
        for fn in filenames:
            ext = os.path.splitext(fn)[1].lower()
            if ext not in IMG_EXTS:
                continue
            src = os.path.join(dirpath, fn)
            dst = os.path.join(year_path, fn)
            # resolve colisões renomeando
            if os.path.abspath(src) == os.path.abspath(dst):
                continue
            base, ext2 = os.path.splitext(dst)
            idx = 1
            while os.path.exists(dst):
                dst = f"{base}_{idx}{ext2}"
                idx += 1
            shutil.move(src, dst)
            moved += 1
    # Limpa diretórios vazios
    for dirpath, dirnames, filenames in list(os.walk(year_path, topdown=False)):
        if dirpath == year_path:
            continue
        if not dirnames and not filenames:
            try:
                os.rmdir(dirpath)
            except OSError:
                pass
    return moved


def update_index_json():
    if not os.path.exists(INDEX):
        print("Índice não encontrado, pulando atualização do JSON.")
        return
    try:
        with open(INDEX, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print("Falha ao ler índice:", e)
        return

    months = data.get("months", {})
    changed = 0
    for month_key, info in months.items():
        imgs = info.get("images", []) or []
        for img in imgs:
            rel = img.get("relative_path") or ""
            parts = rel.split("/")
            if len(parts) >= 3 and parts[0].isdigit():
                # era YYYY/MM/arquivo -> virar YYYY/arquivo
                new_rel = f"{parts[0]}/{parts[-1]}"
                if new_rel != rel:
                    img["relative_path"] = new_rel
                    changed += 1
    if changed:
        try:
            with open(INDEX, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"Índice atualizado: {INDEX} ({changed} paths corrigidos)")
        except Exception as e:
            print("Falha ao salvar índice:", e)
    else:
        print("Índice já consistente. Nenhum path alterado.")


def main():
    base = BASE
    if not os.path.isdir(base):
        print(f"Pasta não encontrada: {base}")
        return

    total_moved = 0
    for name in os.listdir(base):
        year_path = os.path.join(base, name)
        if not os.path.isdir(year_path) or not is_year_dir(name):
            continue
        moved = flatten_year(year_path)
        print(f"{name}: {moved} arquivo(s) movidos para a raiz do ano")
        total_moved += moved

    print(f"Total movido: {total_moved}")
    update_index_json()


if __name__ == "__main__":
    main()
