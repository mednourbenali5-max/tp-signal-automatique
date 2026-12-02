# Rapport d'audit : TP de traitement du signal (TP1 à TP4)

Audit des quatre comptes rendus existants (`Compte_rendu_TP1` à `TP4`, versions .docx/.pdf du 27/11) et des quatre scripts MATLAB associés, confrontés aux photos des fascicules. Les comptes rendus corrigés et complétés sont les pages `pages/ts-tp1.html` à `pages/ts-tp4.html`.

## Méthode

1. **Relecture question par question** de chaque compte rendu contre l'énoncé photographié (TP1 : 13 questions, TP2 : 11, TP3 : 12, TP4 : 8 dans le découpage final).
2. **Recalcul indépendant de toutes les valeurs numériques** par `tools/ts_compute.py`, jumeau Python des scripts MATLAB (mêmes données, mêmes algorithmes : `fft`, `fftshift`, `freqz` sur 2n points, `impz`, `roots`, quantificateur à milieu de marche, `invfreqz` par erreur d'équation). Les valeurs affichées dans les pages sont lues dans `tools/data/ts.json` produit par ce script : aucune valeur n'est recopiée à la main.
3. **Exécution littérale des programmes du fascicule** (Programmes 01 et 02 du TP2, code de la partie II du TP4) pour en vérifier les résultats.
4. **Revue des scripts** : syntaxe, cohérence avec les tableaux et les courbes, compatibilité (fonctions locales en fin de script, R2016b ou plus récent ; fichiers en ASCII, fins de ligne LF).

MATLAB n'étant pas installé sur la machine d'audit, les scripts n'ont pas été exécutés dans MATLAB ; leur logique a été validée par le jumeau Python, qui reproduit toutes les valeurs des comptes rendus d'origine.

## Ce qui était correct

Toutes les valeurs numériques des quatre comptes rendus ont été retrouvées exactement :

| TP | Valeurs vérifiées (extrait) |
|----|-----------------------------|
| TP1 | écarts de périodicité 2,000 / 1,902 / ~1e-14 ; nombres d'échantillons 81, 41, 23, 19 ; pics de `freqz` (1001,0 Hz ; 1000,0 Hz ; 96,5 Hz ; 96,8 Hz) ; SNR 33,06 / 45,10 / 36,06 / 49,41 / 37,61 / 49,79 / 37,88 / 49,93 dB |
| TP2 | les 29 valeurs de y(n), longueur 29 ; f*h (8 valeurs) ; convolution circulaire 3,2392 ; f⊛h = [3,0100 ; 3,0100 ; 3,0401] ; relation de repliement |
| TP3 | raies 150 puis 1,5 ; composante continue 500 puis 5 ; raie retardée 0,25 − j0,433 ; fuite spectrale 0,312/0,325 ; tableau des durées (0,457 ; 0,500) ; p = 6 ; zero-padding 109,375 Hz / 0,748 et 104,98 Hz / 0,510 |
| TP4 | pôles et zéros de H1, H2 et du filtre RII ; h1, h2, h ; gain max 4,162 à 10,64 Hz ; H1(1) = 1,75 ; h2(29) ≈ −35 661 ; coefficients retrouvés par `invfreqz` ; gains −18,3 et −33,9 dB |

Les scripts étaient propres, commentés et sans erreur de syntaxe décelable ; les choix délicats étaient déjà bien traités (numérateur complété par un zéro au TP4, normalisation par N au TP3, résidus de `sign` au TP1, comparaison stricte pour `indice_p`).

## Écarts détectés et corrections appliquées

### Manque principal, commun aux quatre TP
- **Aucune question n'avait de bloc « Interprétation / Conclusion » distinct** ; les commentaires existaient pour une partie des questions seulement, et certaines réponses se limitaient à un tableau ou à une figure.
- **Correction :** chaque question se termine désormais par un encadré « Interprétation et conclusion » (44 blocs pour 44 questions), en plus de la conclusion générale. Un contrôle automatique vérifie, à chaque génération, que la dernière partie de chaque question est bien cet encadré.

### TP1 : Signaux discrets
- Questions regroupées (1.2 Q1-Q2 et 1.3 Q1-Q3) : **séparées**, chacune avec sa section de code, sa réponse et son interprétation.
- Ambiguïté de l'énoncé sur la « fréquence de Nyquist » (Fe/2 ou 2 fmax) : **documentée** ; la lecture retenue (fc = 2 kHz) est justifiée (l'autre lecture donnerait des échantillons tous nuls).
- Écart SNR mesuré/théorique à 4 kHz : l'explication est désormais **chiffrée exactement** (4,77 dB dus à Pb = Δ²/4 au lieu de Δ²/12, plus 0,05 dB dus à Ps = 40/81).
- **Complément ajouté** : distribution de l'erreur de quantification (figure 10), variance mesurée 0,0887 Δ² contre Δ²/12, qui explique l'écart résiduel de 0,27 dB.

### TP2 : Convolution
- Énoncé A-Q5 : le support de f(n) est écrit `0 ≤ n ≤ M−1` alors que N = 3 est indiqué : **interprétation documentée** (f de longueur N).
- Partie B : **pas de question 5** dans le fascicule (passage de 4 à 6) : signalé.
- Programme 01 du fascicule : `n = 0:20` donne 21 échantillons (M = 21 au lieu de 2N = 20) et la boucle produit M+N valeurs dont une dernière nulle ; Programme 02 : la première itération est écrasée (résultat final exact). **Vérifiés et signalés** en annexe du compte rendu, avec le code de vérification.
- Script réorganisé : une section `%%` par question (A-Q2 à B-Q6), routines inchangées.

### TP3 : Transformée de Fourier discrète
- Énoncé Q12 : les intervalles `n ≤ N` et `N ≤ n ≤ 2^p` se recouvrent : **lecture retenue documentée** (50 échantillons puis zéros jusqu'à 64).
- Q8 : la comparaison demandée (X3 contre X2) mélange l'effet du retard et celui de l'amplitude (1 contre 3) ; le tableau à amplitude égale déjà présent est conservé et **commenté**.
- Interprétations ajoutées : symétrie hermitienne, origine du facteur N, fenêtres de pondération, différence avec `nextpow2`, résolution contre interpolation.

### TP4 : Filtres numériques
- Programme du fascicule : `%H=ft(Num,Den,Te)` (coquille pour `tf`) ; `freqz(Num,Den,1/Te)` passe 1/Te = 100 comme **nombre de points** et non comme fréquence d'échantillonnage ; `dfilt.df1` avec `Num = [1 -0.3]` représente z·H1(z). **Signalés** dans le compte rendu, code corrigé.
- Énoncé de la partie II : le dénominateur `0,516z² − 1,2z + 1` donnerait un filtre **instable** (pôles de module 1,392). **Correction justifiée** par un complément (figure 11 : réponse divergente avec le dénominateur pris à la lettre).
- Précision : la coupure à −3 dB annoncée à 0,810 rad/éch est le premier point de grille sous −3 dB (−3,14 dB) ; la coupure exacte vaut **0,804 rad/éch (0,256π)**.
- Structure : les questions 1 à 5 sont désormais traitées pour **les deux exemples à la fois** (au lieu de H1 puis « mêmes questions » pour H2 en un seul bloc).
- **Complément ajouté** : identification de la forme bilinéaire du filtre (Ωn = 0,341, ζ ≈ 0,52), qui prédit la surtension de +1,0 dB à 0,452 rad/éch observée sur la réponse en fréquence. Une première version du texte qualifiait ce filtre de Butterworth : c'est inexact (ζ = 0,707 pour un Butterworth) et la phrase a été corrigée.

## Bilan

| TP | Questions | Interprétations après correction | Figures | Remarques d'énoncé documentées |
|----|-----------|----------------------------------|---------|--------------------------------|
| TP1 | 13 | 13 | 10 | 1 |
| TP2 | 11 | 11 | 6 | 2 + annexe sur les programmes |
| TP3 | 12 | 12 | 13 | 1 |
| TP4 | 8 | 8 | 11 | 3 (convention, programme, dénominateur) |

Les quatre comptes rendus d'automatique échantillonnée (`pages/ae-tp1.html` à `ae-tp4.html`) ont été rédigés selon les mêmes règles ; les coquilles relevées dans ce fascicule (unité de L au tableau 4.1, unité de f, numérotation du TP3, « U = 10 V ») y sont signalées dans des encadrés « Remarque ».
