# Interface Web — LactoSim Studio (`GUI/`)

Conseils de navigation et d'utilisation de l'interface

Pour faciliter l'utilisation de l'application web, voici quelques indications pratiques :

1. Agrandir les graphiques et les images

Cliquer sur l'icône d'agrandissement (⛶) ou sur les trois points (⋮), selon le composant affiché, pour accéder aux options de visualisation.

Utiliser le mode plein écran lorsqu'il est disponible afin de mieux visualiser les graphiques et les résultats.


2. Afficher ou masquer le menu latéral

Cliquer sur la flèche située en haut du panneau latéral pour le réduire et libérer de l'espace à l'écran.

Cliquer de nouveau sur la flèche pour afficher le menu.

Application web scientifique et interactive développée avec **Streamlit** et **Plotly**, connectée aux modèles de génie des procédés du dossier `Python/`.

## 1. Dépendances

Les dépendances nécessaires sont listées dans `GUI/requirements.txt` :
- `streamlit>=1.40`
- `plotly>=5.24`
- `pandas>=2.2`
- `numpy>=2.1`
- `scipy>=1.14`
- `openpyxl>=3.1` *(optionnel : un générateur `.xlsx` OOXML intégré prend le relais si `openpyxl` est absent)*

## 2. Commande de lancement

Depuis la **racine du dépôt** (`EC-2026-G15-Lactose-Lactoserum/`) :

```bash
streamlit run GUI/app.py
```

## 3. Architecture des pages

- `GUI/app.py` : accueil et synthèse temps réel du jumeau actif.
- `pages/1_Dashboard.py` : contexte industriel, KPI, schéma PFD, paramètres, comparaison aux références et bilans.
- `pages/2_Process_Flow.py` : schéma interactif complet et inspection par opération unitaire (UF, OI, évaporation, cristallisation, séparation S/L, séchage).
- `pages/3_Evaporation.py` : simulateur temps réel de l'évaporation sous vide (Antoine, IAPWS-IF97, Choi & Okos, EPE).
- `pages/4_Crystallization.py` : équilibre solide-liquide (McLeod 2007, Roetman & Buma 1974), sursaturation, paliers et comparaison de profils de refroidissement.
- `pages/5_Digital_Twin.py` : jumeau numérique global couplé avec alertes de cohérence physique et bilans automatiques.
- `pages/6_Optimization.py` : optimisation sous contraintes (`scipy.optimize.minimize`, méthode SLSQP) et courbes de sensibilité / compromis rendement-énergie.
- `pages/7_Scenarios.py` : laboratoire de création, duplication et comparaison multi-scénarios avec export CSV / Excel.
- `pages/8_Documentation.py` : documentation scientifique complète, formulaire LaTeX de toutes les équations et modèles (bilans, Antoine, IAPWS-IF97, Choi & Okos, EPE, MVR, McLeod 2007, Roetman & Buma 1974, SLSQP, multicritère), courbes interactives, validation Whittier/Hudson, hypothèses, limites, bibliographie et export Markdown / CSV.

## 4. Entrées, unités et plages de validité

- **Débit d'alimentation** (`kg/h`) : `> 0`.
- **Températures** (`°C`) : `0 à 100 °C` (`0 à 93,5 °C` pour la cristallisation de l'α-lactose monohydraté ; paliers strictement décroissants).
- **Pression d'évaporation** (`kPa`) : `0,611 à 105 kPa` (domaine Antoine eau liquide).
- **Matières sèches cibles** (`%`) : `0 < MS_OI < MS_évap < 100 %`.
- **Rétention de liqueur mère dans le gâteau** (`%`) : `0 à 100 %`.

## 5. Scénario de démonstration reproductible

Avec les paramètres nominaux par défaut (`1000 kg/h`, UF `98 %`, OI `20 % MS`, évaporation `60 % MS` à `71 °C` et `30 kPa`, cristallisation `[45, 30, 15] °C`, rétention gâteau `5 %`) :
- Eau évaporée : `174,00 kg/h` ; puissance d'évaporation : `123,73 kW` (`T_sat = 69,18 °C`, EPE lactose `+1,85 °C`).
- Lactose anhydre cristallisé : `37,55 kg/h` (`39,52 kg/h` α-monohydraté ; rendement `87,32 %`).
- Produit sec final : `40,26 kg/h` ; tous les bilans matière sont équilibrés (`erreur < 10⁻⁹ kg/h`).
