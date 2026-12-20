# Porównanie wariantów (szybki test: 4 obrazy, po jednym z każdej bazy, n = 4)

| wariant | Dice | IoU | zmiana Dice | czas śr. [s] | czas max [s] | Dice HRF | Dice DRIVE | Dice CHASE | Dice STARE |
|---|---|---|---|---|---|---|---|---|---|
| bazowy | 0.6796 | 0.5154 | +0.0000 | 0.7 | 2.2 | 0.724 | 0.676 | 0.675 | 0.643 |
| bazowy + fov-pad | 0.6886 | 0.5256 | +0.0090 | 4.6 | 16.2 | 0.726 | 0.687 | 0.679 | 0.663 |
| linie, szer. 1000, próg 0.85 | 0.6411 | 0.4748 | -0.0384 | 1.5 | 3.0 | 0.683 | 0.719 | 0.581 | 0.581 |
| linie, szer. 1000, próg 0.85 + fov-pad | 0.6947 | 0.5330 | +0.0151 | 1.6 | 2.5 | 0.713 | 0.735 | 0.670 | 0.661 |
| linie, szer. 1000, próg 1.0 | 0.6591 | 0.4921 | -0.0205 | 1.0 | 1.8 | 0.679 | 0.688 | 0.653 | 0.616 |
| linie, szer. 1000, próg 1.0 + fov-pad | 0.6965 | 0.5346 | +0.0169 | 1.4 | 2.4 | 0.687 | 0.683 | 0.729 | 0.688 |

Czas = segmentacja jednego zdjęcia (bez wczytywania), przy kilku procesach naraz.
Szybki test nie zapisuje podglądów (nie nadpisuje tych z pełnej rundy).
