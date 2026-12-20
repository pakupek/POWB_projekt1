#!/usr/bin/env python3
"""
Porównanie wariantów segmentacji (badanie wpływu parametrów).

Domyślnie liczone na części zbioru strojeniowej (co 3. para, ok. 60 obrazów), żeby parametrów
nie dobierać pod cały zbiór; ostateczny wynik liczy się potem `main.py evaluate` na wszystkich parach.

Wyniki w folderze eksperymenty/:
  wyniki.md / wyniki.csv  - średnie Dice i IoU dla każdego wariantu (też osobno dla każdej bazy)
  podglad/<obraz>.jpg     - nakładki dla każdego wariantu: zielony = trafione, czerwony = nadmiarowe,
                            niebieski = pominięte naczynia (+ powiększony wycinek z cienkimi naczyniami)

Użycie:
  python eksperymenty.py              # część strojeniowa (co 3. para)
  python eksperymenty.py --all        # wszystkie pary
  python eksperymenty.py --szybko     # szybkie sprawdzenie przed długą rundą: tylko 4 obrazy z podglądu
                                      # (czy działa, ile trwa) -> eksperymenty/szybki_test.md, bez podglądów

Pamięć podręczna: wynik każdej pary (obraz, wariant) jest zapisywany w .cache-eksperymenty/ (poza gitem),
pod kluczem zależnym od treści main.py - po zmianie algorytmu wszystko liczy się od nowa.
Obrazy z podglądu są zawsze liczone od nowa (potrzebne maski do nakładek).
"""
import argparse
import csv
import hashlib
import json
import os
import time
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from main import dice_score, iou_score, pair_files, read_mask, read_rgb, segment_vessels

IMAGES = "retina-collected-dataset/retinal_images"
GT = "retina-collected-dataset/masked_images"
OUT = Path("eksperymenty")
CACHE = Path(".cache-eksperymenty") / hashlib.sha1(Path("main.py").read_bytes()).hexdigest()[:12]

# (nazwa, parametry segment_vessels) - pierwszy wariant to ustawienia domyślne main.py
VARIANTS = [
    ("bazowy", {}),
    ("bazowy + fov-pad", dict(fov_pad=True)),
    ("bazowy + fov-pad + frangi 0.3", dict(fov_pad=True, vesselness=0.3)),
    ("linie, szer. 1000, próg 1.0 + fov-pad",
     dict(method="lines", work_width=1000, threshold_factor=1.0, fov_pad=True)),
    ("linie, szer. 1000, próg 1.0 + fov-pad + frangi 0.3",
     dict(method="lines", work_width=1000, threshold_factor=1.0, fov_pad=True, vesselness=0.3)),
    # combo = średnia black-hat (pełna rozdzielczość) i detektora linii (liczonego przy 1000 px)
    # po szybkim teście: dodany niższy próg 0.75 i combo + frangi, usunięty próg 1.15
    ("combo, próg 0.75 + fov-pad",
     dict(method="combo", line_max_width=1000, threshold_factor=0.75, fov_pad=True)),
    ("combo, próg 0.85 + fov-pad", dict(method="combo", line_max_width=1000, fov_pad=True)),
    ("combo, próg 0.85 + fov-pad + frangi 0.3",
     dict(method="combo", line_max_width=1000, fov_pad=True, vesselness=0.3)),
    ("combo, próg 1.0 + fov-pad",
     dict(method="combo", line_max_width=1000, threshold_factor=1.0, fov_pad=True)),
]

# obrazy do podglądu - po jednym z każdej bazy
PREVIEW = ["01_h", "21_training", "Image_01L_1stHO", "im0077.a"]


def dataset(name):
    if name.startswith("Image_"):
        return "CHASE"
    if name.startswith("im0"):
        return "STARE"
    if "training" in name:
        return "DRIVE"
    return "HRF"


def overlay(gt, pred):
    ov = np.zeros(gt.shape + (3,), np.uint8)
    ov[pred & gt] = (0, 200, 0)
    ov[pred & ~gt] = (255, 40, 40)
    ov[~pred & gt] = (40, 120, 255)
    return ov


def tile(gt, pred, label, d, j):
    """Nakładka całego obrazu + powiększony wycinek (okolica plamki - dużo cienkich naczyń)."""
    ov = overlay(gt, pred)
    h, w = gt.shape
    full = cv2.resize(ov, (600, round(600 * h / w)), interpolation=cv2.INTER_AREA)
    cy, cx, r = h // 2, w // 2 - w // 8, min(h, w) // 6
    crop = cv2.resize(ov[cy - r:cy + r, cx - r:cx + r], (full.shape[0], full.shape[0]),
                      interpolation=cv2.INTER_NEAREST)
    t = np.hstack([full, np.full((full.shape[0], 6, 3), 255, np.uint8), crop])
    t = cv2.copyMakeBorder(t, 34, 6, 6, 6, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    cv2.putText(t, f"{label}   Dice={d:.3f} IoU={j:.3f}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX,
                0.6, (0, 0, 0), 1, cv2.LINE_AA)
    return t


def init_worker():
    cv2.setNumThreads(1)   # równoległość daje Pool; wątki OpenCV w każdym procesie tylko by się dusiły


def run_one(job):
    (im_p, gt_p), previews = job
    with_tiles = previews and im_p.stem in PREVIEW
    cache_f = CACHE / f"{im_p.stem}.json"
    cache = json.loads(cache_f.read_text()) if cache_f.exists() else {}
    keys = [json.dumps(params, sort_keys=True) for _, params in VARIANTS]
    if not with_tiles and all(k in cache for k in keys):
        return im_p.stem, [tuple(cache[k]) for k in keys], []
    rgb, gt = read_rgb(im_p), read_mask(gt_p)
    if gt.shape != rgb.shape[:2]:
        gt = cv2.resize(gt.astype(np.uint8), (rgb.shape[1], rgb.shape[0]),
                        interpolation=cv2.INTER_NEAREST) > 0
    scores, tiles = [], []
    for (name, params), key in zip(VARIANTS, keys):
        if key in cache and not with_tiles:
            scores.append(tuple(cache[key]))
            continue
        t0 = time.perf_counter()
        pred, _ = segment_vessels(rgb, **params)
        dt = time.perf_counter() - t0
        d, j = dice_score(pred, gt), iou_score(pred, gt)
        scores.append((d, j, dt))
        cache[key] = [d, j, dt]
        if with_tiles:
            tiles.append(tile(gt, pred, name, d, j))
    CACHE.mkdir(parents=True, exist_ok=True)
    cache_f.write_text(json.dumps(cache))
    return im_p.stem, scores, tiles


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="wszystkie pary zamiast co 3.")
    ap.add_argument("--szybko", action="store_true",
                    help="tylko 4 obrazy z podglądu - sprawdzenie przed długą rundą (wyniki: szybki_test.md)")
    ap.add_argument("--jobs", type=int, default=os.cpu_count(), help="liczba procesów (domyślnie wszystkie rdzenie)")
    a = ap.parse_args()

    pairs = pair_files(IMAGES, GT)
    if a.szybko:
        chosen, extra, previews = [p for p in pairs if p[0].stem in PREVIEW], [], False
        opis, plik = "szybki test: 4 obrazy, po jednym z każdej bazy", "szybki_test"
    else:
        chosen = pairs if a.all else pairs[::3]
        # podgląd zawsze, nawet jeśli obraz nie należy do części strojeniowej (wtedy nie wchodzi do średnich)
        extra = [p for p in pairs if p[0].stem in PREVIEW and p not in chosen]
        previews = True
        opis = "wszystkie pary" if a.all else "część strojeniowa: co 3. para"
        plik = "wyniki"
    print(f"Pary w średnich: {len(chosen)}, wariantów: {len(VARIANTS)}")

    (OUT / "podglad").mkdir(parents=True, exist_ok=True)
    per_var = defaultdict(list)                    # wariant -> [(baza, d, j, czas)]
    jobs = [(p, previews) for p in chosen + extra]
    with Pool(a.jobs, initializer=init_worker) as pool:
        for i, (stem, scores, tiles) in enumerate(pool.imap_unordered(run_one, jobs), 1):
            print(f"[{i:3d}/{len(jobs)}] {stem}", flush=True)
            if tiles:
                Image.fromarray(np.vstack(tiles)).save(OUT / "podglad" / f"{stem}.jpg", quality=90)
            if any(p[0].stem == stem for p in chosen):
                for (name, _), (d, j, dt) in zip(VARIANTS, scores):
                    per_var[name].append((dataset(stem), d, j, dt))

    bases = ["HRF", "DRIVE", "CHASE", "STARE"]
    rows = []
    for name, _ in VARIANTS:
        r = per_var[name]
        row = [name, np.mean([x[1] for x in r]), np.mean([x[2] for x in r]),
               np.mean([x[3] for x in r]), max(x[3] for x in r)]
        for b in bases:
            row.append(np.mean([x[1] for x in r if x[0] == b]))
        rows.append(row)

    with open(OUT / f"{plik}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["wariant", "dice", "iou", "czas_sr_s", "czas_max_s"] + [f"dice_{b}" for b in bases])
        w.writerows([[r[0]] + [f"{x:.4f}" for x in r[1:]] for r in rows])

    base_d = rows[0][1]
    lines = [f"# Porównanie wariantów ({opis}, n = {len(per_var[VARIANTS[0][0]])})", "",
             "| wariant | Dice | IoU | zmiana Dice | czas śr. [s] | czas max [s] | "
             + " | ".join(f"Dice {b}" for b in bases) + " |",
             "|---|---|---|---|---|---|" + "---|" * len(bases)]
    for r in rows:
        lines.append(f"| {r[0]} | {r[1]:.4f} | {r[2]:.4f} | {r[1] - base_d:+.4f} | {r[3]:.1f} | {r[4]:.1f} | "
                     + " | ".join(f"{x:.3f}" for x in r[5:]) + " |")
    lines += ["", "Czas = segmentacja jednego zdjęcia (bez wczytywania), przy kilku procesach naraz.",
              "Podgląd: `eksperymenty/podglad/*.jpg` (zielony = trafione, czerwony = nadmiarowe, "
              "niebieski = pominięte; po prawej powiększony wycinek)." if previews else
              "Szybki test nie zapisuje podglądów (nie nadpisuje tych z pełnej rundy)."]
    (OUT / f"{plik}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
