# Porównanie wariantów (część strojeniowa: co 3. para, n = 61)

| wariant | Dice | IoU | zmiana Dice | czas śr. [s] | czas max [s] | Dice HRF | Dice DRIVE | Dice CHASE | Dice STARE |
|---|---|---|---|---|---|---|---|---|---|
| bazowy | 0.6334 | 0.4666 | +0.0000 | 1.3 | 6.4 | 0.601 | 0.676 | 0.644 | 0.632 |
| bazowy + fov-pad | 0.6441 | 0.4781 | +0.0106 | 7.4 | 30.4 | 0.603 | 0.680 | 0.646 | 0.660 |
| bazowy + fov-pad + frangi 0.3 | 0.6518 | 0.4859 | +0.0183 | 8.8 | 35.8 | 0.627 | 0.656 | 0.655 | 0.666 |
| linie, szer. 1000, próg 1.0 + fov-pad | 0.6445 | 0.4805 | +0.0111 | 2.6 | 4.6 | 0.607 | 0.667 | 0.696 | 0.616 |
| linie, szer. 1000, próg 1.0 + fov-pad + frangi 0.3 | 0.6253 | 0.4592 | -0.0081 | 3.2 | 5.2 | 0.611 | 0.600 | 0.675 | 0.597 |
| combo, próg 0.75 + fov-pad | 0.6186 | 0.4545 | -0.0148 | 9.3 | 31.2 | 0.566 | 0.730 | 0.637 | 0.602 |
| combo, próg 0.85 + fov-pad | 0.6527 | 0.4892 | +0.0193 | 8.9 | 29.7 | 0.613 | 0.717 | 0.672 | 0.641 |
| combo, próg 0.85 + fov-pad + frangi 0.3 | 0.6575 | 0.4934 | +0.0241 | 9.9 | 34.8 | 0.638 | 0.682 | 0.683 | 0.639 |
| combo, próg 1.0 + fov-pad | 0.6620 | 0.4975 | +0.0285 | 8.7 | 30.5 | 0.646 | 0.659 | 0.673 | 0.665 |

Czas = segmentacja jednego zdjęcia (bez wczytywania), przy kilku procesach naraz.
Podgląd: `eksperymenty/podglad/*.jpg` (zielony = trafione, czerwony = nadmiarowe, niebieski = pominięte; po prawej powiększony wycinek).
