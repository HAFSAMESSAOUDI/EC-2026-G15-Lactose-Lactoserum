Interface graphique et utilisation
==================================

Outil retenu
------------

L'interface, nommée **LactoSim Studio**, est une application web développée avec
**Streamlit** et **Plotly**. Streamlit a été choisi parce qu'il permet de relier
directement l'interface aux modèles du dossier ``Python/`` sans réécrire les
équations : le fichier ``GUI/utils/simulation.py`` appelle uniquement
``Python/models/`` (bilans, solubilité, thermodynamique) et ``Python/validation/``.
Un changement de paramètre relance donc le même modèle que celui décrit dans
:doc:`05_python`.

Les sources sont dans le dossier ``GUI/`` : ``app.py`` (accueil), ``pages/``
(8 pages), ``components/`` (graphiques, schéma PFD, cartes de résultats),
``utils/`` (simulation, module MVR, formats) et ``assets/style.css`` (thème).

Écrans
------

.. list-table::
   :header-rows: 1
   :widths: 28 72

   * - Page
     - Contenu
   * - Accueil (``app.py``)
     - Résultats principaux du cas actif, schéma PFD, diagramme de Sankey, répartition par composant, bilans matière
   * - 1 · Dashboard
     - Indicateurs, schéma PFD, comparaison aux valeurs de référence, bilans
   * - 2 · Process Flow
     - Schéma interactif des 7 opérations (alimentation, ultrafiltration, osmose inverse, évaporation, cristallisation, séparation solide/liquide, séchage) et réglage de chacune
   * - 3 · Evaporation
     - Évaporation sous vide : température de saturation, élévation du point d'ébullition, énergie, boucle MVR
   * - 4 · Crystallization
     - Solubilité (McLeod 2007), sursaturation, refroidissement en 1 à 5 paliers
   * - 5 · Digital Twin
     - Tous les paramètres de l'usine au même endroit, avec alertes de cohérence
   * - 6 · Optimization
     - Optimisation rendement / énergie par la méthode SLSQP (``scipy.optimize``)
   * - 7 · Scenarios
     - Création, copie et comparaison de scénarios, export CSV et Excel
   * - 8 · Documentation
     - Équations, hypothèses, limites et références utilisées par le modèle

.. figure:: _static/gui_accueil.png
   :alt: Page d'accueil de LactoSim Studio
   :width: 100%

   Page d'accueil au cas nominal. À gauche, le menu des pages et l'état du jumeau
   (bilans fermés, ébullition possible, MVR actif). En haut, les cinq indicateurs :
   alimentation 1000 kg/h, matière sèche 60 %, lactose cristallisé 37,55 kg/h,
   rendement 87,32 % et énergie d'évaporation 123,73 kW.

Entrées, unités et plages admissibles
-------------------------------------

Les curseurs de l'interface limitent les valeurs à des plages physiques. Le modèle
(``validate_parameters``) vérifie ensuite chaque valeur.

.. list-table::
   :header-rows: 1
   :widths: 40 14 23 23

   * - Entrée
     - Unité
     - Valeur nominale
     - Plage du curseur
   * - Débit de lactosérum
     - kg/h
     - 1000
     - 100 à 50000
   * - Température d'entrée
     - °C
     - 30
     - 4 à 50
   * - Rétention des protéines (ultrafiltration)
     - %
     - 98
     - 50 à 100
   * - Matière sèche à la sortie de l'osmose inverse
     - %
     - 20
     - 6 à 35
   * - Matière sèche du concentrat (évaporateur)
     - %
     - 60
     - 25 à 75
   * - Pression de l'évaporateur
     - kPa
     - 30
     - 8 à 101,3
   * - Température d'ébullition
     - °C
     - 71
     - 30 à 98
   * - Paliers de cristallisation (T1, T2, T3)
     - °C
     - 45 ; 30 ; 15
     - 30–75 ; 15–50 ; 2–35
   * - Liqueur mère retenue dans le gâteau
     - %
     - 5
     - 0 à 25
   * - Pincement du condenseur MVR
     - °C
     - 6
     - 3 à 15
   * - Rendement isentropique du compresseur MVR
     - sans unité
     - 0,75
     - 0,50 à 0,90

Le modèle impose en plus : pression entre 0,611 et 105 kPa, températures de
cristallisation entre le minimum valide et la limite de l'α-lactose monohydraté
(93,5 °C), paliers strictement décroissants, matières sèches inférieures à 100 %.

Sorties
-------

- **Procédé** : lactose cristallisé (anhydre et monohydraté, kg/h), rendement de cristallisation (%), pureté des cristaux (%), produit sec final (kg/h), eau évaporée (kg/h).
- **Énergie** : préchauffage, vaporisation et total (kW), avec et sans MVR.
- **Thermodynamique** : température de saturation, élévation du point d'ébullition, solubilité finale (kg/kg d'eau), sursaturation.
- **Contrôles** : bilans matière de chaque opération (écart inférieur à 10\ :sup:`-9` kg/h).
- **Export** : graphiques en image, scénarios en CSV ou Excel, documentation en Markdown ou CSV.

.. figure:: _static/gui_process_flow.png
   :alt: Schéma interactif des opérations
   :width: 100%

   Page *Process Flow*. Chaque bloc donne le débit et la composition du flux.
   Les boutons du haut sélectionnent l'équipement à régler.
   Le compresseur MVR (boucle en pointillés) récupère la chaleur de la vapeur.

.. figure:: _static/gui_cristallisation.png
   :alt: Page de cristallisation
   :width: 100%

   Page *Crystallization*. À gauche : charge initiale (43 kg/h de lactose, 34,8 kg/h
   d'eau) et paliers 45, 30 et 15 °C. À droite : solubilité finale 0,1662 kg/kg,
   rendement 87,32 %, lactose anhydre cristallisé 37,55 kg/h.
   Ces valeurs sont les mêmes que dans :doc:`05_python`.

Messages d'erreur et alertes
----------------------------

Une valeur interdite n'est pas calculée : l'interface affiche un message en français
et conserve les anciens réglages.

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Cas
     - Message affiché
   * - Paliers non décroissants (par exemple 15, 30, 45 °C)
     - « Les températures de cristallisation doivent être strictement décroissantes. »
   * - Débit négatif ou nul
     - « feed_flow doit être strictement positif »
   * - Matière sèche supérieure à 100 %
     - « La matière sèche à l'évaporateur doit être strictement inférieure à 1. »
   * - Température d'ébullition inférieure à la température de saturation
     - Avertissement : l'ébullition est impossible à cette pression (page *Evaporation*)
   * - Paramètres refusés par le jumeau
     - « Paramètres invalides : … » (pages *Digital Twin* et *Scenarios*)
   * - Simulation impossible
     - « Alerte de cohérence physique — simulation impossible : … »

Scénario d'utilisation
----------------------

Objectif : voir l'effet d'une concentration plus forte sur le rendement.

1. Lancer l'application (voir ci-dessous). Le cas nominal s'affiche : rendement 87,32 %, énergie 123,73 kW.
2. Ouvrir la page *Process Flow*, choisir **4. Évaporation** et passer la matière sèche du concentrat de 60 % à 70 %.
3. Lire le nouveau rendement sur le bandeau du haut.
4. Ouvrir la page *Optimization*, garder les poids par défaut (0,6 pour le rendement, 0,4 pour l'énergie) et lancer le calcul SLSQP.
5. Cliquer sur *Enregistrer dans Scenario Lab* pour ajouter le résultat aux scénarios, puis comparer les cas dans la page *Scenarios*.
6. Le bouton *Réinitialiser aux valeurs nominales* du menu de gauche ramène le cas de départ.

Avec les poids par défaut, l'optimisation (convergence en 3 itérations) donne un
rendement de 92,16 % (contre 87,32 %), une puissance de 80,09 kW (contre 123,73 kW),
une matière sèche de sortie d'évaporateur de 70 % et une matière sèche de sortie
d'osmose inverse de 28 %.

.. figure:: _static/gui_optimisation.png
   :alt: Page d'optimisation SLSQP
   :width: 100%

   Page *Optimization* (partie basse). Le tableau compare le cas actuel et le cas
   optimisé : rendement 87,32 % puis 92,16 %, puissance 123,73 kW puis 80,09 kW.

Lancement local
---------------

Python 3.13 a été utilisé pour tester l'application. Depuis la racine du dépôt :

.. code-block:: text

   python -m venv .venv
   .venv\Scripts\activate
   pip install -r GUI/requirements.txt
   streamlit run GUI/app.py

Sous Linux ou macOS, remplacer la ligne d'activation par ``source .venv/bin/activate``.
L'application s'ouvre à l'adresse ``http://localhost:8501``.

Dépendances (``GUI/requirements.txt``) : ``streamlit`` 1.40 ou plus, ``plotly`` 5.24,
``pandas`` 2.2, ``numpy`` 2.1, ``scipy`` 1.14 et ``openpyxl`` 3.1 (export Excel).
Les tests ont été faits avec Streamlit 1.68 et Plotly 7.2.

Hébergement
-----------

L'application **n'est pas publiée en ligne**. GitHub Pages ne sert que des pages
statiques comme cette documentation ; une application Streamlit demande un serveur
Python. Elle se lance donc en local avec la commande ci-dessus. Un hébergement
séparé (par exemple Streamlit Community Cloud) serait possible, avec un dépôt
public et sans stockage permanent des scénarios.
