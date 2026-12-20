# Porównanie wariantów (szybki test: 4 obrazy, po jednym z każdej bazy, n = 4)

| wariant | Dice | IoU | zmiana Dice | czas śr. [s] | czas max [s] | Dice HRF | Dice DRIVE | Dice CHASE | Dice STARE |
|---|---|---|---|---|---|---|---|---|---|
| bazowy | 0.6796 | 0.5154 | +0.0000 | 0.6 | 2.0 | 0.724 | 0.676 | 0.675 | 0.643 |
| bazowy + fov-pad | 0.6886 | 0.5256 | +0.0090 | 4.9 | 17.4 | 0.726 | 0.687 | 0.679 | 0.663 |
| bazowy + fov-pad + frangi 0.3 | 0.6893 | 0.5261 | +0.0097 | 4.9 | 15.9 | 0.715 | 0.670 | 0.690 | 0.681 |
| linie, szer. 1000, próg 1.0 + fov-pad | 0.6965 | 0.5346 | +0.0169 | 1.6 | 3.0 | 0.687 | 0.683 | 0.729 | 0.688 |
| linie, szer. 1000, próg 1.0 + fov-pad + frangi 0.3 | 0.6635 | 0.4976 | -0.0161 | 1.7 | 2.6 | 0.642 | 0.615 | 0.715 | 0.682 |
| combo, próg 0.85 + fov-pad | 0.7174 | 0.5599 | +0.0378 | 4.7 | 14.7 | 0.749 | 0.736 | 0.700 | 0.685 |
| combo, próg 1.0 + fov-pad | 0.7022 | 0.5414 | +0.0226 | 4.8 | 14.9 | 0.724 | 0.670 | 0.713 | 0.701 |
| combo, próg 1.15 + fov-pad | 0.6578 | 0.4912 | -0.0217 | 4.8 | 15.4 | 0.672 | 0.594 | 0.681 | 0.685 |

Czas = segmentacja jednego zdjęcia (bez wczytywania), przy kilku procesach naraz.
Szybki test nie zapisuje podglądów (nie nadpisuje tych z pełnej rundy).
