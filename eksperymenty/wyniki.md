# Porównanie wariantów (część strojeniowa: co 3. para, n = 61)

| wariant | Dice | IoU | zmiana Dice | Dice HRF | Dice DRIVE | Dice CHASE | Dice STARE |
|---|---|---|---|---|---|---|---|
| bazowy | 0.6334 | 0.4666 | +0.0000 | 0.601 | 0.676 | 0.644 | 0.632 |
| frangi 0.3 | 0.6373 | 0.4705 | +0.0038 | 0.624 | 0.654 | 0.649 | 0.629 |
| szer. 1000 | 0.6248 | 0.4577 | -0.0086 | 0.566 | 0.676 | 0.644 | 0.632 |
| szer. 1000 + bez otwarcia | 0.6317 | 0.4653 | -0.0017 | 0.575 | 0.697 | 0.646 | 0.638 |
| szer. 1000 + histereza 0.6 | 0.5404 | 0.3759 | -0.0930 | 0.460 | 0.682 | 0.517 | 0.574 |
| szer. 1000 + bez otw. + hist. 0.6 | 0.5348 | 0.3709 | -0.0986 | 0.457 | 0.682 | 0.505 | 0.570 |
| szer. 1000 + frangi 0.3 + bez otw. + hist. 0.6 | 0.5732 | 0.4072 | -0.0602 | 0.511 | 0.712 | 0.550 | 0.593 |

Podgląd: `eksperymenty/podglad/*.jpg` (zielony = trafione, czerwony = nadmiarowe, niebieski = pominięte; po prawej powiększony wycinek).
