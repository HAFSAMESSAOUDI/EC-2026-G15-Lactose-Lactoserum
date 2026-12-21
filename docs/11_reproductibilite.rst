Reproduction du travail
=======================

Cette page donne l'ordre des étapes pour retrouver les résultats présentés
dans ce rapport : DWSIM, Python, GUI, puis construction de la documentation.

.. 
   À COMPLÉTER AVANT RENDU : version DWSIM (Aide > À propos), version de Python,
   dépendances et commande de lancement (Karima), hash du commit final.

Versions logicielles
----------------------------------------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 30 35 35

   * - Logiciel
     - Version
     - Usage
   * - DWSIM
     - à indiquer (menu *Aide > À propos*)
     - Simulations avec et sans recyclage
   * - Python
     - à indiquer par Karima
     - Modèle de bilans et de cristallisation
   * - Sphinx
     - 9.1.0 (``docs/requirements.txt``)
     - Construction de la documentation

Fichiers nécessaires
----------------------------------------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Dossier
     - Contenu
   * - ``DWSIM/``
     - ``Projet du lactose final sans Recyclage.dwxmz``, ``Projet du lactose final avec Recyclage.dwxmz`` et ``README.md``
   * - ``Python/``
     - Modèle de bilans, de solubilité et d'énergie (voir :doc:`05_python`)
   * - ``GUI/``
     - Interface graphique (voir :doc:`06_gui`)
   * - ``docs/``
     - Sources Sphinx de ce rapport
   * - ``Resultats/``
     - Captures et résultats exportés

Paramètres, unités et scénarios
----------------------------------------------------------------------

Les paramètres sont identiques dans DWSIM et dans Python.

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Paramètre
     - Valeur
   * - Alimentation
     - 1000 kg/h à 30 °C
   * - Composition massique (kg/h)
     - eau 938 ; lactose 43 ; acide citrique 10 ; NaCl 9
   * - Matière sèche après évaporation
     - 60 %
   * - Refroidissement
     - 45, 30 puis 15 °C
   * - Séparation de la liqueur mère (recyclage)
     - 80 % recyclé, 20 % purgé

Unités : débits en kg/h, températures en °C, puissances en kW, fractions en %.

Deux scénarios sont présentés : **sans recyclage** (référence) et **avec recyclage**
de 80 % de la liqueur mère vers le mélangeur MIX-1.

Ordre des étapes
----------------------------------------------------------------------

1. Récupérer le projet :

   .. code-block:: text

      git clone https://github.com/HAFSAMESSAOUDI/EC-2026-G15-Lactose-Lactoserum.git

2. **DWSIM, sans recyclage.** Ouvrir ``DWSIM/Projet du lactose final sans Recyclage.dwxmz`` et cliquer sur *Solve*.
3. **DWSIM, avec recyclage.** Ouvrir ``DWSIM/Projet du lactose final avec Recyclage.dwxmz``. Dans le bloc Recycle R-1, régler 50 itérations maximum et des tolérances de 1e-6. Cliquer plusieurs fois sur *Solve* jusqu'à stabilisation.
4. **Python.** Lancer le modèle du dossier ``Python/`` (version et commande à indiquer par Karima) et relever les résultats.
5. **Résultats.** Comparer les valeurs aux tableaux ci-dessous et enregistrer les captures dans ``Resultats/``.
6. **GUI.** Lancer l'interface du dossier ``GUI/`` (commande à indiquer par Karima).
7. **Sphinx.** Construire la documentation (voir la dernière section).

Valeurs de contrôle DWSIM
----------------------------------------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 50 25 25

   * - Flux (kg/h)
     - Sans recyclage
     - Avec recyclage
   * - VAPEUR
     - 174,0
     - 197,6
   * - SIROP
     - 87,0
     - 126,2
   * - PURGE
     - 9,18
     - 15,71
   * - Lactose cristallisé
     - 37,07
     - 41,67
   * - Produit final
     - 39,46
     - 45,78

Valeurs de contrôle Python (cas nominal)
----------------------------------------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 60 40

   * - Grandeur
     - Valeur
   * - Eau retirée par l'osmose inverse
     - 729,2 kg/h
   * - Eau évaporée
     - 174,0 kg/h
   * - Lactose anhydre cristallisé
     - 37,546 kg/h
   * - Lactose monohydraté produit
     - 39,522 kg/h
   * - Rendement de cristallisation
     - 87,32 %
   * - Produit sec
     - 40,255 kg/h
   * - Énergie totale (conventionnelle)
     - 123,73 kW

Construire cette documentation
----------------------------------------------------------------------

Depuis la racine du dépôt :

.. code-block:: text

   pip install -r docs/requirements.txt
   python -m sphinx -b html docs docs/_build/html

La page d'accueil est ensuite ``docs/_build/html/index.html``.

Auteurs et répartition du travail
----------------------------------------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Auteur
     - Travail
   * - Morjan Fatima Zahra
     - Simulations DWSIM (avec et sans recyclage), documentation Sphinx, dossier ``Resultats/``
   * - Karima Elrahabi
     - Modèle Python, interface GUI, présentation

Version des résultats
----------------------------------------------------------------------

Les résultats présentés correspondent au dépôt
`EC-2026-G15-Lactose-Lactoserum <https://github.com/HAFSAMESSAOUDI/EC-2026-G15-Lactose-Lactoserum>`_
à la branche ``main`` après validation de la pull request.
Le tag ou le hash du commit final sera indiqué ici lors du rendu.