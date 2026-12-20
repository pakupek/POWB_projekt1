# Ekstrakcja naczyń krwionośnych dna oka (Dice / IoU)

## Instalacja
Wymagany Python 3.10+.

Wariant z `uv` (szybszy):

```bash
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

Wariant ze zwykłym `pip`:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Dane
Zbiór z Kaggle: https://www.kaggle.com/datasets/samriddhabasu464/retina-image-dataset
Wskaż foldery ze zdjęciami i maskami ground truth. Pliki są parowane po nazwie (bez rozszerzenia)
lub po pierwszej liczbie w nazwie (np. `21_training.tif` <-> `21_manual1.gif`).

## Użycie
```
python main.py segment  --input oko.jpg --output wynik.png
python main.py evaluate --images retina-collected-dataset/retinal_images --gt retina-collected-dataset/masked_images --out results
```
Wyniki: `results/results.csv` (per obraz + MEAN/STD), `results/masks/`, `results/panels/`
(oryginał | GT | predykcja | nakładka: zielony=TP, czerwony=FP, niebieski=FN).
Opcja `--fov-only` liczy metryki tylko wewnątrz pola widzenia.

## Algorytm (klasyczne przekształcenia obrazów)
1. Kanał zielony (największy kontrast naczyń).
2. Maska pola widzenia (progowanie, największy obiekt, erozja brzegu).
3. CLAHE + filtr Gaussa.
4. Transformacja black-hat (ciemne, cienkie struktury -> jasne).
5. Binaryzacja metodą Otsu (w obrębie FOV).
6. Otwarcie/domknięcie morfologiczne, usunięcie małych obiektów.

## Metryki
- Dice = 2|X∩Y| / (|X|+|Y|)
- IoU = |X∩Y| / |X∪Y|

## Regulacja jakości

Domyślne ustawienia zostały zaktualizowane dla większej czułości:

- `--clahe-clip 3.0`
- `--threshold-factor 0.85`
- `--morph-scale 1.0`

Mniej restrykcyjny próg (wartość poniżej `1.0`) zwykle zmniejsza liczbę pominiętych, cienkich naczyń.
Dodatkową wykrywacz wieloskalową można włączyć opcją `--vesselness`:

```
python main.py evaluate --images retina-collected-dataset/retinal_images --gt retina-collected-dataset/masked_images --out results-vesselness --vesselness --fov-only
```