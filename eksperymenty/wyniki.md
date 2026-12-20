# Porównanie wariantów (część strojeniowa: co 3. para, n = 61)

| wariant | Dice | IoU | zmiana Dice | czas śr. [s] | czas max [s] | Dice HRF | Dice DRIVE | Dice CHASE | Dice STARE |
|---|---|---|---|---|---|---|---|---|---|
| bazowy | 0.6334 | 0.4666 | +0.0000 | 3.4 | 14.4 | 0.601 | 0.676 | 0.644 | 0.632 |
| combo 30% linii, próg 0.95 + fov-pad | 0.6619 | 0.4972 | +0.0285 | 19.5 | 69.2 | 0.634 | 0.675 | 0.667 | 0.674 |
| combo 50% linii, próg 0.95 + fov-pad | 0.6636 | 0.4998 | +0.0302 | 18.5 | 63.3 | 0.640 | 0.683 | 0.680 | 0.660 |
| combo 70% linii, próg 0.95 + fov-pad | 0.6610 | 0.4977 | +0.0276 | 18.3 | 57.2 | 0.639 | 0.693 | 0.689 | 0.639 |
| combo 30% linii, próg 1.0 + fov-pad | 0.6577 | 0.4922 | +0.0243 | 18.2 | 64.1 | 0.638 | 0.653 | 0.659 | 0.673 |
| combo 50% linii, próg 1.0 + fov-pad | 0.6620 | 0.4975 | +0.0285 | 17.1 | 53.6 | 0.646 | 0.659 | 0.673 | 0.665 |
| combo 70% linii, próg 1.0 + fov-pad | 0.6595 | 0.4954 | +0.0261 | 17.7 | 57.0 | 0.648 | 0.664 | 0.684 | 0.643 |
| combo 30% linii, próg 1.1 + fov-pad | 0.6410 | 0.4737 | +0.0075 | 16.6 | 55.6 | 0.634 | 0.611 | 0.635 | 0.662 |
| combo 50% linii, próg 1.1 + fov-pad | 0.6467 | 0.4803 | +0.0133 | 20.5 | 85.3 | 0.644 | 0.612 | 0.648 | 0.660 |
| combo 70% linii, próg 1.1 + fov-pad | 0.6443 | 0.4783 | +0.0109 | 20.9 | 84.9 | 0.651 | 0.607 | 0.657 | 0.640 |
| combo 50% linii, próg 1.0 + fov-pad + frangi 0.3 | 0.6427 | 0.4764 | +0.0093 | 21.0 | 82.8 | 0.646 | 0.607 | 0.657 | 0.639 |
| combo 50% linii, próg 1.0 + fov-pad + bez otw. | 0.6699 | 0.5067 | +0.0365 | 18.5 | 69.1 | 0.647 | 0.695 | 0.679 | 0.670 |

Czas = segmentacja jednego zdjęcia (bez wczytywania), przy kilku procesach naraz.
Podgląd: `eksperymenty/podglad/*.jpg` (zielony = trafione, czerwony = nadmiarowe, niebieski = pominięte; po prawej powiększony wycinek).
