# Porównanie wariantów (część strojeniowa: co 3. para, n = 61)

| wariant | Dice | IoU | zmiana Dice | Dice HRF | Dice DRIVE | Dice CHASE | Dice STARE |
|---|---|---|---|---|---|---|---|
| bazowy | 0.6334 | 0.4666 | +0.0000 | 0.601 | 0.676 | 0.644 | 0.632 |
| próg 1.0 | 0.6228 | 0.4550 | -0.0106 | 0.617 | 0.625 | 0.628 | 0.621 |
| frangi 0.3 | 0.6363 | 0.4693 | +0.0028 | 0.622 | 0.655 | 0.648 | 0.629 |
| frangi 0.5 | 0.6206 | 0.4530 | -0.0128 | 0.626 | 0.610 | 0.639 | 0.603 |
| frangi 0.7 | 0.5871 | 0.4193 | -0.0463 | 0.616 | 0.542 | 0.611 | 0.559 |
| frangi 0.5 + próg 1.0 | 0.5967 | 0.4285 | -0.0367 | 0.619 | 0.544 | 0.611 | 0.585 |
| frangi 0.5 + próg 1.15 | 0.5640 | 0.3965 | -0.0694 | 0.598 | 0.489 | 0.573 | 0.556 |
| frangi 0.5 + hist. 0.8 | 0.6267 | 0.4598 | -0.0067 | 0.605 | 0.676 | 0.644 | 0.609 |
| frangi 0.5 + próg 1.0 + hist. 0.8 | 0.6248 | 0.4575 | -0.0086 | 0.623 | 0.631 | 0.642 | 0.607 |

Podgląd: `eksperymenty/podglad/*.jpg` (zielony = trafione, czerwony = nadmiarowe, niebieski = pominięte; po prawej powiększony wycinek).
