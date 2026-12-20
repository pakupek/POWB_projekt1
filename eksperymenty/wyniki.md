# Porównanie wariantów (część strojeniowa: co 3. para, n = 61)

| wariant | Dice | IoU | zmiana Dice | czas śr. [s] | czas max [s] | Dice HRF | Dice DRIVE | Dice CHASE | Dice STARE |
|---|---|---|---|---|---|---|---|---|---|
| bazowy | 0.6334 | 0.4666 | +0.0000 | 3.4 | 14.4 | 0.601 | 0.676 | 0.644 | 0.632 |
| combo, próg 1.0 + fov-pad + bez otw. | 0.6699 | 0.5067 | +0.0365 | 18.4 | 69.1 | 0.647 | 0.695 | 0.679 | 0.670 |
| combo, próg 0.95 + fov-pad + bez otw. | 0.6702 | 0.5077 | +0.0368 | 21.6 | 76.9 | 0.640 | 0.714 | 0.684 | 0.664 |
| combo, próg 0.9 + fov-pad + bez otw. | 0.6653 | 0.5028 | +0.0318 | 22.0 | 79.7 | 0.630 | 0.728 | 0.680 | 0.656 |
| combo, próg 0.95 + fov-pad + bez otw. + min_obj 0.0001 | 0.6680 | 0.5056 | +0.0345 | 20.0 | 72.6 | 0.636 | 0.724 | 0.679 | 0.661 |
| combo, próg 0.95 + fov-pad + bez otw. + min_obj 0.0006 | 0.6693 | 0.5064 | +0.0359 | 19.0 | 70.1 | 0.641 | 0.706 | 0.683 | 0.665 |

Czas = segmentacja jednego zdjęcia (bez wczytywania), przy kilku procesach naraz.
Podgląd: `eksperymenty/podglad/*.jpg` (zielony = trafione, czerwony = nadmiarowe, niebieski = pominięte; po prawej powiększony wycinek).
