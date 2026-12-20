# Porównanie wariantów (część strojeniowa: co 3. para, n = 61)

| wariant | Dice | IoU | zmiana Dice | czas śr. [s] | czas max [s] | Dice HRF | Dice DRIVE | Dice CHASE | Dice STARE |
|---|---|---|---|---|---|---|---|---|---|
| bazowy | 0.6334 | 0.4666 | +0.0000 | 1.1 | 4.9 | 0.601 | 0.676 | 0.644 | 0.632 |
| bazowy + fov-pad | 0.6441 | 0.4781 | +0.0106 | 6.3 | 25.4 | 0.603 | 0.680 | 0.646 | 0.660 |
| linie, szer. 1000, próg 0.85 | 0.5679 | 0.4028 | -0.0655 | 2.1 | 3.4 | 0.512 | 0.718 | 0.582 | 0.544 |
| linie, szer. 1000, próg 0.85 + fov-pad | 0.6176 | 0.4543 | -0.0158 | 2.8 | 5.4 | 0.554 | 0.730 | 0.655 | 0.591 |
| linie, szer. 1000, próg 1.0 | 0.6004 | 0.4336 | -0.0330 | 2.1 | 3.6 | 0.575 | 0.672 | 0.637 | 0.559 |
| linie, szer. 1000, próg 1.0 + fov-pad | 0.6445 | 0.4805 | +0.0111 | 2.8 | 4.9 | 0.607 | 0.667 | 0.696 | 0.616 |

Czas = segmentacja jednego zdjęcia (bez wczytywania), przy kilku procesach naraz.
Podgląd: `eksperymenty/podglad/*.jpg` (zielony = trafione, czerwony = nadmiarowe, niebieski = pominięte; po prawej powiększony wycinek).
