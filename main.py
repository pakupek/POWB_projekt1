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


def frangi_vesselness(gray, fov, scales=(1.0, 2.0, 3.0, 4.0), beta=0.5):
    """Filtr Frangiego dla CIEMNYCH naczyń na jasnym tle (wieloskalowa analiza hesjanu).

    Wartości własne hesjanu: |l1| <= |l2|. Przekrój ciemnego naczynia ma l2 > 0
    (jasne tło po obu stronach), a wzdłuż naczynia l1 ~ 0.
    Rb = l1/l2 (kształt: linia vs plama), S = sqrt(l1^2 + l2^2) (siła struktury),
    c = połowa maksymalnego S w danej skali (jak w pracy Frangi i in., 1998).
    Zwraca odpowiedź w zakresie 0..1 (0 poza FOV).
    """
    g = gray.astype(np.float32) / 255.0
    response = np.zeros_like(g)
    for sigma in scales:
        sm = cv2.GaussianBlur(g, (0, 0), sigma)
        # druga pochodna z normalizacją skali (sigma^2), żeby skale były porównywalne
        dxx = cv2.Sobel(sm, cv2.CV_32F, 2, 0, ksize=3) * sigma ** 2
        dyy = cv2.Sobel(sm, cv2.CV_32F, 0, 2, ksize=3) * sigma ** 2
        dxy = cv2.Sobel(sm, cv2.CV_32F, 1, 1, ksize=3) * sigma ** 2

        tmp = np.sqrt((dxx - dyy) ** 2 + 4 * dxy ** 2)
        mu1 = 0.5 * (dxx + dyy + tmp)
        mu2 = 0.5 * (dxx + dyy - tmp)
        swap = np.abs(mu1) > np.abs(mu2)          # sortowanie po module
        l1 = np.where(swap, mu2, mu1)
        l2 = np.where(swap, mu1, mu2)

        rb2 = (l1 / (l2 + 1e-10)) ** 2
        s2 = l1 ** 2 + l2 ** 2
        c = 0.5 * np.sqrt(s2[fov].max()) + 1e-10
        v = np.exp(-rb2 / (2 * beta ** 2)) * (1 - np.exp(-s2 / (2 * c ** 2)))
        v[l2 <= 0] = 0                              # tylko ciemne struktury
        response = np.maximum(response, v)
    response[~fov] = 0
    return response / (response.max() + 1e-10)


def line_kernels(length, n_angles=12):
    """Jądra uśredniające wzdłuż odcinka danej długości w n_angles kierunkach (co 15 stopni)."""
    ks = []
    c = length // 2
    for i in range(n_angles):
        a = np.pi * i / n_angles
        dx, dy = np.cos(a) * c, -np.sin(a) * c
        k = np.zeros((length, length), np.float32)
        cv2.line(k, (round(c - dx), round(c - dy)), (round(c + dx), round(c + dy)), 1.0, 1)
        ks.append(k / k.sum())
    return ks


def line_detector(g, fov, window):
    """Wieloskalowy detektor linii (Nguyen i in., 2013, Pattern Recognition 46).

    Na odwróconym kanale zielonym (naczynia jasne): dla każdej długości odcinka L = 1, 3, ..., W
    R_L = max po 12 kierunkach (średnia wzdłuż odcinka) - średnia w oknie W x W.
    Każde R_L i sam odwrócony obraz są standaryzowane (średnia 0, odchylenie 1 w FOV)
    i uśredniane - krótkie odcinki dają dokładne krawędzie, długie odporność na szum.
    """
    inv = 255.0 - g.astype(np.float32)
    std = lambda x: (x - x[fov].mean()) / (x[fov].std() + 1e-10)
    win_mean = cv2.blur(inv, (window, window))
    acc = std(inv)
    lengths = list(range(1, window + 1, 2))
    for L in lengths:
        if L == 1:
            r = inv - win_mean
        else:
            r = np.max([cv2.filter2D(inv, -1, k) for k in line_kernels(L)], axis=0) - win_mean
        acc += std(r)
    acc /= len(lengths) + 1
    acc[~fov] = acc[fov].min()
    return acc


def pad_outside_fov(img, fov, width):
    """Iteracyjne „rozlanie” obrazu poza pole widzenia (Soares i in., 2006, IEEE TMI 25).

    W każdym kroku piksele tuż za brzegiem dostają średnią znanych sąsiadów (okno 3x3),
    warstwa po warstwie, aż do szerokości `width`; dalsze tło - średnia z FOV.
    Dzięki temu brzeg FOV nie tworzy sztucznej krawędzi, którą filtry biorą za naczynie.
    """
    out = img.astype(np.float32).copy()
    known = fov.astype(np.float32)
    out[~fov] = 0
    for _ in range(width):
        s = cv2.blur(out * known, (3, 3))
        c = cv2.blur(known, (3, 3))
        new = (known == 0) & (c > 0)
        if not new.any():
            break
        out[new] = s[new] / c[new]
        known[new] = 1
    out[known == 0] = img[fov].mean()
    return np.clip(out, 0, 255).astype(np.uint8)


def norm01(x, fov, p=99.5):
    """Skalowanie do 0..1 względem percentyla wewnątrz FOV (odporne na pojedyncze jasne piksele)."""
    x = x.astype(np.float32)
    hi = np.percentile(x[fov], p) + 1e-10
    return np.clip(x / hi, 0, 1)


def hysteresis(strong, weak):
    """Zostawia słabe piksele tylko wtedy, gdy ich spójny obszar zawiera choć jeden silny piksel."""
    n, lab = cv2.connectedComponents(weak.astype(np.uint8), connectivity=8)
    keep = np.zeros(n, dtype=bool)
    keep[np.unique(lab[strong & weak])] = True
    keep[0] = False
    return keep[lab]


def segment_vessels(rgb, work_width=0, **kw):
    """Zwraca (maska naczyń, maska FOV) w rozdzielczości wejściowej.

    work_width > 0: obraz szerszy niż work_width jest najpierw zmniejszany do tej szerokości
    (te same parametry filtrów działają wtedy podobnie dla zdjęć 565 px i 3504 px),
    a wynikowa maska jest powiększana z powrotem.
    """
    h, w = rgb.shape[:2]
    if not work_width or w <= work_width:
        return _segment(rgb, **kw)
    s = work_width / w
    small = cv2.resize(rgb, (work_width, round(h * s)), interpolation=cv2.INTER_AREA)
    mask, fov = _segment(small, **kw)
    up = lambda m: cv2.resize(m.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR) > 0.5
    return up(mask) & up(fov), up(fov)


def _segment(
    rgb,
    kernel=None,
    min_obj=0.0003,
    clahe_clip=3.0,
    threshold_factor=0.85,
    morph_scale=1.0,
    vesselness=0.0,
    hyst_low=0.0,
    no_open=False,
    method="blackhat",
    line_window=0,
    fov_pad=False,
    line_max_width=0,
    combo_lines=0.5,
):
    h, w = rgb.shape[:2]
    fov = get_fov(rgb)

    # 1. kanał zielony; tło poza FOV zastąpione średnią (brak sztucznych krawędzi)
    g = rgb[:, :, 1].copy()
    if fov_pad and fov.any():
        # rozlanie obrazu na pas szerokości ~1/20 boku (więcej niż okna filtrów)
        g = pad_outside_fov(g, fov, round(max(h, w) / 20))
    else:
        g[~fov] = int(g[fov].mean()) if fov.any() else int(g.mean())

    # 2. CLAHE + rozmycie Gaussa (redukcja szumu)
    g = cv2.createCLAHE(clipLimit=clahe_clip, tileGridSize=(8, 8)).apply(g)
    g = cv2.GaussianBlur(g, (5, 5), 0)

    # 3. detektor naczyń: black-hat, detektor linii albo ich średnia (combo)
    if method in ("lines", "combo"):
        # detektor linii; okno 15 px dla zdjęcia 565 px (jak w publikacji);
        # line_max_width > 0: liczony na zmniejszonym obrazie (szybciej), odpowiedź powiększana z powrotem
        if line_max_width and w > line_max_width:
            s = line_max_width / w
            size = (line_max_width, round(h * s))
            gs = cv2.resize(g, size, interpolation=cv2.INTER_AREA)
            fs = cv2.resize(fov.astype(np.uint8), size, interpolation=cv2.INTER_NEAREST) > 0
            win = line_window or odd(15 * max(size) / 565)
            lr = cv2.resize(line_detector(gs, fs, win), (w, h), interpolation=cv2.INTER_LINEAR)
        else:
            win = line_window or odd(15 * max(h, w) / 565)
            lr = line_detector(g, fov, win)
        lo, hi = np.percentile(lr[fov], [1, 99.5])
        lines_u8 = (np.clip((lr - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)
    if method in ("blackhat", "combo"):
        # black-hat: domknięcie(obraz) - obraz  -> ciemne naczynia stają się jasne
        k = kernel or odd(max(h, w) / 40)
        bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, ellipse(k))
        bh = cv2.GaussianBlur(bh, (3, 3), 0)
    if method == "lines":
        bh = lines_u8
    elif method == "combo":
        # obie odpowiedzi w skali 0..1 (względem percentyla w FOV) i średnia ważona;
        # combo_lines = udział detektora linii (0.5 = po równo)
        bh = (np.clip((1 - combo_lines) * norm01(bh, fov) + combo_lines * lines_u8 / 255.0, 0, 1)
              * 255).astype(np.uint8)

    # 3a. (opcjonalnie) połączenie z filtrem Frangiego: vesselness = waga 0..1
    if vesselness > 0:
        # skale dobrane do zdjęcia ok. 700 px szerokości i przeskalowane do rzeczywistego rozmiaru
        f = max(h, w) / 700
        v = frangi_vesselness(g, fov, scales=tuple(max(0.7, s * f) for s in (1.0, 2.0, 3.0, 4.0)))
        score = (1 - vesselness) * norm01(bh, fov) + vesselness * v
        bh = (np.clip(score, 0, 1) * 255).astype(np.uint8)

    # 4. binaryzacja Otsu (próg liczony tylko z pikseli wewnątrz FOV)
    thr, _ = cv2.threshold(bh[fov].reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    adjusted_thr = thr * threshold_factor
    mask = (bh > adjusted_thr) & fov
    # 4a. (opcjonalnie) histereza: słabsze piksele (> hyst_low * próg) zostają,
    #     jeśli łączą się z pewnymi pikselami naczyń - ratuje cienkie końcówki naczyń
    if hyst_low > 0:
        mask = hysteresis(mask, (bh > adjusted_thr * hyst_low) & fov)

    # 5. czyszczenie: otwarcie (opcjonalne - usuwa też naczynia o szerokości 1-2 px)
    #    + usunięcie małych obiektów + domknięcie
    morph_k = odd(round(3 * morph_scale))
    mask = mask.astype(np.uint8)
    if not no_open:
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, ellipse(morph_k))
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
def seg_params(a):
    """Parametry segmentacji z linii poleceń (wspólne dla segment i evaluate)."""
    return dict(
        kernel=a.kernel,
        min_obj=a.min_obj,
        clahe_clip=a.clahe_clip,
        threshold_factor=a.threshold_factor,
        morph_scale=a.morph_scale,
        vesselness=a.vesselness,
        hyst_low=a.hyst_low,
        no_open=a.no_open,
        work_width=a.work_width,
        method=a.method,
        line_window=a.line_window,
        fov_pad=a.fov_pad,
        line_max_width=a.line_max_width,
        combo_lines=a.combo_lines,
    )


def cmd_segment(a):
    mask, _ = segment_vessels(read_rgb(a.input), **seg_params(a))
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
        pred, fov = segment_vessels(rgb, **seg_params(a))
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
        sp.add_argument("--vesselness", type=float, nargs="?", const=0.3, default=0.0,
                        help="waga filtra Frangiego 0..1 łączonego z black-hat (samo --vesselness = 0.3; 0 = wyłączony)")
        sp.add_argument("--hyst-low", type=float, default=0.0,
                        help="próg dolny histerezy jako ułamek progu (np. 0.6); 0 = bez histerezy")
        sp.add_argument("--no-open", action="store_true",
                        help="bez otwarcia morfologicznego (zachowuje naczynia szerokości 1-2 px)")
        sp.add_argument("--method", choices=["blackhat", "lines", "combo"], default="blackhat",
                        help="detektor naczyń: blackhat (transformacja black-hat), lines "
                             "(wieloskalowy detektor linii, Nguyen i in. 2013) albo combo (średnia obu)")
        sp.add_argument("--combo-lines", type=float, default=0.5,
                        help="dla --method combo: udział detektora linii 0..1 (reszta to black-hat); 0.5 = po równo")
        sp.add_argument("--line-max-width", type=int, default=0,
                        help="detektor linii liczony na obrazie zmniejszonym do tej szerokości "
                             "(np. 1000; na pełnym HRF trwa ok. 1 min); 0 = pełna rozdzielczość")
        sp.add_argument("--line-window", type=int, default=0,
                        help="okno detektora linii w px (domyślnie 15 px na każde 565 px boku obrazu)")
        sp.add_argument("--fov-pad", action="store_true",
                        help="tło poza polem widzenia wypełniane iteracyjnie średnią sąsiadów (Soares 2006) "
                             "zamiast jedną średnią - usuwa fałszywe naczynia na brzegu FOV")
        sp.add_argument("--work-width", type=int, default=0,
                        help="szerokość robocza: szersze zdjęcia są zmniejszane przed segmentacją (np. 1000); 0 = bez zmian")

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