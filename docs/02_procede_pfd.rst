Procédé et schéma de procédé (PFD)
======================================================================

Description du procédé
----------------------------------------------------------------------

Le lactosérum est d'abord débarrassé de l'acide citrique par ultrafiltration, puis concentré à froid par osmose inverse. Il est ensuite chauffé à 71 °C et concentré sous vide par évaporation, jusqu'à un sirop à 60 % de matière sèche. Le sirop est refroidi en trois paliers jusqu'à 15 °C : le lactose, devenu sursaturé, cristallise. Une centrifugeuse sépare les cristaux de la liqueur mère, et un séchoir élimine l'eau restante.

Schéma de principe
----------------------------------------------------------------------

Cas sans recyclage :

.. code-block:: text

   lactosérum -> UF -> RO -> HT-1 -> EVAPORATEUR -> CL-1 -> CL-2 -> CL-3
                 |      |             |
              FILTRE   EAU         VAPEUR

   CL-3 -> CENTRIFUGE -> cristaux -> SECHOIR -> lactose cristallisé
                |                        |
          LIQUEUR_MERE              EAU_SECHAGE
                |
              CS-6 -> RECYCLE_BRUT (80 %, non renvoyé)
                   -> PURGE (20 %)

Cas avec recyclage : RECYCLE_BRUT traverse le bloc Recycle R-1, puis le mélangeur MIX-1 où il rejoint CONCENTRE, avant HT-1.

.. code-block:: text

   CONCENTRE ---+
                +-> MIX-1 -> MELANGE -> HT-1 -> EVAPORATEUR -> ...
   RECYCLE -----+
      ^
      |
     R-1 <- RECYCLE_BRUT <- CS-6 <- LIQUEUR_MERE

Les équipements
----------------------------------------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 22 28 50

   * - Repère
     - Opération
     - Rôle
   * - UF
     - Ultrafiltration
     - Retire 98 % de l'acide citrique (flux FILTRE).
   * - RO
     - Osmose inverse
     - Retire de l'eau à froid pour passer de 5 % à 20 % de matière sèche.
   * - MIX-1
     - Mélangeur (cas avec recyclage)
     - Réunit CONCENTRE et RECYCLE.
   * - HT-1
     - Chauffage
     - Amène le flux à 71 °C avant l'évaporation.
   * - EVAPORATEUR
     - Évaporation sous vide
     - Sépare la vapeur d'eau et donne le sirop à 60 % de matière sèche.
   * - CL-1, CL-2, CL-3
     - Refroidisseurs
     - Refroidissent le sirop en trois paliers : 45, 30 et 15 °C.
   * - CENTRIFUGE
     - Centrifugation
     - Sépare les cristaux de lactose (gâteau) de la liqueur mère.
   * - CS-6
     - Séparateur de la liqueur mère
     - Envoie 80 % vers le recyclage et 20 % vers la purge.
   * - R-1
     - Bloc Recycle
     - Itère la boucle jusqu'à convergence.
   * - SECHOIR
     - Séchage
     - Élimine l'eau restante du gâteau.

Flowsheet DWSIM
----------------------------------------------------------------------

Le schéma ci-dessous est la capture du flowsheet construit dans DWSIM pour le cas de référence, sans recyclage.

.. figure:: _static/pfd_sans_recyclage.jpeg
   :alt: Flowsheet DWSIM du procédé sans recyclage
   :width: 100%
   :align: center
   :name: fig-pfd-sans-recyclage

   Flowsheet DWSIM du procédé, cas sans recyclage.

Dans le cas avec recyclage, la liqueur mère est renvoyée vers le mélangeur MIX-1 en passant par le bloc Recycle R-1.

.. figure:: _static/pfd_avec_recyclage.jpeg
   :alt: Flowsheet DWSIM du procédé avec recyclage de la liqueur mère
   :width: 100%
   :align: center
   :name: fig-pfd-avec-recyclage

   Flowsheet DWSIM du procédé, cas avec recyclage de 80 % de la liqueur mère.
