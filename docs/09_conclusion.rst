Conclusion et perspectives
======================================================================

Bilan de l'étude
----------------------------------------------------------------------

L'étude visait à valoriser le lactosérum en lactose cristallisé, à partir de 1000 kg/h de lactosérum, en optimisant la concentration sous vide et la cristallisation contrôlée. Le procédé complet (ultrafiltration, osmose inverse, chauffage, évaporation sous vide, refroidissement en trois paliers, centrifugation et séchage) a été simulé avec DWSIM, puis comparé à un modèle Python indépendant qui calcule la solubilité, l'hydratation du lactose et l'énergie d'évaporation.

Les objectifs de départ sont atteints dans le périmètre du modèle, avec les résultats suivants.

.. list-table::
   :header-rows: 1
   :widths: 32 20 48

   * - Objectif
     - Valeur visée
     - Résultat
   * - Concentration du sirop avant cristallisation
     - 60 % de matière sèche
     - Atteinte : 87,0 kg/h de sirop, après 729,2 kg/h d'eau retirés par osmose inverse et 174,0 kg/h évaporés
   * - Température de cristallisation
     - 15 °C
     - Atteinte, en trois paliers (45, 30 et 15 °C)
   * - Rendement sans recyclage
     - 86,2 %
     - 86,2 % avec DWSIM (37,07 kg/h de lactose), 88,0 % avec Python
   * - Rendement avec recyclage de 80 % de la liqueur mère
     - 96,9 %
     - 95,2 % à concentration égale (DWSIM) et 95,8 % (Python). Le 96,9 % correspond à un sirop plus concentré (68,7 %)
   * - Pureté du produit sec
     - Au moins 90 % (hypothèse de l'étude)
     - 93,9 % sans recyclage, 91,0 % avec recyclage de 80 %
   * - Énergie thermique
     - À minimiser
     - 123,4 kW sans recyclage, dont 91 % pour l'évaporation de l'eau

Ce que montrent les deux modèles
----------------------------------------------------------------------

Les deux modèles donnent des résultats très proches sur le cas de référence : l'énergie diffère de 0,3 %, le lactose du gâteau d'environ 2 % (37,07 contre 37,82 kg/h) et la pureté de 0,02 point. L'écart de rendement vient de l'hydratation du lactose, que seul Python compte (environ 0,7 point), et de la solubilité, car la centrifugeuse de DWSIM est réglée avec une autre valeur que la corrélation de Python (voir :doc:`07_resultats`).

Cet accord montre que les bilans de matière et d'énergie sont cohérents entre les deux outils. Il ne valide pas physiquement le procédé : les deux modèles reposent sur les mêmes hypothèses, et aucune donnée d'usine n'a été utilisée.

Leviers d'amélioration
----------------------------------------------------------------------

L'étude de sensibilité (voir :doc:`08_optimisation`) classe les leviers selon leur gain et leur coût.

* **Concentration du sirop.** Passer de 60 à 65 % de matière sèche gagne 2,5 points de rendement (de 88,0 à 90,4 %) pour 3,5 % d'énergie en plus. C'est le levier le moins coûteux. Au-delà de 65 %, la viscosité devient un risque que le modèle ne calcule pas.
* **Température finale.** Cristalliser à 10 °C au lieu de 15 °C gagne 1,6 point, mais demande du froid, qui n'est pas compté dans le bilan.
* **Recyclage de la liqueur mère.** Il apporte le gain le plus fort : +9,0 points à concentration égale (de 86,2 à 95,2 %), et 9 à 10 % de lactose produit en plus. Il coûte 13,6 % d'énergie, 3 points de pureté (de 93,9 à 91,0 %) et il fait s'accumuler le NaCl dans la boucle (jusqu'à 37,5 kg/h). Une purge de 20 % est indispensable.

Avec un sirop à 65 % de matière sèche, une pureté d'au moins 92 % et une cristallisation à 15 °C, la meilleure combinaison étudiée est un recyclage d'environ 70 % : 95,9 % de rendement pour 139,7 kW. Ce choix reste lié à la pureté minimale fixée, qui devrait venir d'un cahier des charges.

Limites
----------------------------------------------------------------------

* La cristallisation est calculée à l'équilibre, avec une solubilité dans l'eau pure : la cinétique, la taille des cristaux et l'effet des sels et des protéines ne sont pas modélisés. Dans DWSIM, elle est même imposée par des pourcentages de séparation, et le vide n'est pas représenté (tous les courants sont à 1,01325 bar).
* Les rendements calculés (86 à 88 % sans recyclage) sont des maxima. Un procédé industriel classique récupère moins de lactose.
* L'énergie ne comprend que le chauffage et l'évaporation : les pompes, l'ultrafiltration, l'osmose inverse, la réfrigération et la centrifugation sont exclues, et aucun coût économique n'est calculé.
* La pureté de 91 à 94 % est celle d'un lactose brut. Un lactose alimentaire ou pharmaceutique demande un raffinage, hors du périmètre.
* Les résultats dépendent de deux hypothèses non vérifiées : la solubilité (une erreur de 10 % déplace le rendement de plus ou moins 1,3 point) et la rétention de liqueur mère de 5 % (à 10 %, la pureté avec recyclage de 80 % tombe à 88,4 %).

Améliorations proposées
----------------------------------------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Amélioration
     - Comment la vérifier
   * - Mesurer la solubilité du lactose dans le perméat réel, avec et sans NaCl accumulé
     - Comparer la teneur en lactose de la liqueur mère à 15 °C avec la valeur du modèle (0,166 kg de lactose par kg d'eau)
   * - Relier le calcul de solubilité de Python aux pourcentages de la centrifugeuse dans DWSIM, pour chaque scénario
     - Le rendement de DWSIM doit alors égaler celui de Python à moins de 0,1 point
   * - Ajouter un modèle de cristallisation avec cinétique (bilan de population) pour obtenir la taille des cristaux
     - Comparer la granulométrie calculée à une mesure sur un échantillon
   * - Compléter le bilan d'énergie : pompes, ultrafiltration, osmose inverse et réfrigération
     - Calculer l'énergie spécifique en kWh par kg de lactose et la comparer à la valeur actuelle de 3,3 kWh/kg
   * - Simuler une évaporation à plusieurs effets ou une recompression de vapeur dans DWSIM
     - L'énergie d'évaporation doit baisser d'un facteur voisin de 1,8 (deux effets) ou 2,6 (trois effets), valeurs typiques de la littérature
   * - Ajouter une étape de raffinage du lactose
     - Mesurer la pureté du produit final contre la spécification visée
   * - Définir une fonction de coût (énergie contre valeur du lactose produit)
     - Choisir la fraction recyclée qui maximise le profit, au lieu d'un seuil de pureté arbitraire

En conclusion, le recyclage de la liqueur mère et la concentration du sirop à 65 % sont les deux leviers les plus rentables du modèle. La suite du travail consiste à confirmer la solubilité par des mesures, puis à étendre les modèles à la cinétique et à l'énergie complète, pour passer d'un modèle cohérent à un modèle validé.