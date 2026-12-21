Analyse critique et optimisation
======================================================================

Problème d'optimisation
----------------------------------------------------------------------

L'étude cherche à produire plus de lactose cristallisé à partir de 1000 kg/h de lactosérum, sans dégrader la pureté ni consommer beaucoup plus d'énergie. Le point de départ est le cas de référence de :doc:`07_resultats` : sirop à 60 % de matière sèche, cristallisation à 15 °C, sans recyclage.

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Élément
     - Choix
   * - Variables de décision
     - Matière sèche du sirop (50 à 70 %) ; température finale de cristallisation (5 à 25 °C) ; fraction de liqueur mère recyclée (0 à 90 %)
   * - Contraintes
     - Matière sèche du sirop au plus 65 % (au-delà, la viscosité et le risque de cristallisation précoce augmentent, voir plus bas) ; température finale dans la plage industrielle de 8 à 25 °C (brevet US 9315533) ; pureté en lactose du produit sec au moins 90 %
   * - Critères
     - Rendement global en lactose (à maximiser) ; pureté (à garder au-dessus du seuil) ; énergie totale et énergie spécifique en kWh par kg de lactose (à minimiser)
   * - Méthode
     - Étude paramétrique : un paramètre varie à la fois, puis deux leviers sont combinés. Il n'y a pas d'optimiseur numérique : le modèle est un équilibre avec des rendements de séparation fixes, et le compromis se lit directement sur les courbes.

Le seuil de pureté de 90 % est une hypothèse de travail de l'étude, à remplacer par le cahier des charges d'un client réel.

Les calculs de ce chapitre sont faits avec le modèle de :doc:`05_python`, complété par une boucle de recyclage de la liqueur mère résolue par itération (script ``Resultats/etude_optimisation.py``). Ce modèle est contrôlé par les simulations DWSIM du recyclage (voir plus bas) : les deux donnent la même pureté, et des rendements qui diffèrent de 0,6 point.

Sensibilité à la concentration du sirop
----------------------------------------------------------------------

Concentrer davantage le sirop améliore le rendement, car il reste moins d'eau pour garder le lactose dissous, mais augmente l'énergie (voir aussi :doc:`07_resultats`).

.. list-table::
   :header-rows: 1
   :widths: 20 20 20 20 20

   * - Matière sèche
     - Rendement DWSIM (%)
     - Rendement Python (%)
     - Énergie (kW)
     - Remarque
   * - 50 %
     - 78,8
     - 81,5
     - 112
     - Rendement faible
   * - 55 %
     - 82,9
     - 85,0
     - 119
     -
   * - 60 %
     - 86,2
     - 88,0
     - 124
     - Cas de référence
   * - 65 %
     - 89,0
     - 90,4
     - 128
     - Bon compromis
   * - 70 %
     - 91,5
     - 92,6
     - 132
     - Hors contrainte

De 50 à 60 %, le rendement gagne environ 7 points pour 11 kW de plus. De 60 à 70 %, il gagne 5 points pour 8 kW de plus : le gain diminue.

L'énergie n'empêche pas de concentrer davantage dans ce modèle. Ce qui limite la concentration, ce sont des effets que le modèle ne calcule pas : la viscosité du sirop, la cristallisation précoce et l'encrassement. La zone de travail retenue est de **60 à 65 %** de matière sèche, en accord avec les valeurs des brevets (58 à 65 %, voir :doc:`10_references`).

Sensibilité à la température finale
----------------------------------------------------------------------

La solubilité du lactose diminue quand la température baisse : un sirop plus froid laisse moins de lactose dissous.

.. list-table::
   :header-rows: 1
   :widths: 33 33 34

   * - Température finale
     - Solubilité (kg/kg d'eau)
     - Rendement global (%)
   * - 5 °C
     - 0,1255
     - 90,9
   * - 10 °C
     - 0,1444
     - 89,5
   * - 15 °C
     - 0,1662
     - 88,0
   * - 20 °C
     - 0,1912
     - 86,1
   * - 25 °C
     - 0,2199
     - 84,0

.. figure:: _static/opt_temperature.png
   :alt: Rendement en fonction de la température finale de cristallisation
   :width: 80%
   :align: center
   :name: fig-opt-temperature

   Rendement global selon la température finale de cristallisation (60 % de matière sèche, sans recyclage).

Passer de 15 à 10 °C gagne environ 1,6 point de rendement. Ce gain a un coût que le modèle ne compte pas : une machine frigorifique (les refroidisseurs de DWSIM demandent déjà 3,2 kW jusqu'à 15 °C), et un sirop plus visqueux, donc une cristallisation plus lente. L'énergie du tableau de comparaison ci-dessous ne varie pas avec la température pour cette raison, ce qui avantage artificiellement ce levier.

Recyclage de la liqueur mère
----------------------------------------------------------------------

La liqueur mère, séparée des cristaux par la centrifugeuse, contient encore du lactose dissous : c'est la perte principale du procédé. Le séparateur CS-6 en envoie 80 % vers un recyclage, qui la mélange au concentré avant l'évaporateur, et 20 % vers une purge.

Mise en place dans DWSIM
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Le fichier ``DWSIM/Projet du lactose final avec Recyclage.dwxmz`` reprend le flowsheet de référence avec trois blocs de plus.

1. Ajouter un séparateur CS-6 sur la liqueur mère : 80 % de chaque composé vers RECYCLE_BRUT, 20 % vers PURGE.
2. Ajouter un bloc Recycle R-1 : entrée RECYCLE_BRUT, sortie RECYCLE.
3. Ajouter un mélangeur MIX-1 : entrées RECYCLE et CONCENTRE, sortie MELANGE, puis remplacer l'entrée de HT-1 par MELANGE.
4. Régler R-1 : 50 itérations maximum, et resserrer les tolérances de débit massique et de composition (par exemple à ``1e-6``).
5. Lancer le calcul (*Solve*) plusieurs fois jusqu'à stabilisation des débits.

.. warning::

   Avec les tolérances par défaut de R-1 (débit massique 0,01 et composition 0,001), le calcul s'arrête trop tôt : le NaCl et l'acide citrique, qui convergent lentement, ne sont pas stabilisés. Le résultat de référence est atteint quand leurs débits ne varient plus entre deux calculs : environ 37,5 kg/h de NaCl et 0,83 kg/h d'acide citrique à l'entrée de l'évaporateur.

Bilan analytique
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Soit :math:`r = 0{,}8` la fraction recyclée et :math:`\eta = 0{,}862` la fraction du lactose récupérée dans le gâteau. Le lactose entrant dans l'évaporateur est le lactose du concentré (43 kg/h) plus le lactose recyclé :

.. math::

   L_{\text{sirop}} = \frac{L_{\text{concentré}}}{1 - r\,(1 - \eta)}
   = \frac{43}{1 - 0{,}8 \times 0{,}138} = 48{,}34 \ \text{kg/h}

Le lactose cristallisé passe de :math:`0{,}862 \times 43 = 37{,}07` à :math:`0{,}862 \times 48{,}34 = 41{,}67` kg/h, soit +4,60 kg/h.

Le NaCl et l'acide citrique ne cristallisent pas : le gâteau n'en retient que 5 %. Ils s'accumulent dans la boucle, jusqu'à ce que la purge les évacue :

.. math::

   S_{\text{NaCl}} = \frac{9}{1 - 0{,}95\,r} = 37{,}5 \ \text{kg/h}, \qquad
   S_{\text{citrique}} = \frac{0{,}2}{1 - 0{,}95\,r} = 0{,}83 \ \text{kg/h}

Sans purge (:math:`r = 1`), ces débits ne seraient plus bornés : la purge est indispensable.

Résultats DWSIM
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Deux simulations avec recyclage sont comparées au cas de référence.

.. list-table::
   :header-rows: 1
   :widths: 40 20 20 20

   * - Grandeur
     - Sans recyclage
     - Recyclage, pourcentages d'origine
     - Recyclage, sirop à 60 %
   * - Matière sèche du sirop
     - 60 %
     - 68,7 %
     - 60 %
   * - MELANGE (kg/h)
     - 261,0
     - 323,8
     - 342,3
   * - VAPEUR (kg/h)
     - 174,0
     - 197,6
     - 192,8
   * - SIROP (kg/h)
     - 87,0
     - 126,2
     - 149,4
   * - LIQUEUR_MERE (kg/h)
     - 45,9
     - 78,6
     - 101,6
   * - RECYCLE (kg/h)
     - 0
     - 62,85
     - 81,3
   * - PURGE (kg/h)
     - 45,9
     - 15,71
     - 20,3
   * - Produit final (kg/h)
     - 39,46
     - 45,78
     - 44,96
   * - Lactose cristallisé (kg/h)
     - 37,07
     - 41,67
     - 40,92
   * - Rendement global
     - 86,2 %
     - 96,9 %
     - 95,2 %
   * - Pureté en lactose
     - 93,9 %
     - 91,0 %
     - 91,0 %
   * - Lactose perdu dans la purge (kg/h)
     - 5,93
     - 1,33
     - 2,08

Dans la deuxième colonne, les pourcentages de séparation du cas de référence sont gardés tels quels. Le recyclage apporte alors de la matière sèche à l'évaporateur, et le sirop passe à 68,7 % de matière sèche. Le rendement de 96,9 % mélange donc deux effets : le recyclage et une concentration plus forte, alors que le rendement de la centrifugeuse reste imposé à 86,2 % par passage, ce qui n'est pas cohérent avec un sirop plus concentré.

La troisième colonne compare à concentration égale. Pour garder le sirop à 60 %, on ajuste quatre pourcentages : eau de l'évaporateur 76,34 %, eau de la centrifugeuse 8,38 %, lactose de la centrifugeuse 79,73 %, eau du séchoir 57,57 %. Le rendement de la centrifugeuse baisse par passage (79,73 % au lieu de 86,2 %) : le NaCl accumulé augmente la matière sèche, donc l'eau du sirop à 60 %, donc la quantité de lactose qui reste dissous. L'effet du recyclage seul est ainsi de **+9,0 points** de rendement (de 86,2 à 95,2 %), et non de +10,7.

Balayage de la fraction recyclée
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Le modèle Python avec boucle de recyclage (60 % de matière sèche, 15 °C) donne :

.. list-table::
   :header-rows: 1
   :widths: 16 16 16 16 18 18

   * - Fraction recyclée
     - Rendement (%)
     - Pureté (%)
     - Énergie (kW)
     - Énergie spécifique (kWh/kg)
     - NaCl dans le sirop (kg/h)
   * - 0 %
     - 88,0
     - 93,9
     - 123,7
     - 3,27
     - 9,0
   * - 20 %
     - 89,7
     - 93,7
     - 127,2
     - 3,30
     - 11,1
   * - 40 %
     - 91,6
     - 93,4
     - 130,9
     - 3,32
     - 14,5
   * - 60 %
     - 93,6
     - 92,7
     - 135,1
     - 3,36
     - 20,9
   * - 80 %
     - 95,8
     - 91,0
     - 140,6
     - 3,41
     - 37,5
   * - 90 %
     - 97,2
     - 88,7
     - 145,1
     - 3,47
     - 62,1

À 80 % de recyclage, le modèle Python donne 95,8 % de rendement, 91,0 % de pureté et 193,0 kg/h de vapeur : ces valeurs sont proches de la simulation DWSIM à 60 % de matière sèche (95,2 %, 91,0 % et 192,8 kg/h).

.. figure:: _static/opt_recyclage.png
   :alt: Rendement et pureté en fonction de la fraction recyclée
   :width: 80%
   :align: center
   :name: fig-opt-recyclage

   Rendement et pureté selon la fraction de liqueur mère recyclée, Python et DWSIM.

.. figure:: _static/opt_energie.png
   :alt: Énergie spécifique en fonction de la fraction recyclée
   :width: 80%
   :align: center
   :name: fig-opt-energie

   Énergie spécifique selon la fraction recyclée.

Le rendement augmente presque linéairement avec la fraction recyclée, alors que la pureté baisse de plus en plus vite, car le NaCl s'accumule dans la boucle (62 kg/h à 90 % de recyclage, contre 9 kg/h sans recyclage). Avec le seuil de pureté de 90 %, la fraction recyclée maximale est d'environ **86 %**. Le choix de 80 % est proche de cette limite. Avec un seuil de 92 %, elle tombe à environ 71 %.

Comparaison des scénarios
----------------------------------------------------------------------

.. csv-table:: Scénarios comparés (modèle Python)
   :file: ../Resultats/scenarios_optimisation.csv
   :delim: ;
   :encoding: utf-8-sig
   :header-rows: 1
   :widths: 40 12 12 12 12 12

Les compromis qui apparaissent sont les suivants.

* **Rendement et énergie.** Le recyclage de 80 % (S4) gagne 7,9 points de rendement et produit 9 % de lactose en plus, mais l'énergie augmente de 13,6 % (de 123,7 à 140,6 kW) : l'énergie spécifique monte de 4 %. Concentrer le sirop à 65 % (S1) gagne 2,5 points pour 3,5 % d'énergie en plus, et l'énergie spécifique reste presque inchangée.
* **Rendement et pureté.** Seul le recyclage dégrade la pureté, de 93,9 à 91,0 % à 80 %. Les autres leviers la laissent à 94 %.
* **Combinaison.** Un sirop à 65 % avec 50 % de recyclage (S5) donne 94,2 % de rendement avec une pureté de 93,1 %, soit presque le rendement du recyclage de 80 % pour une pureté plus élevée. Dans l'ensemble, sous les contraintes de l'étude (sirop à 65 % au plus, pureté d'au moins 92 %), le meilleur rendement est obtenu avec un sirop à 65 % et une fraction recyclée d'environ 70 % : 95,9 % de rendement pour 139,7 kW.

L'énergie du scénario S2 (cristallisation à 10 °C) est la même que celle de la référence, car la réfrigération n'est pas comptée.

Évaporation à plusieurs effets (perspective)
----------------------------------------------------------------------

L'évaporation de l'eau représente environ 113 kW sur 123 kW. Dans un évaporateur à plusieurs effets, la vapeur du premier effet chauffe le deuxième, ce qui réutilise la même énergie. Avec des économies de vapeur classiques de 1,8 pour deux effets et de 2,6 pour trois effets, l'énergie passerait de 123,4 kW à environ 73 kW et 54 kW.

.. note::

   Ce sont des ordres de grandeur classiques, pas des résultats de la simulation. Ils ne sont pas calculés dans ce projet.

L'estimation de recompression mécanique de vapeur (MVR) de l'interface est un autre moyen de réduire cette énergie (voir :doc:`06_gui`).

Incertitudes
----------------------------------------------------------------------

Les résultats dépendent de deux hypothèses que le modèle ne peut pas confirmer : la solubilité du lactose, tirée d'une corrélation dans l'eau pure, et la rétention de 5 % de liqueur mère dans le gâteau.

.. csv-table:: Effet des hypothèses sur les résultats
   :file: ../Resultats/incertitudes.csv
   :delim: ;
   :encoding: utf-8-sig
   :header-rows: 1
   :widths: 28 18 18 18 18

* **Solubilité :** une erreur de 10 % déplace le rendement de plus ou moins 1,3 point sans recyclage, et de plus ou moins 0,5 point avec recyclage ; la pureté ne change pas.
* **Rétention :** elle agit surtout sur la pureté (de 94,6 à 92,9 % sans recyclage, et de 93,2 à 88,4 % avec recyclage de 80 %). Le rendement global augmente avec la rétention parce qu'il compte le lactose dissous resté dans le gâteau, ce qui n'est pas une vraie amélioration.
* **Le recyclage amplifie l'incertitude sur la pureté :** avec 10 % de rétention, la pureté à 80 % de recyclage passe sous le seuil de 90 %.

Limites du modèle et extrapolation industrielle
----------------------------------------------------------------------

* **Équilibre thermodynamique.** Les rendements sont des maxima : l'équilibre est supposé atteint à chaque palier. La cinétique de nucléation et de croissance, la taille des cristaux et le temps de séjour ne sont pas modélisés, donc l'optimisation du refroidissement n'est discutée que par la température finale.
* **Solubilité dans l'eau pure.** Les sels et les protéines résiduelles modifient la solubilité et la forme des cristaux. Avec le recyclage, le NaCl s'accumule (jusqu'à 37,5 kg/h) : l'effet réel est probablement plus fort que celui du modèle, et il n'est pas quantifié ici.
* **Viscosité et encrassement.** Ils limitent la concentration du sirop en pratique et ne sont pas calculés.
* **Énergie incomplète.** Seule l'énergie thermique de chauffage et d'évaporation est comptée : l'ultrafiltration, l'osmose inverse, les pompes, la réfrigération et la centrifugation sont exclues, et aucun coût économique n'est calculé.
* **Pureté du produit.** Une pureté de 91 à 94 % est celle d'un lactose brut. Un lactose alimentaire ou pharmaceutique demande une étape de raffinage (redissolution, décoloration, recristallisation) qui est hors du périmètre de l'étude.
* **Absence de données d'usine.** Aucune mesure ne valide les hypothèses de séparation (98 % de rétention en ultrafiltration, 5 % de rétention de liqueur mère). Le passage à l'échelle industrielle demande des essais : rendement réel, teneur en lactose de la liqueur mère, granulométrie des cristaux et pureté après recyclage.

Reproduire l'étude
----------------------------------------------------------------------

Le script ``Resultats/etude_optimisation.py`` produit les deux tableaux (``scenarios_optimisation.csv`` et ``incertitudes.csv``) et les trois figures de ce chapitre. Il nécessite la bibliothèque ``matplotlib`` et se lance depuis la racine du dépôt :

.. code-block:: text

   python Resultats/etude_optimisation.py

Les images sont enregistrées dans ``Resultats/`` et dans ``docs/_static``.
