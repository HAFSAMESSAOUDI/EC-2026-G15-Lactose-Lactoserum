Résultats et comparaison DWSIM/Python
======================================================================

Objectif et indicateurs
----------------------------------------------------------------------

Les deux modèles (voir :doc:`04_dwsim` et :doc:`05_python`) sont comparés sur le même scénario : le cas de référence, sans recyclage. Le recyclage de la liqueur mère est traité dans :doc:`08_optimisation`.

.. list-table:: Scénario commun aux deux modèles
   :header-rows: 1
   :widths: 40 60

   * - Donnée
     - Valeur
   * - Alimentation
     - 1000 kg/h à 30 °C ; eau 93,8 %, lactose 4,3 %, NaCl (minéraux) 0,9 %, acide citrique ou protéines 1,0 %
   * - Matière sèche après osmose inverse
     - 20 %
   * - Matière sèche du sirop avant cristallisation
     - 60 %
   * - Température d'évaporation
     - 71 °C
   * - Paliers de refroidissement
     - 45, 30 puis 15 °C
   * - Rétention de liqueur mère dans le gâteau
     - 5 %

Les indicateurs comparés sont les suivants.

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Indicateur
     - Définition
   * - Rendement global
     - Lactose présent dans le gâteau divisé par le lactose entrant (43 kg/h)
   * - Pureté
     - Lactose divisé par la masse totale du produit sec
   * - Énergie totale
     - Chauffage avant évaporation, plus puissance de vaporisation de l'eau
   * - Énergie spécifique
     - Énergie totale par kg de lactose contenu dans le gâteau, en kWh/kg
   * - Eau éliminée
     - Eau sortant en courants séparés : osmose inverse, vapeur de l'évaporateur et vapeur du séchoir

Le rendement de cristallisation du modèle Python (87,32 %) ne compte que les cristaux. Il n'est pas comparé directement à DWSIM : le rendement global ci-dessus est l'indicateur commun aux deux modèles.

Résultats du cas de référence
----------------------------------------------------------------------

.. csv-table:: Comparaison DWSIM et Python, cas de référence (60 % de matière sèche, sans recyclage)
   :file: ../Resultats/comparaison.csv
   :delim: ;
   :encoding: utf-8-sig
   :header-rows: 1
   :widths: 38 9 12 12 17 12

Les valeurs DWSIM sont lues dans le fichier de simulation. Les valeurs Python sont celles du modèle de :doc:`05_python`. Le tableau est produit par le script ``Resultats/generer_comparaison.py``.

Les bilans de matière des deux modèles sont presque identiques jusqu'à l'évaporation : 729,2 kg/h d'eau retirée par l'osmose inverse, 174,0 kg/h évaporés, et un sirop de 87,0 kg/h. Les écarts apparaissent à la cristallisation et à la séparation.

Effet de la concentration du sirop
----------------------------------------------------------------------

On fait varier la matière sèche du sirop entre 50 et 70 %, sans recyclage.

.. list-table:: Sensibilité à la concentration du sirop
   :header-rows: 1
   :widths: 12 13 13 13 13 13 12 11

   * - Matière sèche
     - Rendement DWSIM (%)
     - Rendement Python (%)
     - Écart (points)
     - Gâteau DWSIM (kg/h)
     - Gâteau Python (kg/h)
     - Énergie DWSIM (kW)
     - Énergie Python (kW)
   * - 50 %
     - 78,8
     - 81,5
     - 2,7
     - 38,6
     - 39,9
     - 112,2
     - 112,4
   * - 55 %
     - 82,9
     - 85,0
     - 2,1
     - 40,0
     - 41,0
     - 118,3
     - 118,6
   * - 60 %
     - 86,2
     - 88,0
     - 1,8
     - 41,1
     - 41,9
     - 123,4
     - 123,7
   * - 65 %
     - 89,0
     - 90,4
     - 1,4
     - 42,1
     - 42,7
     - 127,8
     - 128,1
   * - 70 %
     - 91,5
     - 92,6
     - 1,1
     - 42,9
     - 43,4
     - 131,5
     - 131,8

L'énergie « DWSIM » est la somme du chauffage HT-1 (10,68 kW, calculé par DWSIM) et de l'évaporation estimée à la main (2333 kJ/kg).

.. figure:: _static/resultats_rendement.png
   :alt: Rendement global en fonction de la matière sèche du sirop
   :width: 80%
   :align: center
   :name: fig-resultats-rendement

   Rendement global en lactose selon la matière sèche du sirop, DWSIM et Python.

.. figure:: _static/resultats_energie.png
   :alt: Énergie totale en fonction de la matière sèche du sirop
   :width: 80%
   :align: center
   :name: fig-resultats-energie

   Énergie thermique totale selon la matière sèche du sirop.

Entre 60 et 70 % de matière sèche, le rendement gagne environ 5 points (DWSIM) alors que l'énergie augmente d'environ 8 kW (+7 %) : le gain de rendement ralentit quand la concentration augmente, alors que le coût en énergie reste proportionnel à l'eau évaporée. La vapeur produite varie linéairement avec la concentration, car l'évaporateur est un séparateur à pourcentage fixe : cette linéarité confirme la cohérence du bilan, mais ce n'est pas un comportement physique prédit par DWSIM.

Analyse des écarts
----------------------------------------------------------------------

**Énergie : accord à 0,3 %.** L'énergie totale est de 123,4 kW avec DWSIM et de 123,73 kW avec Python (écart de 0,29 kW). Le chauffage diffère de 0,20 kW : DWSIM correspond à une capacité thermique équivalente d'environ 3,59 kJ/(kg·K) pour le perméat, contre 3,66 kJ/(kg·K) en Python. L'évaporation diffère de 0,09 kW, à cause de la chaleur latente retenue (2333 kJ/kg à la main, 2334,76 kJ/kg à 69,18 °C en Python).

**Pureté : accord à 0,02 point.** Les deux modèles appliquent la même rétention de 5 % et le même séchage, donc la composition du produit sec est voisine.

**Rendement : DWSIM plus bas de 1,8 point à 60 %, et de 2,7 à 1,1 points entre 50 et 70 %.** Trois causes :

* **Hydratation.** Python tient compte de l'eau de cristallisation de l'α-lactose monohydraté, qui retire de l'eau libre au solvant et augmente le rendement. Sans cette correction, le rendement global de Python à 60 % serait de 87,2 % au lieu de 88,0 % : l'hydratation explique environ 0,7 point de l'écart.
* **Solubilité.** DWSIM n'a pas de modèle de cristallisation : le rendement de la centrifugeuse (86,2 %) y est imposé. Il a été fixé à partir d'un bilan de solubilité antérieur, avec la valeur du brevet US 9315533 (0,19 g de lactose par g d'eau à 12 °C), alors que Python utilise la corrélation de McLeod (0,166 g/g à 15 °C). Une solubilité plus élevée laisse plus de lactose dissous, donc un rendement plus faible : c'est le sens de l'écart. Ce facteur explique le reste, soit environ 1 point à 60 %.
* **Décroissance de l'écart.** La quantité de lactose dissous est le produit de la solubilité par l'eau libre. Quand le sirop est plus concentré, l'eau libre diminue et la différence de solubilité pèse moins : l'écart passe de 2,7 à 1,1 points.

Les écarts ne viennent ni de la convergence (le calcul est séquentiel, sans itération dans les deux modèles), ni des données d'entrée, qui sont identiques.

Limites de la comparaison
----------------------------------------------------------------------

L'accord entre DWSIM et Python ne valide pas physiquement le procédé. Les deux modèles reposent sur les mêmes hypothèses : séparateurs idéaux, solubilité dans l'eau pure, équilibre à chaque palier, rétention fixe de 5 %. La comparaison montre que les deux calculs sont cohérents entre eux et que les bilans de matière sont bien implémentés. Elle ne dit pas que les valeurs correspondent à une installation réelle.

Aucune donnée d'usine n'est disponible dans cette étude. Les indices de plausibilité sont les suivants :

* Les bilans ferment à 1000 kg/h dans les deux modèles, composé par composé.
* La liqueur mère de Python est saturée à 15 °C (5,454 / 32,824 = 0,166 kg de lactose par kg d'eau), ce qui contrôle le calcul de cristallisation.
* Les conditions de l'étude (sirop à 60 % de matière sèche, cristallisation vers 15 °C) sont dans les plages industrielles de la littérature (voir :doc:`10_references`).

Le rendement calculé (86 à 88 %) est un maximum thermodynamique : il suppose l'équilibre atteint et une solubilité dans l'eau pure. Un procédé industriel classique récupère moins de lactose : le brevet US 11174523 indique qu'environ 30 % du lactose du perméat n'est pas récupéré. Pour valider les résultats, il faudrait des mesures : le rendement réel, la teneur en lactose de la liqueur mère, et la granulométrie des cristaux, que ni DWSIM ni Python ne calculent ici.

Reproduire les résultats
----------------------------------------------------------------------

Le script ``Resultats/generer_comparaison.py`` produit le tableau ``Resultats/comparaison.csv`` et les deux figures ``resultats_rendement.png`` et ``resultats_energie.png``. Les images sont enregistrées dans ``Resultats/`` et dans ``docs/_static``. Il nécessite la bibliothèque ``matplotlib`` et se lance depuis la racine du dépôt :

.. code-block:: text

   python Resultats/generer_comparaison.py
