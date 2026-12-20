# Porównanie wariantów (część strojeniowa: co 3. para, n = 61)

| wariant | Dice | IoU | zmiana Dice | czas śr. [s] | czas max [s] | Dice HRF | Dice DRIVE | Dice CHASE | Dice STARE |
|---|---|---|---|---|---|---|---|---|---|
| bazowy | 0.6334 | 0.4666 | +0.0000 | 1.1 | 5.3 | 0.601 | 0.676 | 0.644 | 0.632 |
| frangi 0.3 | 0.6363 | 0.4693 | +0.0028 | 2.5 | 10.9 | 0.622 | 0.655 | 0.648 | 0.629 |
| linie, szer. 1000, próg 0.85 | 0.5679 | 0.4028 | -0.0655 | 2.1 | 3.9 | 0.512 | 0.718 | 0.582 | 0.544 |
| linie, szer. 1000, próg 1.0 | 0.6004 | 0.4336 | -0.0330 | 2.2 | 3.8 | 0.575 | 0.672 | 0.637 | 0.559 |
| linie, szer. 1000, próg 1.15 | 0.5745 | 0.4072 | -0.0589 | 2.1 | 3.9 | 0.592 | 0.568 | 0.607 | 0.533 |
| linie, szer. 1000, próg 1.3 | 0.5105 | 0.3473 | -0.1230 | 2.2 | 4.1 | 0.570 | 0.444 | 0.521 | 0.479 |

Czas = segmentacja jednego zdjęcia (bez wczytywania), przy kilku procesach naraz.
Podgląd: `eksperymenty/podglad/*.jpg` (zielony = trafione, czerwony = nadmiarowe, niebieski = pominięte; po prawej powiększony wycinek).
