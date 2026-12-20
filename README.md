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

Poprawka danych: w zbiorze z Kaggle zdjęcia HRF `01_dr.jpg`–`15_dr.jpg` są kopiami zdjęć `NN_g.jpg`
(`01_dr` – kopią `01_h`), więc maski `NN_dr` nie pasowały do zdjęć (Dice ok. 0,07; odbicie ani obrót nie pomagały –
maski pochodzą od innego oka). Podmieniliśmy je na oryginały z bazy HRF
(https://www5.cs.fau.de/research/data/fundus-images/, plik `diabetic_retinopathy.zip`); maski zostały bez zmian.
Po poprawce (domyślne parametry, 181 par): średnie Dice 0,604 → 0,637, IoU 0,450 → 0,471.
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

Opcje segmentacji (dla `segment` i `evaluate`):

| opcja | domyślnie | znaczenie |
|---|---|---|
| `--kernel N` | ok. 1/40 boku obrazu | rozmiar elementu strukturalnego black-hat (px) |
| `--min_obj X` | 0.0003 | najmniejszy zostawiany obiekt jako ułamek powierzchni obrazu |
| `--clahe-clip X` | 3.0 | limit kontrastu CLAHE |
| `--threshold-factor X` | 0.85 | mnożnik progu Otsu; < 1 łapie więcej (też cienkich) naczyń |
| `--morph-scale X` | 1.0 | skala otwarcia/domknięcia i progu małych obiektów |
| `--vesselness [W]` | 0 (wył.) | waga filtra Frangiego 0..1 łączonego z black-hat; samo `--vesselness` = 0.3 |
| `--hyst-low X` | 0 (wył.) | próg dolny histerezy jako ułamek progu (np. 0.8) |
| `--no-open` | wył. | bez otwarcia morfologicznego (zostawia naczynia szerokości 1–2 px) |
| `--work-width N` | 0 (wył.) | szersze zdjęcia są zmniejszane do N px przed segmentacją |

Opcje tylko dla `evaluate`:

| opcja | domyślnie | znaczenie |
|---|---|---|
| `--out DIR` | `results` | folder wyników |
| `--limit N` | 0 (wszystkie) | tylko pierwsze N par |
| `--min-samples N` | 50 | ostrzeżenie, gdy par jest mniej |
| `--save-panels N` | 10 | ile pierwszych par dostaje panel podglądu |
| `--fov-only` | wył. | metryki tylko wewnątrz FOV (FOV jest erodowane, więc pomija też część naczyń GT przy brzegu – wynik wychodzi nieco wyższy) |

Porównanie wielu wariantów naraz: `python eksperymenty.py` (opis w nagłówku skryptu; wyniki w `eksperymenty/`).

### Skąd są foldery z wynikami
`results/` – ustawienia z pierwszej wersji programu:
```
python main.py evaluate --images retina-collected-dataset/retinal_images --gt retina-collected-dataset/masked_images --out results --clahe-clip 2.0 --threshold-factor 1.0
```
`results-improved/` – obecne ustawienia domyślne:
```
python main.py evaluate --images retina-collected-dataset/retinal_images --gt retina-collected-dataset/masked_images --out results-improved
```
`results-vesselness/` – komenda z sekcji „Regulacja jakości” niżej.

`results/` i `results-vesselness/` liczono jeszcze na błędnych zdjęciach HRF `dr` (zob. „Poprawka danych”),
a `results-vesselness/` także starą wersją filtra Frangiego – ponowne uruchomienie tych komend da teraz inne wyniki.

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
Dodatkową wykrywacz wieloskalową można włączyć opcją `--vesselness` (filtr Frangiego; od poprawki działa
na ciemnych naczyniach, a liczba po opcji to waga, np. `--vesselness 0.5`):

```
python main.py evaluate --images retina-collected-dataset/retinal_images --gt retina-collected-dataset/masked_images --out results-vesselness --vesselness --fov-only
```