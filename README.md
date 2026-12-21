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

### Opcje segmentacji (dla `segment` i `evaluate`)

| opcja | domyślnie | znaczenie |
|---|---|---|
| `--method {blackhat,lines,combo}` | `combo` | `blackhat` – sam black-hat (pierwotna metoda), `lines` – sam detektor linii, `combo` – średnia obu |
| `--fov-pad` / `--no-fov-pad` | włączone | wypełnianie tła poza polem widzenia przed filtrowaniem (usuwa fałszywy pierścień na brzegu FOV) |
| `--opening` / `--no-opening` | wyłączone | otwarcie morfologiczne po binaryzacji (usuwa szum, ale też naczynia szerokości 1–2 px) |
| `--threshold-factor X` | 0.95 | mnożnik progu Otsu; mniej niż 1.0 łapie więcej (też cienkich) naczyń |
| `--clahe-clip X` | 3.0 | limit kontrastu CLAHE |
| `--kernel N` | ok. 1/40 boku obrazu | rozmiar elementu strukturalnego black-hat (px) |
| `--morph-scale X` | 1.0 | skala domknięcia/otwarcia i progu małych obiektów |
| `--min_obj X` | 0.0003 | najmniejszy zostawiany obiekt jako ułamek powierzchni obrazu |
| `--line-window N` | 0 (auto: 15 px na 565 px szerokości) | okno W detektora linii |
| `--line-max-width N` | 1000 | detektor linii liczony na obrazie zmniejszonym do N px szerokości (szybkość), odpowiedź skalowana z powrotem |
| `--vesselness [W]` | 0 (wył.) | waga filtra Frangiego 0..1 łączonego z black-hat; samo `--vesselness` = 0.3 |

### Opcje tylko dla `evaluate`

| opcja | domyślnie | znaczenie |
|---|---|---|
| `--out DIR` | `results` | folder wyników |
| `--limit N` | 0 (wszystkie) | tylko pierwsze N par |
| `--min-samples N` | 50 | ostrzeżenie, gdy par jest mniej |
| `--save-panels N` | 10 | ile pierwszych par dostaje panel podglądu |
| `--fov-only` | wył. | metryki tylko wewnątrz FOV (FOV jest erodowane, więc pomija też część naczyń GT przy brzegu – wynik wychodzi zawyżony; do porównań lepiej bez tej opcji) |

Ustawienia pierwotnej wersji programu (sam black-hat) odtwarza:
`--method blackhat --no-fov-pad --opening --threshold-factor 0.85`.

## Wyniki (181 par: HRF, DRIVE, CHASE, STARE; poprawione zdjęcia HRF `dr`)

| folder | metoda | Dice | IoU |
|---|---|---|---|
| `results/` | black-hat, CLAHE 2,0, próg 1,0 (pierwsza wersja) | 0,608 | 0,441 |
| `results-vesselness/` | black-hat + Frangi (waga 0,3), próg 0,85 | 0,636 | 0,470 |
| `results-improved/` | black-hat, próg 0,85 | 0,637 | 0,471 |
| `results-combo/` | black-hat + detektor linii, fov-pad, bez otwarcia, próg 0,95 (obecne domyślne) | **0,672** | **0,509** |

Wyniki według bazy (Dice / IoU):

| baza | `results-improved/` | `results-combo/` |
|---|---|---|
| HRF | 0,665 / 0,502 | 0,693 / 0,533 |
| DRIVE | 0,659 / 0,493 | 0,693 / 0,532 |
| CHASE | 0,640 / 0,472 | 0,678 / 0,514 |
| STARE | 0,607 / 0,440 | 0,643 / 0,480 |

Komendy, którymi powstały foldery:

```
python main.py evaluate --images retina-collected-dataset/retinal_images --gt retina-collected-dataset/masked_images --out results --method blackhat --no-fov-pad --opening --clahe-clip 2.0 --threshold-factor 1.0
python main.py evaluate --images retina-collected-dataset/retinal_images --gt retina-collected-dataset/masked_images --out results-vesselness --method blackhat --no-fov-pad --opening --threshold-factor 0.85 --vesselness
python main.py evaluate --images retina-collected-dataset/retinal_images --gt retina-collected-dataset/masked_images --out results-improved --method blackhat --no-fov-pad --opening --threshold-factor 0.85
python main.py evaluate --images retina-collected-dataset/retinal_images --gt retina-collected-dataset/masked_images --out results-combo
```

### Co sprawdzaliśmy, a nie pomogło
- Filtr Frangiego (po naprawie dla ciemnych naczyń): z black-hat prawie bez zmian (0,636 vs 0,637), z detektorem linii pogarsza.
- Progowanie z histerezą: wyraźnie gorzej.
- Zmniejszanie całych zdjęć przed segmentacją: pogarsza HRF.
- Inne wagi w `combo` (30–70% black-hat) i inne `--min_obj`: różnice pomijalne.

## Algorytm (klasyczne przekształcenia obrazów)
Obecna wersja (`--method combo`, domyślnie):
1. Kanał zielony (największy kontrast naczyń).
2. Maska pola widzenia (progowanie, największy obiekt, erozja brzegu).
3. Wypełnienie tła poza FOV średnią z sąsiedztwa, iteracyjnie (Soares i in. 2006) – bez tego brzeg FOV wygląda jak naczynie.
4. CLAHE + filtr Gaussa.
5. Transformacja black-hat (ciemne, cienkie struktury -> jasne).
6. Wieloskalowy detektor linii (Nguyen i in. 2013): 12 kierunków, długości linii L = 1, 3, …, W; odpowiedź = średnia po skalach.
7. Uśrednienie znormalizowanego black-hat i odpowiedzi detektora linii.
8. Binaryzacja metodą Otsu (w obrębie FOV) × `--threshold-factor`.
9. Usunięcie małych obiektów, domknięcie morfologiczne (bez otwarcia – zostają cienkie naczynia).

Pierwotna wersja (`--method blackhat`): kroki 1, 2, 4, 5, 8, a potem otwarcie/domknięcie morfologiczne i usunięcie małych obiektów.

## Metryki
- Dice = 2|X∩Y| / (|X|+|Y|)
- IoU = |X∩Y| / |X∪Y|

## Regulacja jakości

Domyślne ustawienia zostały zaktualizowane dla większej czułości:

- `--clahe-clip 3.0`
- `--threshold-factor 0.85` (dla `--method blackhat`; przy obecnej domyślnej metodzie `combo` – 0.95)
- `--morph-scale 1.0`

Mniej restrykcyjny próg (wartość poniżej `1.0`) zwykle zmniejsza liczbę pominiętych, cienkich naczyń.
Dodatkową wykrywacz wieloskalową można włączyć opcją `--vesselness`:

```
python main.py evaluate --images retina-collected-dataset/retinal_images --gt retina-collected-dataset/masked_images --out results-vesselness --vesselness --fov-only
```

Uwaga: od wprowadzenia metody `combo` ta komenda łączy Frangiego z `combo`, a `--fov-only` zawyża wynik.
Obecny folder `results-vesselness/` powstał komendą z sekcji „Wyniki” (black-hat + Frangi, bez `--fov-only`).