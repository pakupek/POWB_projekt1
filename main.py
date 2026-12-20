#!/usr/bin/env python3
"""
Ekstrakcja naczyń krwionośnych z kolorowych zdjęć dna oka (proste, klasyczne metody)
+ ocena względem ground truth metrykami Dice i IoU.

Potok przetwarzania:
  1. kanał zielony (naczynia mają w nim największy kontrast)
  2. maska pola widzenia (FOV) - usunięcie czarnego tła
  3. CLAHE (wyrównanie histogramu) + filtr Gaussa
  4. transformacja black-hat (wydobywa ciemne, cienkie struktury)
  5. binaryzacja metodą Otsu
  6. operacje morfologiczne + usunięcie małych obiektów

Użycie:
  python retina_vessels.py segment  --input oko.jpg --output wynik.png
  python retina_vessels.py evaluate --images data/images --gt data/masks --out results
"""
import argparse
import csv
import re
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

IMG_EXT = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".ppm"}


# ------------------------------------------------------------------ wejście/wyjście
def read_rgb(path):
    return np.array(Image.open(path).convert("RGB"))


def read_mask(path):
    return np.array(Image.open(path).convert("L")) > 127  # działa też dla .gif


def list_images(folder):
    return sorted(p for p in Path(folder).rglob("*") if p.suffix.lower() in IMG_EXT)


def pair_files(images_dir, gt_dir):
    """Paruje zdjęcia z maskami po nazwie albo po pierwszej liczbie w nazwie
    (np. 21_training.tif <-> 21_manual1.gif)."""
    by_stem, by_num = {}, {}
    for g in list_images(gt_dir):
        by_stem.setdefault(g.stem.lower(), g)
        m = re.search(r"\d+", g.stem)
        if m:
            by_num.setdefault(int(m.group()), []).append(g)
    pairs = []
    for im in list_images(images_dir):
        g = by_stem.get(im.stem.lower())
        if g is None:
            m = re.search(r"\d+", im.stem)
            cand = by_num.get(int(m.group()), []) if m else []
            g = cand[0] if len(cand) == 1 else None
        if g is not None:
            pairs.append((im, g))
    return pairs


# ------------------------------------------------------------------ metryki
def dice_score(pred, gt):
    """Dice = 2|X∩Y| / (|X|+|Y|)"""
    pred, gt = pred.astype(bool), gt.astype(bool)
    s = pred.sum() + gt.sum()
    return 1.0 if s == 0 else float(2 * np.logical_and(pred, gt).sum() / s)


def iou_score(pred, gt):
    """IoU = |X∩Y| / |X∪Y|"""
    pred, gt = pred.astype(bool), gt.astype(bool)
    u = np.logical_or(pred, gt).sum()
    return 1.0 if u == 0 else float(np.logical_and(pred, gt).sum() / u)


# ------------------------------------------------------------------ segmentacja
def odd(k):
    k = max(3, int(k))
    return k if k % 2 else k + 1


def ellipse(k):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))


def get_fov(rgb):
    """Maska pola widzenia: próg jasności, największy obiekt, wypełnienie, erozja brzegu."""
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    mask = (gray > 15).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, ellipse(odd(max(gray.shape) * 0.02)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask)
    if n > 1:
        mask = (lab == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(mask)
    cv2.drawContours(filled, cnts, -1, 1, thickness=-1)
    filled = cv2.erode(filled, ellipse(odd(max(gray.shape) * 0.04)))  # odcięcie krawędzi
    return filled.astype(bool)


def frangi_vesselness(gray, scales=(1.0, 1.5, 2.5, 4.0)):
    """Przybliżenie odpowiedzi Frangi dla ciemnych, tubularnych naczyń."""
    gray = cv2.normalize(gray, None, 0, 1, cv2.NORM_MINMAX, cv2.CV_32F)
    response = np.zeros_like(gray)

    for sigma in scales:
        smoothed = cv2.GaussianBlur(gray, (0, 0), sigma)
        dxx = cv2.Sobel(smoothed, cv2.CV_32F, 2, 0, ksize=3) * (sigma ** 2)
        dyy = cv2.Sobel(smoothed, cv2.CV_32F, 0, 2, ksize=3) * (sigma ** 2)
        dxy = cv2.Sobel(smoothed, cv2.CV_32F, 1, 1, ksize=3) * (sigma ** 2)

        trace = dxx + dyy
        discriminant = np.sqrt(np.maximum((dxx - dyy) ** 2 + 4 * dxy ** 2, 0))
        lambda1 = 0.5 * (trace - discriminant)
        lambda2 = 0.5 * (trace + discriminant)
        lambda1, lambda2 = np.minimum(lambda1, lambda2), np.maximum(lambda1, lambda2)

        rb = (lambda1 / (np.abs(lambda2) + 1e-6)) ** 2
        s = dxx ** 2 + 2 * dxy ** 2 + dyy ** 2
        beta = 0.5
        c = 15.0
        vessel = np.exp(-rb / (2 * beta ** 2)) * (1 - np.exp(-s / (2 * c ** 2)))
        vessel[(lambda2 >= 0)] = 0
        response = np.maximum(response, vessel)

    return cv2.normalize(response, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)


def segment_vessels(
    rgb,
    kernel=None,
    min_obj=0.0003,
    clahe_clip=3.0,
    threshold_factor=0.85,
    morph_scale=1.0,
    use_vesselness=False,
):
    """Zwraca (maska naczyń, maska FOV)."""
    h, w = rgb.shape[:2]
    fov = get_fov(rgb)

    # 1. kanał zielony; tło poza FOV zastąpione średnią (brak sztucznych krawędzi)
    g = rgb[:, :, 1].copy()
    g[~fov] = int(g[fov].mean()) if fov.any() else int(g.mean())

    # 2. CLAHE + rozmycie Gaussa (redukcja szumu)
    g = cv2.createCLAHE(clipLimit=clahe_clip, tileGridSize=(8, 8)).apply(g)
    g = cv2.GaussianBlur(g, (5, 5), 0)

    # 3. black-hat: domknięcie(obraz) - obraz  -> ciemne naczynia stają się jasne
    k = kernel or odd(max(h, w) / 40)
    bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, ellipse(k))
    bh = cv2.GaussianBlur(bh, (3, 3), 0)

    if use_vesselness:
        vesselness = frangi_vesselness(g)
        bh = cv2.addWeighted(bh, 0.72, vesselness, 0.28, 0)

    # 4. binaryzacja Otsu (próg liczony tylko z pikseli wewnątrz FOV)
    thr, _ = cv2.threshold(bh[fov].reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    adjusted_thr = thr * threshold_factor
    mask = (bh > adjusted_thr) & fov

    # 5. czyszczenie: otwarcie + usunięcie małych obiektów + domknięcie
    morph_k = odd(round(3 * morph_scale))
    mask = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_OPEN, ellipse(morph_k))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    keep = np.zeros(n, dtype=bool)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= max(10, min_obj * morph_scale * h * w)
    mask = cv2.morphologyEx(
        keep[lab].astype(np.uint8),
        cv2.MORPH_CLOSE,
        ellipse(morph_k),
    )
    return mask.astype(bool) & fov, fov


# ------------------------------------------------------------------ wizualizacja
def make_panel(rgb, gt, pred):
    """oryginał | GT | predykcja | nakładka (zielony=TP, czerwony=FP, niebieski=FN)"""
    ov = np.zeros_like(rgb)
    ov[pred & gt] = (0, 255, 0)
    ov[pred & ~gt] = (255, 0, 0)
    ov[~pred & gt] = (0, 0, 255)
    to3 = lambda m: np.repeat((m.astype(np.uint8) * 255)[:, :, None], 3, axis=2)
    return np.hstack([rgb, to3(gt), to3(pred), ov])


# ------------------------------------------------------------------ CLI
def cmd_segment(a):
    mask, _ = segment_vessels(
        read_rgb(a.input),
        a.kernel,
        a.min_obj,
        a.clahe_clip,
        a.threshold_factor,
        a.morph_scale,
        a.vesselness,
    )
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(mask.astype(np.uint8) * 255).save(a.output)
    print(f"Zapisano: {a.output} (naczynia: {mask.mean() * 100:.1f}% pikseli)")


def cmd_evaluate(a):
    pairs = pair_files(a.images, a.gt)
    if not pairs:
        sys.exit("Nie znaleziono par zdjęcie/ground truth - sprawdź ścieżki i nazwy plików.")
    if a.limit:
        pairs = pairs[: a.limit]
    if len(pairs) < a.min_samples:
        print(f"UWAGA: tylko {len(pairs)} par (wymagane >= {a.min_samples}).", file=sys.stderr)

    out = Path(a.out)
    (out / "masks").mkdir(parents=True, exist_ok=True)
    (out / "panels").mkdir(parents=True, exist_ok=True)

    rows = []
    for i, (im_p, gt_p) in enumerate(pairs, 1):
        rgb, gt = read_rgb(im_p), read_mask(gt_p)
        if gt.shape != rgb.shape[:2]:
            gt = cv2.resize(gt.astype(np.uint8), (rgb.shape[1], rgb.shape[0]),
                            interpolation=cv2.INTER_NEAREST) > 0
        pred, fov = segment_vessels(
            rgb,
            a.kernel,
            a.min_obj,
            a.clahe_clip,
            a.threshold_factor,
            a.morph_scale,
            a.vesselness,
        )
        ep, eg = (pred[fov], gt[fov]) if a.fov_only else (pred, gt)
        d, j = dice_score(ep, eg), iou_score(ep, eg)
        rows.append((im_p.name, gt_p.name, d, j))
        print(f"[{i:3d}/{len(pairs)}] {im_p.name:35s} Dice={d:.4f}  IoU={j:.4f}")
        Image.fromarray(pred.astype(np.uint8) * 255).save(out / "masks" / f"{im_p.stem}.png")
        if i <= a.save_panels:
            Image.fromarray(make_panel(rgb, gt, pred)).save(out / "panels" / f"{im_p.stem}.jpg")

    dice = np.array([r[2] for r in rows])
    iou = np.array([r[3] for r in rows])
    with open(out / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["image", "ground_truth", "dice", "iou"])
        w.writerows(rows)
        w.writerow(["MEAN", "", f"{dice.mean():.6f}", f"{iou.mean():.6f}"])
        w.writerow(["STD", "", f"{dice.std():.6f}", f"{iou.std():.6f}"])

    print("\n" + "=" * 60)
    print(f"Liczba próbek : {len(rows)}")
    print(f"Średnie Dice  : {dice.mean():.4f} (± {dice.std():.4f})")
    print(f"Średnie IoU   : {iou.mean():.4f} (± {iou.std():.4f})")
    print(f"Wyniki zapisano w: {out / 'results.csv'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--kernel", type=int, help="rozmiar elementu black-hat (domyślnie ~1/40 boku obrazu)")
        sp.add_argument("--min_obj", type=float, default=0.0003, help="min. rozmiar obiektu (ułamek obrazu)")
        sp.add_argument("--clahe-clip", type=float, default=3.0, help="limit kontrastu CLAHE")
        sp.add_argument("--threshold-factor", type=float, default=0.85, help="mnożnik progu Otsu; mniej niż 1.0 ujmuje więcej naczyń")
        sp.add_argument("--morph-scale", type=float, default=1.0, help="skalowanie operacji morfologicznych")
        sp.add_argument("--vesselness", action="store_true", help="połącz black-hat z wieloskalową odpowiedzią Frangi")

    s = sub.add_parser("segment", help="segmentacja jednego zdjęcia")
    s.add_argument("--input", required=True)
    s.add_argument("--output", required=True)
    common(s)
    s.set_defaults(func=cmd_segment)

    e = sub.add_parser("evaluate", help="ewaluacja na zbiorze: średnie Dice i IoU")
    e.add_argument("--images", required=True)
    e.add_argument("--gt", required=True)
    e.add_argument("--out", default="results")
    e.add_argument("--limit", type=int, default=0)
    e.add_argument("--min-samples", type=int, default=50)
    e.add_argument("--save-panels", type=int, default=10)
    e.add_argument("--fov-only", action="store_true", help="metryki tylko wewnątrz FOV")
    common(e)
    e.set_defaults(func=cmd_evaluate)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()