Références bibliographiques
======================================================================

Chaque donnée, corrélation ou modèle du projet est relié à sa source dans les pages de cette documentation, avec la syntaxe de citation de Sphinx, par exemple [HALFWERK2021]_.

.. Références à compléter ou à vérifier avant le rendu :
.. UFV : page non consultée (accès refusé), vérifier l'auteur, l'année et le type de document.
.. MCLEOD2007 : référence complète à retrouver dans le code source du dossier Python/.
.. CHOIOKOS1986 : vérifier les pages et l'éditeur.
.. US9315533 : seul le titre a été vérifié, relire la valeur de solubilité citée.
.. DWSIM et IAPWS : ajouter la date de consultation.

Articles et communications
----------------------------------------------------------------------

.. [HALFWERK2021] R. Halfwerk, D. Yntema, J. van Spronsen, A. van der Padt, 2021. « A sub-zero crystallization process for the recovery of lactose ». *Journal of Food Engineering*, vol. 308, article 110677. https://edepot.wur.nl/548927 (consulté le 20/12/2026). Utilisée pour : perméat de lactosérum à 5 % de lactose, concentration par évaporation à 39-56 % de lactose, sursaturation industrielle de 1,5 à 2, usages du lactose, énergie d'évaporation.

.. [UFV] Universidade Federal de Viçosa (UFV). « Influência das variáveis de processo na cristalização da lactose ». https://locus.ufv.br/items/d6b6f40a-da81-45f4-9705-e061368750fd (page non consultée à la date de rédaction). Utilisée pour : solubilité du lactose de 10 à 90 °C, essai pilote de concentration à 50-60 %.

.. [PINTO2025] C. C. Pinto, F. C. Pacheco, H. S. de Medeiros, J. A. de Q. Lafetá Junior, 2025. « Boiling-point rise of concentrated lactose solutions under vacuum ». SLACAN 2025, Simpósio Latino Americano de Ciência de Alimentos e Nutrição, Águas de Lindóia. https://proceedings.science/slacan-2025/trabajos/boiling-point-rise-of-concentrated-lactose-solutions-under-vacuum?lang=es (consulté le 20/12/2026). Utilisée pour : élévation du point d'ébullition des solutions concentrées de lactose.

.. [MCLEOD2007] McLeod, 2007. Corrélation de solubilité du lactose dans l'eau, citée dans le code du modèle Python (voir :doc:`05_python`). Référence complète à compléter.

.. [CHOIOKOS1986] Y. Choi, M. R. Okos, 1986. « Effects of temperature and composition on the thermal properties of foods ». Dans *Food Engineering and Process Applications*, vol. 1. Utilisée pour : corrélations du Cp dans le modèle Python.

Brevets
----------------------------------------------------------------------

.. [US6048565] J. Getler, P. Thomsen, L. V. Peters, 2000. « Process and apparatus for converting liquid whey into powder ». Brevet US 6048565. https://patents.google.com/patent/US6048565 (consulté le 20/12/2026). Concentration sous vide du lactosérum à 65-80 % de matières sèches, et conversion de 80 à 95 % du lactose en α-lactose monohydraté dans la dernière étape. Brevet sur une poudre de lactosérum, pas sur du lactose pur.

.. [US2439612] D. D. Peebles, T. V. Marquis, 1948. « Process for manufacture of milk sugar ». Brevet US 2439612. https://patents.google.com/patent/US2439612 (consulté le 20/12/2026). Concentré à 50-55 % de matières sèches, entrée dans les cristalliseurs vers 43 °C (110 °F) puis refroidissement jusqu'à 20 °C (68 °F) environ.

.. [US9315533] « Lactose crystallisation ». Brevet US 9315533. https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9315533. Utilisé pour : solubilité du lactose, qui sert à établir les pourcentages de la centrifugeuse dans DWSIM.

Logiciel et tables
----------------------------------------------------------------------

.. [DWSIM] DWSIM, simulateur de procédés open source. https://dwsim.org

.. [IAPWS] Tables IAPWS-IF97 des propriétés de l'eau, utilisées pour ajuster la chaleur latente dans le modèle Python.

Hypothèses de modélisation
----------------------------------------------------------------------

La composition du lactosérum et les pourcentages de séparation du modèle DWSIM sont des hypothèses de modélisation, pas des données publiées. Aucune référence n'est inventée dans ce document.
