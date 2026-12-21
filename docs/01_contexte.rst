Présentation et contexte industriel
======================================================================

Sujet attribué
----------------------------------------------------------------------

Valorisation du lactosérum en lactose cristallisé : optimisation de la concentration sous vide et de la cristallisation contrôlée.

Le produit
----------------------------------------------------------------------

Le lactose est le sucre du lait. Cristallisé, il se présente sous forme d'α-lactose monohydraté, utilisé comme ingrédient alimentaire et comme excipient en pharmacie. L'objectif du procédé est d'obtenir un lactose cristallisé sec, avec le meilleur rendement possible.

La cristallisation industrielle du lactose se fait sous forme d'α-lactose monohydraté, à partir du perméat de lactosérum concentré [Halfwerk2023b]_. Un lactose de qualité pharmacopée (USP) est obtenu par cristallisation, centrifugation puis séchage direct [US4316749]_.

Les matières premières
----------------------------------------------------------------------

La matière première est le lactosérum, co-produit de la fabrication du fromage. Le lactose industriel provient surtout du lactosérum doux, sous-produit de la fabrication fromagère [Bonnemann1984]_. Il contient environ 93 à 94 % d'eau et 4,5 à 5 % de lactose, avec des protéines et des sels minéraux. Dans la simulation, le lactosérum est modélisé avec quatre composés (eau, lactose, chlorure de sodium, acide citrique), à 1000 kg/h.

Après ultrafiltration, qui retient les protéines, le perméat contient environ 5 % en masse de lactose, avec d'autres composés solubles comme l'acide citrique [US11174523]_.

Les enjeux industriels
----------------------------------------------------------------------

* Valoriser un co-produit abondant de l'industrie laitière.
* Limiter la consommation d'énergie : l'évaporation de l'eau représente la plus grande part de l'énergie du procédé (environ 113 kW sur 124 kW dans le cas de base). La cristallisation industrielle du lactose est un procédé gourmand en énergie [Halfwerk2023b]_.
* Améliorer le rendement : une partie du lactose reste dissoute dans la liqueur mère, car sa solubilité limite la cristallisation. Dans le procédé industriel classique, environ 30 % du lactose du perméat n'est pas récupéré [US11174523]_, et la liqueur mère (perméat délactosé) contient encore environ 20 % en masse de lactose [Halfwerk2023a]_.
* Garantir la pureté du produit final.

Les objectifs quantifiés de l'étude
----------------------------------------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 30 25 45

   * - Objectif
     - Valeur visée
     - Justification
   * - Base de calcul
     - 1000 kg/h de lactosérum
     - Choix de l'étude
   * - Concentration du sirop avant cristallisation
     - 60 % de matière sèche (étude entre 50 et 70 %)
     - Industriellement, le perméat est évaporé à 58-62 % de matière sèche [US9315533]_ ou 60-65 % [US4316749]_
   * - Température de cristallisation
     - 15 °C
     - Température finale de la boue de cristaux de 8 à 25 °C dans le procédé industriel [US9315533]_
   * - Rendement en lactose cristallisé, sans recyclage
     - 86,2 % (37,07 kg/h sur 43 kg/h)
     - Résultat de la simulation
   * - Rendement avec recyclage de 80 % de la liqueur mère
     - 96,9 % (41,67 kg/h)
     - Résultat de la simulation

Le périmètre du procédé
----------------------------------------------------------------------

Le procédé simulé va du lactosérum au lactose cristallisé séché : ultrafiltration, osmose inverse, chauffage, évaporation sous vide, refroidissement, centrifugation et séchage. Cette suite d'étapes suit le schéma industriel : ultrafiltration, concentration du perméat par osmose inverse puis évaporation, cristallisation par refroidissement, centrifugation et séchage en lit fluidisé [Halfwerk2023b]_ [US9315533]_. La boucle de recyclage de la liqueur mère est étudiée comme amélioration.

Ne sont pas dans le périmètre : le prétraitement du lactosérum (écrémage, pasteurisation), la cinétique de cristallisation, la taille des cristaux, la viscosité du sirop et le dimensionnement des équipements.

Sources des données
----------------------------------------------------------------------

Les données sont de trois types, qu'il faut distinguer.

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Type
     - Données concernées
   * - Données réelles d'usine
     - Aucune. Cette étude n'utilise pas de mesures industrielles.
   * - Données bibliographiques
     - Concentration du perméat par évaporation (39 à 56 % de lactose) [WongHartel2014]_ [Halfwerk2023b]_ ; sursaturation industrielle de 1,5 à 2 [Visser1983]_ [Wong2012]_ [Yuping2006]_ ; concentration à 50-60 % de matière sèche [US9315533]_ [US4316749]_ ; solubilité du lactose, de l'ordre de 0,19 g de lactose par g d'eau à 12 °C [US9315533]_ ; évaporation à 65-70 °C puis refroidissement lent jusqu'à 20-25 °C [Halfwerk2023b]_ ; élévation du point d'ébullition des solutions concentrées de lactose sous vide [PINTO2025]_ (voir :doc:`10_references`).
   * - Hypothèses pédagogiques
     - Composition du lactosérum (93,8 % d'eau, 4,3 % de lactose, 1 % d'acide citrique, 0,9 % de NaCl) ; l'acide citrique représente les protéines et le NaCl les minéraux ; modèle thermodynamique de Raoult.

Autres sources et outils utilisés
----------------------------------------------------------------------

Des brevets complètent les données industrielles : la concentration sous vide du lactosérum à 65-80 % de matières sèches [US6048565]_, et une cristallisation à partir d'un concentré à 50-55 % de matières sèches, entré vers 43 °C puis refroidi jusqu'à environ 20 °C [US2439612]_. La solubilité du lactose entre 10 et 90 °C et un essai pilote de concentration à 50-60 % sont décrits dans un travail de l'Universidade Federal de Viçosa [UFV]_.

Côté modèles, le modèle Python utilise la corrélation de solubilité de McLeod [MCLEOD2007]_, les corrélations de capacité thermique de Choi et Okos [CHOIOKOS1986]_ et les tables IAPWS-IF97 pour ajuster la chaleur latente [IAPWS]_. Le procédé est simulé avec le logiciel DWSIM [DWSIM]_.
