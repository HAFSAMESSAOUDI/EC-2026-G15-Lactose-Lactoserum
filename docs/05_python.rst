Développement et simulation avec Python
======================================================================

Rôle du modèle Python
----------------------------------------------------------------------

Le modèle Python reprend le même procédé que DWSIM (voir :doc:`04_dwsim`), sur la même base de calcul de 1000 kg/h de lactosérum, et il calcule ce que DWSIM ne calcule pas ici :

* la solubilité du lactose en fonction de la température ;
* la cristallisation par refroidissement étagé, avec l'eau de cristallisation de l'α-lactose monohydraté ;
* la rétention de liqueur mère dans le gâteau et le séchage ;
* un bilan énergétique de l'évaporation, avec la température d'ébullition et la chaleur latente.

Le modèle suit le procédé opération par opération : alimentation, ultrafiltration, osmose inverse, évaporation sous vide, cristallisation, séparation solide-liquide et séchage.

Architecture du code
----------------------------------------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 38 62

   * - Fichier
     - Contenu
   * - ``Python/models/scenarios.py``
     - Paramètres nominaux et valeurs par défaut
   * - ``Python/models/solver.py``
     - Enchaînement des opérations et bilans du procédé
   * - ``Python/models/balances.py``
     - Courants de matière et vérification des bilans
   * - ``Python/models/sol_liq_eq.py``
     - Solubilité, cristallisation, rendement, séparation et séchage
   * - ``Python/models/thermodynamics.py``
     - Capacité thermique, température de saturation, chaleur latente et puissances thermiques
   * - ``GUI/utils/mvr.py``
     - Estimation complémentaire de la recompression mécanique de vapeur (interface graphique, voir :doc:`06_gui`)

Données d'entrée
----------------------------------------------------------------------

Les paramètres du scénario nominal sont définis dans ``scenarios.py``.

.. list-table::
   :header-rows: 1
   :widths: 40 25 35

   * - Paramètre
     - Valeur nominale
     - Rôle
   * - Débit d'alimentation
     - 1000 kg/h
     - Lactosérum entrant, à 30 °C et 101,325 kPa
   * - Composition de l'alimentation
     - eau 93,8 %, lactose 4,3 %, protéines 1,0 %, minéraux 0,9 %
     - Fractions massiques
   * - Rétention des protéines (UF)
     - 98 %
     - Fraction des protéines envoyée au rétentat
   * - Matière sèche cible, osmose inverse
     - 20 %
     - Fixe l'eau retirée
   * - Matière sèche cible, évaporateur
     - 60 %
     - Fixe l'eau évaporée
   * - Évaporateur
     - 71 °C, 30 kPa abs.
     - Conditions de calcul de l'évaporation
   * - Paliers de cristallisation
     - 45, 30 et 15 °C
     - Températures d'équilibre successives
   * - Rétention de liqueur mère
     - 5 %
     - Fraction de la phase liquide entraînée dans le gâteau
   * - Prise en compte de l'hydratation
     - Activée
     - α-lactose monohydraté et eau liée
   * - Séchage
     - Activé
     - Retire l'eau libre entraînée, pas l'eau cristalline

Le temps de cristallisation (6 h) et l'agitation (100 tr/min) sont des paramètres informatifs : ils n'interviennent pas dans le calcul, car la cinétique n'est pas modélisée.

Méthodes numériques
----------------------------------------------------------------------

Le calcul est **séquentiel et explicite** : chaque opération prend en entrée les courants de l'opération précédente et applique des formules fermées. Il n'y a ni boucle de recyclage, ni système d'équations à résoudre par itération. La convergence numérique n'est donc pas un sujet pour le cas nominal ; ce sont les contrôles de bilans et de cohérence physique (voir plus bas) qui valident le résultat.

La température de saturation de l'eau est obtenue en inversant l'équation d'Antoine. La chaleur latente est calculée par une corrélation quadratique ajustée sur les tables IAPWS-IF97. La capacité thermique du mélange dépend de la température et de la composition, avec les corrélations de Choi et Okos (1986).

Équations et fonctions du code
----------------------------------------------------------------------

**Ultrafiltration.** Seules les protéines sont séparées :

.. math::

   m_{\text{prot, rétentat}} = 10 \times 0{,}98 = 9{,}8 \ \text{kg/h}, \qquad
   m_{\text{prot, perméat}} = 10 \times 0{,}02 = 0{,}2 \ \text{kg/h}

**Osmose inverse.** La matière sèche est de 43 + 0,2 + 9 = 52,2 kg/h. Pour 20 % de matière sèche :

.. math::

   \dot m_{\text{OI}} = \frac{52{,}2}{0{,}20} = 261 \ \text{kg/h}, \qquad
   \dot m_{\text{eau retirée}} = 938 - (261 - 52{,}2) = 729{,}2 \ \text{kg/h}

**Évaporation.** Pour 60 % de matière sèche :

.. math::

   \dot m_{\text{concentrat}} = \frac{52{,}2}{0{,}60} = 87 \ \text{kg/h}, \qquad
   \dot m_{\text{vapeur}} = 208{,}8 - 34{,}8 = 174{,}0 \ \text{kg/h}

**Solubilité du lactose** (kg de lactose anhydre par kg d'eau libre, :math:`T` en °C) :

.. math::

   S(T) = \frac{10{,}9109 \, e^{0{,}02804\,T}}{100}

Cette corrélation est attribuée, dans le code, à McLeod (2007).

**Cristallisation avec hydratation.** Le cristal est de l'α-lactose monohydraté : chaque kg de lactose anhydre fixe

.. math::

   \alpha_w = \frac{18{,}015}{342{,}30} = 0{,}05263 \ \text{kg d'eau}

Cette eau n'est plus disponible pour dissoudre le lactose. À une température :math:`T`, la masse de lactose anhydre cristallisée est :

.. math::

   m_{\text{crist}} = \frac{m_{\text{lactose}} - S(T)\, m_{\text{eau}}}{1 - \alpha_w \, S(T)}, \qquad
   m_{\text{eau cristal}} = \alpha_w \, m_{\text{crist}}

Le rendement de cristallisation est :

.. math::

   R = \frac{m_{\text{crist}}}{m_{\text{lactose initial}}} \times 100

**Séparation solide-liquide.** Le gâteau retient 5 % de chaque constituant de la liqueur mère, et la totalité des cristaux. Le séchage retire uniquement l'eau libre entraînée.

**Énergie.** Avec :math:`\dot m` le débit du perméat de l'osmose inverse et :math:`C_p` la capacité thermique du mélange :

.. math::

   P_{\text{pré}} = \frac{\dot m \, C_p \, (T_{\text{évap}} - T_{\text{entrée}})}{3600}, \qquad
   P_{\text{vap}} = \frac{\dot m_{\text{vapeur}} \, h_{fg}}{3600}

Correspondance entre les équations et les fichiers :

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Équation
     - Fichier
   * - Composition et débits d'entrée
     - ``scenarios.py``, ``balances.py``
   * - Ultrafiltration, osmose inverse, évaporation
     - ``solver.py``, ``balances.py``
   * - Solubilité, cristallisation, rendement
     - ``sol_liq_eq.py``
   * - Séparation solide-liquide et séchage
     - ``sol_liq_eq.py``
   * - Température de saturation, chaleur latente, puissances
     - ``thermodynamics.py``

Résultats du cas nominal
----------------------------------------------------------------------

**Cristallisation.** Le refroidissement en trois paliers donne :

.. list-table::
   :header-rows: 1
   :widths: 20 20 30 30

   * - Palier
     - Solubilité S
     - Anhydre cristallisé au palier (kg/h)
     - Anhydre cumulé (kg/h)
   * - 45 °C
     - 0,38535
     - 30,202
     - 30,202
   * - 30 °C
     - 0,25304
     - 4,453
     - 34,656
   * - 15 °C
     - 0,16616
     - 2,890
     - 37,546

À 15 °C, 37,546 kg/h de lactose anhydre ont cristallisé, soit 39,522 kg/h de monohydrate (l'eau incorporée dans les cristaux est de 1,976 kg/h). Le rendement est de :math:`37{,}546 / 43 = 87{,}32` %. Il reste 5,454 kg/h de lactose dissous et 32,824 kg/h d'eau libre.

**Séparation et séchage.**

.. list-table::
   :header-rows: 1
   :widths: 40 20 20 20

   * - Courant (kg/h)
     - Eau
     - Lactose
     - Total
   * - Gâteau humide
     - 3,617
     - 37,819
     - 41,896
   * - Liqueur mère
     - 31,183
     - 5,181
     - 45,104
   * - Produit sec
     - 1,976
     - 37,819
     - 40,255

Les protéines (0,010 kg/h dans le gâteau) et les minéraux (0,450 kg/h dans le gâteau, 8,550 kg/h dans la liqueur mère) complètent les totaux. Le séchoir évapore 1,641 kg/h d'eau libre. La pureté en lactose du produit sec est de 93,95 %.

**Énergie.**

.. list-table::
   :header-rows: 1
   :widths: 60 40

   * - Grandeur
     - Résultat
   * - Température de saturation de l'eau à 30 kPa
     - 69,18 °C
   * - Élévation du point d'ébullition due au lactose
     - 1,85 °C
   * - Température effective de l'évaporateur
     - 71,03 °C
   * - Capacité thermique moyenne du mélange
     - 3,6597 kJ/(kg·K)
   * - Préchauffage
     - 10,88 kW
   * - Vaporisation
     - 112,85 kW
   * - Total
     - 123,73 kW
   * - Chaleur de cristallisation
     - −0,473 kW (exothermique)

Effet de la concentration du sirop
----------------------------------------------------------------------

Le rendement dépend de la quantité d'eau qui reste dans le sirop : plus il est concentré, moins il y a d'eau pour garder le lactose dissous. Avec les relations ci-dessus, à 15 °C :

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Matière sèche du sirop
     - Rendement de cristallisation
   * - 50 %
     - 80,5 %
   * - 55 %
     - 84,2 %
   * - 60 %
     - 87,3 %
   * - 65 %
     - 89,9 %
   * - 70 %
     - 92,2 %

Le rendement augmente avec la concentration, avec un gain qui diminue. Ces valeurs sont calculées avec les relations du modèle (solubilité à 15 °C et hydratation) ; elles remplacent celles d'une version précédente du document, qui n'utilisaient pas la même corrélation de solubilité.

Contrôles de cohérence
----------------------------------------------------------------------

**Fermeture des bilans.** Le bilan est fermé composant par composant à chaque étape (par exemple 9,8 + 990,2 = 1000 kg/h pour l'ultrafiltration). Pour l'ensemble du procédé, la somme des sorties vaut l'alimentation :

.. math::

   9{,}8 + 729{,}2 + 174{,}0 + 45{,}104 + 1{,}641 + 40{,}255 = 1000{,}000 \ \text{kg/h}

Ce sont, dans l'ordre : le rétentat UF, l'eau de l'osmose inverse, la vapeur de l'évaporateur, la liqueur mère, la vapeur du séchoir et le produit sec.

**Cohérence physique.**

* La solution résiduelle est saturée à 15 °C : 5,454 / 32,824 = 0,16616 kg de lactose par kg d'eau, soit exactement :math:`S(15)`.
* L'eau de cristallisation est bien déduite de l'eau libre : 34,8 − 1,976 = 32,824 kg/h.
* La température effective de l'évaporateur (69,18 + 1,85 = 71,03 °C) est cohérente avec les 71 °C du scénario.
* Les refroidissements successifs conduisent au même résultat final que le refroidissement direct à 15 °C : à l'équilibre, le rendement ne dépend que de la température finale. Les paliers servent à la cinétique et à la taille des cristaux, que le modèle ne traite pas.

**Cohérence énergétique.** Les puissances se retrouvent à la main :

.. math::

   P_{\text{pré}} = \frac{261 \times 3{,}6597 \times 41}{3600} = 10{,}88 \ \text{kW}, \qquad
   P_{\text{vap}} = \frac{174 \times 2334{,}76}{3600} = 112{,}85 \ \text{kW}

**Comparaison avec DWSIM.** Les deux modèles donnent des résultats proches sur le cas sans recyclage : 37,07 kg/h de lactose dans le gâteau pour DWSIM contre 37,82 kg/h pour Python, et 123,4 kW contre 123,73 kW pour l'énergie (voir :doc:`03_modelisation`).

Installation et exécution
----------------------------------------------------------------------

.. Commandes à compléter avec celles réellement utilisées par le groupe :
.. création de l'environnement, installation des dépendances (fichier requirements
.. du dossier Python/), commande de lancement du scénario nominal, commande de
.. lancement de l'interface graphique.

Le scénario nominal est défini dans ``Python/models/scenarios.py`` et exécuté par ``Python/models/solver.py``. Les valeurs de ce document sont celles obtenues en exécutant ce scénario nominal.

Hypothèses et limites
----------------------------------------------------------------------

* **UF idéalisée :** le lactose, l'eau et les minéraux passent intégralement au perméat ; seules les protéines sont séparées.
* **OI idéalisée :** seule l'eau est retirée, la rétention des solutés est totale.
* **Solubilité dans l'eau pure :** l'effet des sels et des protéines résiduelles sur la solubilité est négligé.
* **Équilibre à chaque palier :** la cinétique de nucléation et de croissance, la taille des cristaux et leur distribution ne sont pas modélisées.
* **Rétention de 5 % :** elle s'applique à chaque constituant de la liqueur mère ; ce n'est pas une humidité de 5 % du gâteau.
* **Séchage conceptuel :** seule l'eau libre est évaporée, l'eau de cristallisation reste dans le monohydrate.
* **Énergie :** les estimations d'élévation du point d'ébullition, surtout pour les minéraux, sont approximatives ; les pertes thermiques, les pompes, l'agitation et la centrifugation ne sont pas incluses.
* **MVR :** le module de recompression de vapeur de l'interface est une estimation complémentaire, sans valeur nominale présentée ici (voir :doc:`06_gui`).
