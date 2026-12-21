# Présentation finale

15 diapositives maximum. Déposer les sources éditables et une version facilement consultable.

Plan suggéré : contexte, objectifs, PFD, hypothèses, bilans, thermodynamique, modèle DWSIM, modèle Python, GUI, résultats, comparaison, optimisation, limites, conclusion et références.
# Références bibliographiques et sources scientifiques

## Introduction

Les travaux de modélisation et de simulation réalisés dans le cadre de ce projet s'appuient sur des publications scientifiques et des documents techniques relatifs à la valorisation du lactosérum, à la concentration sous vide et à la cristallisation contrôlée du lactose.

Ces références permettent de justifier les principes théoriques, les propriétés physico-chimiques et les conditions opératoires considérées dans notre étude.

---

## 1. Cristallisation du lactose

### 1.1. Halfwerk et al. – Wageningen University & Research

**Titre :** *A sub-zero crystallization process for the recovery of lactose.*

**Source :** Wageningen University & Research.

**Lien :** https://edepot.wur.nl/548927

**Utilisation dans le projet :**
- Étude du procédé de récupération du lactose par cristallisation.
- Compréhension du phénomène de sursaturation.
- Influence des conditions opératoires sur la formation et la croissance des cristaux.
- Analyse de l'effet de l'ensemencement sur la cristallisation.

### 1.2. Universidade Federal de Viçosa (UFV)

**Titre :** *Influência das variáveis de processo na cristalização da lactose.*

**Source :** Universidade Federal de Viçosa.

**Lien :** https://locus.ufv.br/items/d6b6f40a-da81-45f4-9705-e061368750fd

**Utilisation dans le projet :**
- Étude de l'influence des variables opératoires sur la cristallisation.
- Analyse de la solubilité du lactose en fonction de la température.
- Compréhension de l'effet de la concentration et de la température sur le rendement de cristallisation.

---

## 2. Concentration sous vide et propriétés thermodynamiques

### 2.1. SLACAN (2025)

**Titre :** *Boiling-point rise of concentrated lactose solutions under vacuum.*

**Source :** SLACAN 2025 – Proceedings.

**Lien :** https://proceedings.science/slacan-2025/trabajos/boiling-point-rise-of-concentrated-lactose-solutions-under-vacuum

**Utilisation dans le projet :**
- Étude de l'élévation du point d'ébullition des solutions concentrées de lactose.
- Analyse de l'influence de la concentration sur la température d'ébullition.
- Prise en compte de la pression absolue dans la modélisation de l'évaporation sous vide.
- Estimation des besoins énergétiques du procédé de concentration.

---

## 3. Brevets et références industrielles

### 3.1. Brevet US 6,048,565

**Référence :** US6048565A.

**Lien :** https://patents.google.com/patent/US6048565A/en

**Utilisation dans le projet :**
- Référence technique sur les procédés industriels de concentration et de cristallisation du lactose.
- Étude des conditions de récupération du lactose.

### 3.2. Brevet US 2,439,612

**Référence :** US2439612A.

**Lien :** https://patents.google.com/patent/US2439612A/en

**Utilisation dans le projet :**
- Référence complémentaire sur les procédés de traitement et de concentration des solutions contenant du lactose.
- Analyse des principes de récupération du lactose.

### 3.3. Brevet US 9,315,533 B2

**Référence :** US9315533B2 (2016).

**Lien :** https://patents.google.com/patent/US9315533B2/en

**Utilisation dans le projet :**
- Référence technique concernant la cristallisation du lactose.
- Étude des conditions de production du lactose cristallisé.
- Informations relatives à la solubilité et aux formes cristallines du lactose, notamment l'α-lactose monohydraté.

---

## 4. Application des références au projet

Les différentes sources bibliographiques sont utilisées pour soutenir les axes suivants :

| Axe du projet | Références mobilisées |
|---|---|
| Concentration sous vide | SLACAN (2025), brevets industriels |
| Propriétés thermodynamiques | SLACAN (2025) |
| Solubilité du lactose | UFV, brevet US9315533B2 |
| Sursaturation | Halfwerk et al. |
| Cristallisation contrôlée | Halfwerk et al., UFV |
| Récupération du lactose cristallisé | Publications scientifiques et brevets |

---

## 5. Remarque méthodologique

Les données et informations issues de ces références servent de base théorique à la construction des modèles mathématiques et à l'interprétation des résultats de simulation sous Python et DWSIM.

Les valeurs numériques doivent être utilisées en tenant compte des conditions expérimentales, de la composition des solutions et des unités adoptées dans chaque publication.

Les conditions opératoires retenues dans notre modèle constituent des hypothèses de simulation et ne doivent pas être considérées comme des valeurs industrielles universelles sans validation expérimentale.

---

**Projet :** Valorisation du lactosérum en lactose cristallisé : optimisation de la concentration sous vide et de la cristallisation contrôlée.

**Outils de modélisation et de simulation :** Python, DWSIM et Streamlit.