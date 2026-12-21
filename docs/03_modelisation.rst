Modélisation du procédé
======================================================================

Démarche
----------------------------------------------------------------------

Le procédé est modélisé avec deux outils complémentaires, sur la même base de calcul (1000 kg/h de lactosérum) :

* **DWSIM** fournit les bilans de matière et d'énergie de toute la chaîne. C'est le modèle principal. Le cas étudié en détail est le **cas de référence, sans recyclage** ; le recyclage de la liqueur mère est traité plus bas comme une amélioration.
* **Python** calcule ce que DWSIM ne calcule pas ici : la solubilité du lactose en fonction de la température, la cristallisation avec l'eau de cristallisation, la rétention de liqueur mère et un bilan énergétique de l'évaporation (voir :doc:`05_python`).

Hypothèses générales
----------------------------------------------------------------------

* Régime permanent, base de calcul de 1000 kg/h de lactosérum à 30 °C et 1,01325 bar.
* Quatre composés dans DWSIM : eau, lactose, chlorure de sodium (les minéraux) et acide citrique (qui remplace les protéines). Composition massique : eau 93,8 %, lactose 4,3 %, acide citrique 1,0 %, NaCl 0,9 %. Ces valeurs sont des hypothèses de modélisation (voir :doc:`10_references`).
* Chaque séparation (ultrafiltration, osmose inverse, évaporation, centrifugation, séchage) est représentée par un séparateur de composés : un pourcentage du débit de chaque composé sort par la première sortie du bloc. Ces pourcentages sont des hypothèses, pas des données publiées.
* Le lactose est modélisé sous forme anhydre dans DWSIM. Le produit réel est de l'α-lactose monohydraté (voir :doc:`01_contexte`) : l'eau de cristallisation est prise en compte dans le modèle Python (voir plus bas).
* DWSIM ne calcule pas la cristallisation solide-liquide : elle est imposée par les pourcentages de la centrifugeuse.

Le modèle thermodynamique : loi de Raoult
----------------------------------------------------------------------

Le paquet thermodynamique choisi dans DWSIM est la **loi de Raoult**. Elle suppose une solution idéale : la pression partielle de chaque composé au-dessus du liquide est proportionnelle à sa fraction molaire dans le liquide.

.. math::

   y_i \, P = x_i \, P_i^{\text{sat}}(T)

où :math:`x_i` et :math:`y_i` sont les fractions molaires du composé *i* dans le liquide et dans la vapeur, :math:`P` la pression et :math:`P_i^{\text{sat}}` la pression de vapeur saturante du composé pur.

Ce choix a trois conséquences pour l'étude :

* Il ne demande aucun paramètre d'interaction entre composés, ce qui convient à un mélange où ces paramètres ne sont pas disponibles (lactose, acide citrique).
* Seule l'eau est volatile à ces températures. Le lactose, le NaCl et l'acide citrique restent dans le liquide, ce qui est cohérent avec la séparation « eau vers VAPEUR, autres composés 0 % » de l'évaporateur.
* Le NaCl n'est pas traité comme un électrolyte et l'on néglige les écarts à l'idéalité des solutions concentrées de sucre. Les enthalpies calculées pour le chauffage et le refroidissement sont donc des estimations.

Bilan sur un séparateur
----------------------------------------------------------------------

Pour un composé *i*, si une fraction :math:`x_i` du débit entrant est envoyée vers la première sortie :

.. math::

   F_{i,\text{sortie 1}} = x_i \, F_{i,\text{entrée}}, \qquad
   F_{i,\text{sortie 2}} = (1 - x_i) \, F_{i,\text{entrée}}

Les pourcentages de chaque bloc sont donnés dans :doc:`04_dwsim`.

Cas de référence sans recyclage : bilans DWSIM
----------------------------------------------------------------------

Les débits du cas de référence, tels que calculés par DWSIM, sont les suivants.

.. list-table:: Bilan par composé, cas sans recyclage (kg/h)
   :header-rows: 1
   :widths: 34 16 16 16 18

   * - Courant
     - Eau
     - Lactose
     - NaCl
     - Acide citrique
   * - Lactosérum
     - 938,0
     - 43,0
     - 9,0
     - 10,0
   * - FILTRE (ultrafiltration)
     - 0
     - 0
     - 0
     - 9,8
   * - EAU (osmose inverse)
     - 729,2
     - 0
     - 0
     - 0
   * - CONCENTRE
     - 208,8
     - 43,0
     - 9,0
     - 0,2
   * - VAPEUR
     - 174,0
     - 0
     - 0
     - 0
   * - SIROP
     - 34,8
     - 43,0
     - 9,0
     - 0,2
   * - Cristaux de lactose (gâteau)
     - 3,58
     - 37,07
     - 0,45
     - 0,01
   * - LIQUEUR_MERE
     - 31,23
     - 5,93
     - 8,55
     - 0,19
   * - EAU_SECHAGE
     - 1,64
     - 0
     - 0
     - 0
   * - Lactose cristallisé (produit final)
     - 1,94
     - 37,07
     - 0,45
     - 0,01

Les relations qui fixent ces valeurs sont les suivantes.

**Osmose inverse.** Le concentré doit contenir 20 % de matière sèche. La matière sèche du perméat de l'ultrafiltration est de 43 + 9 + 0,2 = 52,2 kg/h, donc :

.. math::

   \dot m_{\text{concentré}} = \frac{52{,}2}{0{,}20} = 261 \ \text{kg/h}, \qquad
   \dot m_{\text{eau, restante}} = 261 - 52{,}2 = 208{,}8 \ \text{kg/h}

L'eau retirée est de 938 − 208,8 = 729,2 kg/h, soit 77,74 % de l'eau entrante.

**Évaporation.** Le sirop doit contenir 60 % de matière sèche. Le pourcentage d'eau retirée :math:`x_{\text{eau}}` fixe cette concentration :

.. math::

   \text{matière sèche du sirop} = \frac{52{,}2}{52{,}2 + (1 - x_{\text{eau}}) \cdot 208{,}8}

Pour :math:`x_{\text{eau}} = 0{,}8333`, le sirop pèse 87,0 kg/h et contient 60 % de matière sèche. Il reste 34,8 kg/h d'eau, et 174,0 kg/h partent en vapeur.

**Centrifugation et séchage.** Le gâteau retient 86,2 % du lactose, 10,28 % de l'eau, 5 % du NaCl et 5 % de l'acide citrique. Le séchoir élimine 45,93 % de l'eau du gâteau. Le produit final contient 37,07 kg/h de lactose pour un total de 39,46 kg/h :

.. math::

   \text{rendement} = \frac{37{,}07}{43} = 86{,}2 \ \%, \qquad
   \text{pureté en lactose} = \frac{37{,}07}{39{,}46} = 93{,}9 \ \%

Le bilan global ferme à 1000 kg/h.

Énergie
----------------------------------------------------------------------

DWSIM calcule la puissance du chauffage HT-1 (10,68 kW pour amener 261 kg/h de 30 à 71 °C) et celle des trois refroidisseurs.

.. list-table:: Puissances calculées par DWSIM
   :header-rows: 1
   :widths: 40 30 30

   * - Bloc
     - Température de sortie
     - Puissance (kW)
   * - HT-1 (chauffage)
     - 71 °C
     - 10,68
   * - CL-1 (refroidisseur)
     - 45 °C
     - 1,50
   * - CL-2 (refroidisseur)
     - 30 °C
     - 0,84
   * - CL-3 (refroidisseur)
     - 15 °C
     - 0,83

L'évaporateur est un séparateur de composés : DWSIM n'y calcule pas de puissance. Elle est estimée à la main à partir de la chaleur latente de l'eau, environ 2333 kJ/kg autour de 70 °C (tables de vapeur d'eau) :

.. math::

   Q_{\text{évaporation}} = \frac{\dot m_{\text{vapeur}} \times 2333}{3600}
   = \frac{174{,}0 \times 2333}{3600} \approx 112{,}8 \ \text{kW}

La puissance thermique de la partie chaude est donc d'environ 112,8 + 10,68 = 123,4 kW. L'évaporation représente plus de 90 % de ce total, ce qui en fait le principal poste d'énergie du procédé.

La température de 71 °C n'est pas arbitraire : sous 30 kPa, l'eau bout à 69,18 °C, et l'élévation du point d'ébullition due au lactose est estimée à 1,85 °C, soit une température effective de 71,03 °C (voir :doc:`10_references`).

Calculs complémentaires en Python
----------------------------------------------------------------------

Le modèle Python reprend le même sirop (87 kg/h, 60 % de matière sèche) et calcule la cristallisation à partir de la solubilité du lactose.

**Solubilité.** Elle est exprimée en kg de lactose anhydre dissous par kg d'eau libre :

.. math::

   S(T) = \frac{10{,}9109 \, e^{0{,}02804\, T}}{100} \qquad (T \text{ en } ^\circ\text{C})

Cette corrélation est celle du code, attribuée à McLeod (2007). Elle donne :math:`S = 0{,}385` à 45 °C, 0,253 à 30 °C et 0,166 à 15 °C.

**Eau de cristallisation.** Le cristal est de l'α-lactose monohydraté : chaque kg de lactose anhydre fixe

.. math::

   \alpha_w = \frac{M_{\text{eau}}}{M_{\text{lactose}}} = \frac{18{,}015}{342{,}30} = 0{,}0526 \ \text{kg d'eau}

Cette eau n'est plus disponible pour dissoudre le lactose. À chaque palier de température, la masse de lactose anhydre cristallisée est :

.. math::

   m_{\text{cristallisé}} = \frac{m_{\text{lactose initial}} - S(T)\, m_{\text{eau initiale}}}{1 - \alpha_w \, S(T)}

**Résultats.** Le refroidissement en trois paliers donne :

.. list-table:: Cristallisation étagée (kg/h de lactose anhydre)
   :header-rows: 1
   :widths: 25 25 25 25

   * - Palier
     - Solubilité S
     - Cristallisé au palier
     - Cumulé
   * - 45 °C
     - 0,385
     - 30,20
     - 30,20
   * - 30 °C
     - 0,253
     - 4,45
     - 34,66
   * - 15 °C
     - 0,166
     - 2,89
     - 37,55

À 15 °C, 37,55 kg/h de lactose anhydre ont cristallisé, soit 39,52 kg/h de monohydrate (l'eau de cristallisation est de 1,98 kg/h). Le rendement de cristallisation est :

.. math::

   R = \frac{37{,}55}{43} = 87{,}3 \ \%

Il reste 5,45 kg/h de lactose dissous. La centrifugeuse retient 5 % de la liqueur mère dans le gâteau ; après séchage, le produit sec est de 40,26 kg/h.

Comparaison DWSIM et Python
----------------------------------------------------------------------

.. list-table:: Cas sans recyclage, DWSIM et Python
   :header-rows: 1
   :widths: 40 30 30

   * - Grandeur
     - DWSIM
     - Python
   * - Lactose dans le gâteau (kg/h)
     - 37,07
     - 37,82
   * - Rendement sur le lactose du gâteau
     - 86,2 %
     - 87,95 %
   * - Gâteau humide (kg/h)
     - 41,10
     - 41,90
   * - Liqueur mère (kg/h)
     - 45,90
     - 45,10
   * - Produit sec (kg/h)
     - 39,46
     - 40,26
   * - Pureté en lactose du produit sec
     - 93,9 %
     - 93,95 %
   * - Chauffage / préchauffage (kW)
     - 10,68
     - 10,88
   * - Évaporation (kW)
     - 112,8 (calcul à la main)
     - 112,85
   * - Total (kW)
     - 123,4
     - 123,73

Les deux modèles concordent à environ 2 % près sur le lactose et à 0,3 % sur l'énergie. Les écarts viennent de trois choses :

* Dans DWSIM, le rendement de la centrifugeuse est imposé (86,2 %) ; dans Python, il découle de la solubilité à 15 °C.
* Python compte l'eau de cristallisation (1,98 kg/h) dans le produit, DWSIM non.
* Python utilise une capacité thermique calculée du mélange (3,66 kJ/(kg·K)) et une chaleur latente prise à la température de saturation (2334,76 kJ/kg à 69,18 °C).

Amélioration : recyclage de la liqueur mère
----------------------------------------------------------------------

Soit :math:`r = 0{,}8` la fraction de liqueur mère recyclée et :math:`\eta = 0{,}862` la fraction du lactose récupérée dans le gâteau. Le lactose entrant dans l'évaporateur est la somme du lactose du concentré (43 kg/h) et du lactose recyclé :

.. math::

   L_{\text{sirop}} = L_{\text{concentré}} + r \, (1 - \eta) \, L_{\text{sirop}}
   \quad\Longrightarrow\quad
   L_{\text{sirop}} = \frac{L_{\text{concentré}}}{1 - r\,(1 - \eta)}

Application numérique :

.. math::

   L_{\text{sirop}} = \frac{43}{1 - 0{,}8 \times 0{,}138} = 48{,}34 \ \text{kg/h}
   \qquad
   L_{\text{cristaux}} = 0{,}862 \times 48{,}34 = 41{,}67 \ \text{kg/h}

Sans recyclage, le lactose cristallisé est de :math:`0{,}862 \times 43 = 37{,}07` kg/h. Le recyclage augmente donc la production de 4,60 kg/h, et le rendement passe à 41,67 / 43 = 96,9 %.

**Accumulation des impuretés.** Le gâteau ne retient que 5 % du NaCl et 5 % de l'acide citrique. Le même bilan donne, pour le NaCl et l'acide citrique entrant dans l'évaporateur :

.. math::

   S_{\text{NaCl}} = \frac{9}{1 - 0{,}8 \times 0{,}95} = 37{,}5 \ \text{kg/h}
   \qquad
   S_{\text{citrique}} = \frac{0{,}2}{1 - 0{,}8 \times 0{,}95} = 0{,}83 \ \text{kg/h}

Le NaCl du produit passe ainsi de 0,45 à 1,9 kg/h, et la pureté en lactose baisse de 93,9 % à 91,0 %. La purge de 20 % empêche cette accumulation de croître sans limite.

Ce que le modèle ne calcule pas
----------------------------------------------------------------------

* La cinétique de cristallisation et la taille des cristaux : l'équilibre est supposé atteint à chaque palier.
* La viscosité du sirop.
* Le vide dans DWSIM : l'évaporation y est représentée par un séparateur, et la pression sous vide (30 kPa) n'intervient que dans le calcul de la température de saturation.
* L'effet des sels et des protéines sur la solubilité du lactose : la solubilité est évaluée dans l'eau pure.
* Les pertes thermiques, les pompes, l'agitation et la centrifugation, absentes du bilan d'énergie.