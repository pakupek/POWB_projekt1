# Porównanie wariantów (szybki test: 4 obrazy, po jednym z każdej bazy, n = 4)

| wariant | Dice | IoU | zmiana Dice | czas śr. [s] | czas max [s] | Dice HRF | Dice DRIVE | Dice CHASE | Dice STARE |
|---|---|---|---|---|---|---|---|---|---|
| bazowy | 0.6796 | 0.5154 | +0.0000 | 0.7 | 2.0 | 0.724 | 0.676 | 0.675 | 0.643 |
| frangi 0.3 | 0.6774 | 0.5126 | -0.0022 | 1.9 | 4.5 | 0.713 | 0.657 | 0.683 | 0.657 |
| detektor linii | 0.6536 | 0.4897 | -0.0260 | 15.3 | 56.7 | 0.733 | 0.719 | 0.581 | 0.581 |

Czas = segmentacja jednego zdjęcia (bez wczytywania), przy kilku procesach naraz.
Szybki test nie zapisuje podglądów (nie nadpisuje tych z pełnej rundy).
