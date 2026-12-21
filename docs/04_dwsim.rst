Simulation du procédé avec DWSIM
======================================================================

Version, composants, modèle et unités
----------------------------------------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Élément
     - Choix
   * - Logiciel
     - DWSIM 9.0.5 (simulateur de procédés open source)
   * - Composés
     - Water, Lactose, Sodium Chloride, Citric acid (anhydrous)
   * - Rôle des composés
     - Le NaCl représente les minéraux et l'acide citrique remplace les protéines
   * - Paquet thermodynamique
     - Loi de Raoult (solution idéale, sans paramètres d'interaction)
   * - Unités
     - kg/h, °C, bar, kW
   * - Alimentation
     - 1000 kg/h à 30 °C et 1,01325 bar ; eau 93,8 %, lactose 4,3 %, acide citrique 1,0 %, NaCl 0,9 % (fractions massiques)

Le choix de la loi de Raoult et ses conséquences sont expliqués dans :doc:`03_modelisation`.

Fichier de simulation et reproduction
----------------------------------------------------------------------

Le fichier natif du cas de référence se trouve dans le dossier ``DWSIM/`` du dépôt : ``Projet du lactose final sans Recyclage.dwxmz``. La variante avec recyclage de la liqueur mère est présentée dans :doc:`08_optimisation`.

Pour reproduire le cas de référence :

1. Installer DWSIM 9.0.5 et ouvrir ``DWSIM/Projet du lactose final sans Recyclage.dwxmz``.
2. Vérifier que le paquet thermodynamique est « Raoult's Law » et que les quatre composés sont chargés.
3. Lancer le calcul (*Solve*). Le bilan global doit fermer à 1000 kg/h.
4. Comparer les débits obtenus avec ceux de :doc:`07_resultats`.

Le flowsheet
----------------------------------------------------------------------

Les schémas du flowsheet et la liste des équipements sont dans :doc:`02_procede_pfd`. La chaîne de blocs est la suivante :

* ultrafiltration, osmose inverse et évaporation, qui concentrent le lactosérum ;
* le chauffage HT-1, placé avant l'évaporateur ;
* trois refroidisseurs en série (CL-1, CL-2, CL-3), qui amènent le sirop à 45, 30 puis 15 °C ;
* la centrifugeuse, qui sépare le gâteau de cristaux de la liqueur mère ;
* le séchoir, qui donne le lactose cristallisé.

Spécifications des blocs
----------------------------------------------------------------------

Les séparations sont réalisées avec des séparateurs de composés (*Component Separator*), avec la spécification « % du débit massique entrant ». Le pourcentage indiqué est celui qui sort par la première sortie du bloc.

.. list-table::
   :header-rows: 1
   :widths: 30 20 50

   * - Bloc
     - Nom dans DWSIM
     - Spécification
   * - Ultrafiltration
     - ``Unifltration``
     - Acide citrique 98 % vers FILTRE, autres composés 0 %
   * - Osmose inverse
     - ``osmose inverse``
     - Eau 77,74 % retirée, autres composés 0 %
   * - HT-1 (chauffage)
     - ``HT-1``
     - Sortie à 71 °C, rendement 100 %, perte de charge 0
   * - Évaporateur
     - ``EVAPORATEUR``
     - Eau 83,33 % vers VAPEUR, autres composés 0 %
   * - Refroidisseurs
     - ``CL-1``, ``CL-2``, ``CL-3``
     - Sortie à 45 °C, 30 °C puis 15 °C
   * - Centrifugeuse
     - ``CENTRIFUGE``
     - Gâteau : lactose 86,2 %, eau 10,28 %, NaCl 5 %, acide citrique 5 %
   * - Séchoir
     - ``SECHOIR``
     - Eau 45,93 % éliminée, autres composés 0 %

.. note::

   Le nom ``Unifltration`` est celui qui figure dans le fichier DWSIM (une faute de frappe). Il peut être corrigé en ``Ultrafiltration`` dans DWSIM sans changer les résultats.

Solveur et convergence
----------------------------------------------------------------------

Le flowsheet est une chaîne linéaire, sans boucle : DWSIM calcule les blocs un par un, de l'alimentation au produit. Le calcul ne demande aucune itération et converge en un seul passage. La convergence se vérifie par le bilan global, qui doit fermer à 1000 kg/h, et par le bilan de chaque composé sur chaque bloc.

Résultats principaux
----------------------------------------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 60 40

   * - Grandeur
     - Valeur
   * - Lactose cristallisé (kg/h)
     - 37,07
   * - Rendement sur le lactose entrant
     - 86,2 %
   * - Produit final (kg/h)
     - 39,46
   * - Pureté en lactose du produit
     - 93,9 %
   * - Chauffage HT-1 (kW)
     - 10,68

Les résultats complets sont dans :doc:`07_resultats`.

Simulé, imposé et externe
----------------------------------------------------------------------

* **Simulé par DWSIM :** les bilans de matière et les puissances du chauffage et des refroidisseurs.
* **Imposé par hypothèse :** l'ultrafiltration, l'osmose inverse, l'évaporation, la centrifugation et le séchage, représentés par des pourcentages fixes. Le rendement de la centrifugeuse (86,2 %) est une donnée d'entrée de DWSIM, pas un résultat.
* **Calculé hors DWSIM :** la cristallisation. DWSIM n'a pas ici d'opération de cristallisation solide-liquide ; la solubilité du lactose, l'eau de cristallisation et le rendement de cristallisation sont calculés par le script Python (voir :doc:`05_python`). Le rendement de solubilité obtenu (87,3 %) est voisin des 86,2 % imposés dans DWSIM.
* **Estimé à la main :** la puissance d'évaporation (environ 112,8 kW), car l'évaporateur est un séparateur et DWSIM n'y calcule pas d'énergie.

Limites de la simulation
----------------------------------------------------------------------

* **Pas de vide dans DWSIM :** tous les courants sont à 1,01325 bar. L'évaporation « sous vide » est représentée par le séparateur, et la pression de 30 kPa n'intervient que dans le calcul Python de la température de saturation.
* **Solution idéale :** la loi de Raoult ignore les interactions entre composés et le comportement d'électrolyte du NaCl ; les enthalpies sont des estimations.
* **Cristallisation imposée :** aucune cinétique, aucune taille de cristaux, aucun effet des sels sur la solubilité.
* **Pourcentages de séparation :** ce sont des hypothèses de modélisation, pas des mesures industrielles.
* **Énergie partielle :** elle ne comprend que le chauffage, les refroidisseurs et l'évaporation estimée ; les pertes thermiques, les pompes et l'agitation sont exclues.

Malgré ces limites, la simulation donne des bilans cohérents, qui ferment à 1000 kg/h, et des résultats proches du calcul Python indépendant (écart d'environ 2 % sur le lactose, voir :doc:`03_modelisation`).
