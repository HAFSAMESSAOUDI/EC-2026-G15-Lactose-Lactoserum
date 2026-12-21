# Modèles scientifiques Python

# Documentation technique – Modélisation Python

## 1. Présentation générale

La partie Python du projet est consacrée à la modélisation mathématique et à la simulation du procédé de valorisation du lactosérum en lactose cristallisé.

Elle permet notamment de représenter les phénomènes de concentration, les équilibres thermodynamiques et la cristallisation du lactose, ainsi que d'étudier l'influence des conditions opératoires sur les performances du procédé.

Les calculs sont organisés en modules indépendants afin de faciliter leur compréhension, leur validation et leur évolution.

## 2. Organisation du code source

Le code Python est structuré en plusieurs modules complémentaires :

| Module | Rôle |
|---|---|
| `balances.py` | Calcul et vérification des bilans de matière. |
| `thermodynamics.py` | Calcul des propriétés thermodynamiques utilisées dans le modèle. |
| `sol_liq_eq.py` | Représentation des équilibres solide-liquide du lactose. |
| `solver.py` | Résolution numérique des équations du modèle. |
| `scenarios.py` | Définition et comparaison de différents scénarios opératoires. |
| `multicriteria.py` | Analyse multicritère des performances du procédé. |

Les tests associés sont regroupés dans `Python/tests/`, tandis que les contrôles et comparaisons sont organisés dans `Python/validation/`.

## 3. Données d'entrée et paramètres opératoires

Les calculs reposent sur des données d'entrée et des paramètres opératoires permettant de caractériser le procédé.

Les principales variables considérées comprennent notamment :

- Le débit d'alimentation du lactosérum.
- La composition de l'alimentation.
- La température de concentration.
- La pression de fonctionnement.
- La concentration en matière sèche.
- La température finale de cristallisation.
- Les propriétés de solubilité du lactose.

Les unités utilisées doivent être précisées pour chaque variable dans les fonctions et les interfaces de saisie.

Les paramètres sont modifiables afin d'étudier différents scénarios et d'évaluer leur influence sur les résultats.

## 4. Méthodologie de modélisation

La modélisation Python repose sur une séparation des différentes étapes de calcul :

### 4.1. Bilans de matière

Les bilans permettent de suivre les débits entrants et sortants et de vérifier la conservation de la matière au cours des différentes opérations.

### 4.2. Propriétés thermodynamiques

Ce module regroupe les propriétés nécessaires à la description du comportement des solutions de lactose pendant les opérations de concentration.

### 4.3. Équilibres solide-liquide

Ce module représente la relation entre la température et la solubilité du lactose, nécessaire à l'étude de la sursaturation et de la cristallisation.

### 4.4. Résolution numérique

Le solveur assure la résolution des équations et le calcul des variables recherchées à partir des paramètres d'entrée.

### 4.5. Étude des scénarios

Différentes conditions opératoires peuvent être comparées afin d'évaluer leur influence sur le rendement de récupération du lactose et les besoins énergétiques.

## 5. Contrôles et validation numérique

Plusieurs contrôles sont prévus pour vérifier la cohérence des résultats :

- **Fermeture des bilans :** vérification de la conservation de la matière.
- **Cohérence des unités :** contrôle des unités utilisées dans les calculs.
- **Valeurs limites :** vérification des domaines admissibles des paramètres.
- **Tests numériques :** vérification du fonctionnement des fonctions et des calculs.
- **Comparaison aux références :** confrontation des résultats à des données scientifiques ou à des valeurs de référence disponibles.

Les tests automatisés sont regroupés dans `Python/tests/` et les scripts de vérification dans `Python/validation/`.

## 6. Environnement logiciel et dépendances

Le projet utilise Python et les bibliothèques nécessaires aux calculs numériques, à la manipulation des données et à la visualisation des résultats.

La liste des dépendances et leurs versions est fournie dans :

`Python/requirements.txt`

**Version de Python :** à renseigner après vérification de l'environnement utilisé pour le développement et les tests.

## 7. Installation et exécution

Depuis le répertoire principal du projet, installer les dépendances avec :

```bash
python -m pip install -r Python/requirements.txt
```

Pour exécuter les tests automatisés :

```bash
python -m pytest Python/tests -v
```

L'application web associée au modèle peut être lancée avec :

```bash
python -m pip install -r GUI/requirements.txt
python -m streamlit run GUI/app.py
```

L'application est ensuite accessible localement depuis le navigateur à l'adresse :

`http://localhost:8501`

La commande d'exécution directe du modèle Python doit être précisée selon le script principal effectivement utilisé dans le projet.

## 8. Limites du modèle

Les résultats dépendent des hypothèses thermodynamiques, des corrélations de solubilité et des conditions opératoires retenues.

La précision des prédictions reste liée à la qualité des données d'entrée et à la validité des modèles utilisés.

Une validation expérimentale complémentaire serait nécessaire avant toute transposition directe à une installation industrielle.

---

**Projet :** Valorisation du lactosérum en lactose cristallisé : optimisation de la concentration sous vide et de la cristallisation contrôlée.

**Outils :** Python, NumPy, SciPy, Pandas, Matplotlib et Streamlit (selon les dépendances effectivement utilisées).
Python 3.13.2