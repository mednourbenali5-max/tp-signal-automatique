# Comptes rendus de TP : traitement du signal et automatique échantillonnée

Réalisé par **Mohamed Nour Ben Ali** et **Youssef Atig** (groupe IIA3/1), enseignant : Mr Moussa Mourad.

Huit travaux pratiques rédigés question par question, chaque réponse suivie d'un bloc **« Interprétation et conclusion »**, avec les scripts MATLAB, les générateurs de modèles Simulink et une plateforme web statique pour les consulter, les rechercher et les imprimer en PDF.

- **Site en ligne** : https://mednourbenali5-max.github.io/tp-signal-automatique/
- **Consultation locale** : ouvrir `index.html` dans un navigateur (aucun serveur ni connexion nécessaires : polices, formules et code sont intégrés).
- **Rapport d'audit** des TP de traitement du signal (consultable ici sur GitHub, non publié sur le site) : [AUDIT.md](AUDIT.md)

## Contenu

| Module | TP | Compte rendu | Script MATLAB | Simulink |
|--------|----|--------------|---------------|----------|
| Traitement du signal | 1. Signaux discrets | [ts-tp1](pages/ts-tp1.html) | [TP1_signaux_discrets.m](traitement-signal/TP1/TP1_signaux_discrets.m) | |
| | 2. Convolution des signaux numériques | [ts-tp2](pages/ts-tp2.html) | [TP2_convolution.m](traitement-signal/TP2/TP2_convolution.m) | |
| | 3. Transformée de Fourier discrète | [ts-tp3](pages/ts-tp3.html) | [TP3_TFD.m](traitement-signal/TP3/TP3_TFD.m) | |
| | 4. Analyse des filtres numériques | [ts-tp4](pages/ts-tp4.html) | [TP4_filtres_numeriques.m](traitement-signal/TP4/TP4_filtres_numeriques.m) | |
| Automatique échantillonnée | 1. Initialisation à MATLAB Simulink | [ae-tp1](pages/ae-tp1.html) | [TP1_premier_ordre.m](automatique-echantillonnee/TP1/TP1_premier_ordre.m) | [generate_slx_TP1.m](automatique-echantillonnee/TP1/generate_slx_TP1.m) |
| | 2. Discrétisation d'un signal à temps continu | [ae-tp2](pages/ae-tp2.html) | [TP2_discretisation.m](automatique-echantillonnee/TP2/TP2_discretisation.m) | [generate_slx_TP2.m](automatique-echantillonnee/TP2/generate_slx_TP2.m) |
| | 3. Stabilité et précision d'un système échantillonné asservi | [ae-tp3](pages/ae-tp3.html) | [TP3_stabilite_precision.m](automatique-echantillonnee/TP3/TP3_stabilite_precision.m) | [generate_slx_TP3.m](automatique-echantillonnee/TP3/generate_slx_TP3.m) |
| | 4. Asservissement des systèmes continus par PID | [ae-tp4](pages/ae-tp4.html) | [TP4_PID.m](automatique-echantillonnee/TP4/TP4_PID.m) | [generate_slx_TP4.m](automatique-echantillonnee/TP4/generate_slx_TP4.m) |

Au total : 77 questions, 77 blocs d'interprétation, 76 figures et schémas-blocs, 8 modèles Simulink générés par script.

## Arborescence

```text
/
├── index.html                     tableau de bord (point d'entrée, compatible GitHub Pages)
├── pages/                         comptes rendus HTML générés (ts-tp1 … ae-tp4)
├── assets/
│   ├── css/                       site.css (thèmes clair/sombre, impression A4), fonts.css
│   ├── js/                        site.js (sommaire actif, recherche, copie, visionneuse, oscilloscope de l'accueil), search-index.js
│   ├── fonts/                     polices auto-hébergées (woff2)
│   ├── vendor/katex/              feuille de style et polices KaTeX
│   └── figures/ts|ae/tpN/         figures SVG et schémas-blocs, par module et par TP
├── traitement-signal/TPn/         script .m et source du compte rendu (compte-rendu.src.html)
├── automatique-echantillonnee/
│   ├── TPn/                       script d'analyse .m, générateur Simulink, source du compte rendu
│   ├── commun/                    fonctions partagées (modèle du MCC, création/enregistrement des modèles)
│   └── run_all_generate_slx.m     génère les 8 modèles Simulink en une commande
├── tools/                         chaîne de production (Python + Node)
├── AUDIT.md
└── README.md
```

## Modèles Simulink

MATLAB n'étant pas disponible sur la machine de rédaction, les fichiers `.slx` ne sont pas versionnés : ils se reconstruisent à l'identique depuis MATLAB (Simulink et Control System Toolbox).

```matlab
>> cd automatique-echantillonnee
>> run_all_generate_slx          % crée les 8 modèles .slx dans TP1 ... TP4
>> run_all_generate_slx(true)    % puis exécute les 4 scripts d'analyse (figures, stepinfo)
```

En ligne de commande : `matlab -batch "cd('automatique-echantillonnee'); run_all_generate_slx(true)"`.

Chaque générateur utilise `new_system`, `add_block`, `set_param`, `add_line`, `Simulink.BlockDiagram.arrangeSystem` et `save_system` ; les paramètres sont déclarés dans le callback `PreLoadFcn` de chaque modèle. Les scripts d'analyse génèrent eux-mêmes les modèles manquants.

## Reconstruire le site

Les figures sont produites par des scripts Python **jumeaux** des scripts MATLAB (mêmes données, mêmes algorithmes) ; les valeurs affichées dans les comptes rendus sont lues dans `tools/data/*.json`, et le code affiché est extrait des fichiers `.m` avec ses vrais numéros de ligne.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r tools/requirements.txt     # Windows ; .venv/bin/python sous Linux/macOS
cd tools && npm install && cd ..                                 # KaTeX et polices
.venv/Scripts/python tools/setup_assets.py                       # une seule fois : copie polices et KaTeX dans assets/
.venv/Scripts/python tools/ts_compute.py                         # figures et valeurs, traitement du signal
.venv/Scripts/python tools/ae_compute.py                         # figures et valeurs, automatique
.venv/Scripts/python tools/diagrams.py                           # schémas-blocs SVG
.venv/Scripts/python tools/build_site.py                         # pages HTML, tableau de bord, index de recherche
```

L'identité du binôme (noms, groupe, enseignant), reprise dans le cartouche de chaque compte rendu, sur l'accueil et en pied de page, est définie dans `tools/site.json` ; relancer `build_site.py` après modification.

### Rédaction d'un compte rendu

Les sources `compte-rendu.src.html` sont du HTML enrichi de codes courts : `[[q id "N" "Titre"]]…[[/q]]` pour une question, `[[enonce]]`, `[[interp]]` (bloc d'interprétation obligatoire en fin de question), `[[note "Titre"]]`, `[[code fichier.m "Section"]]`, `[[fig chemin.svg "Légende"]]`, `[[schema …]]`, `{{chemin.json|.4f}}` pour une valeur calculée, `$…$` et `$$…$$` pour les formules (rendues par KaTeX à la génération).

## Fonctionnalités de la plateforme

- Barre latérale des TP, sommaire de page avec suivi de lecture, navigation précédent/suivant.
- Recherche plein texte (touche `/` ou `Ctrl+K`) et filtre par notion sur le tableau de bord (Shannon, FFT, Jury, PID, MCC, BOZ…).
- Thème clair ou sombre mémorisé ; mise en page adaptée au mobile.
- Code MATLAB coloré avec numéros de ligne, bouton « Copier » et téléchargement du `.m`.
- Figures vectorielles agrandissables (clic, flèches, Échap).
- Bouton « Imprimer / PDF » : feuille d'impression A4 avec cartouche, pagination et coupures maîtrisées.

## Remarques

- Les fascicules de TP (photos et PDF de l'établissement) ne sont pas inclus dans le dépôt.
- Polices sous licence SIL Open Font License 1.1 (Source Serif 4, Source Code Pro, Barlow Semi Condensed) ; KaTeX sous licence MIT.
