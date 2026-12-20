# Simulation DWSIM

Valorisation du lactosérum en lactose cristallisé : concentration sous vide, cristallisation à 15 °C et recyclage de la liqueur mère.

## Objectif

Simuler sous DWSIM la valorisation du lactosérum en lactose cristallisé, et maximiser la quantité de lactose cristallisé récupérée. L'étude porte sur :

1. la concentration sous vide du lactosérum (ultrafiltration, osmose inverse, puis évaporation jusqu'à un sirop à 60 % de matière sèche) ;
2. la cristallisation contrôlée par refroidissement à 15 °C, suivie de la centrifugation et du séchage ;
3. l'effet du recyclage de 80 % de la liqueur mère sur la quantité de lactose cristallisé, le rendement et la pureté du produit.

Le fichier compare un cas sans recyclage (partie 1) et un cas avec recyclage (partie 2).

## Fichiers

| Fichier | Contenu |
|---|---|
| `Projet du lactose final sans Recyclage.dwxmz` | Procédé complet sans recyclage (cas de référence) |
| `Projet du lactose final avec Recyclage.dwxmz` | Même procédé, avec recyclage de 80 % de la liqueur mère (bloc Recycle R-1) |

Ouvrir avec DWSIM (version à confirmer dans *Aide > À propos*), puis cliquer sur **Solve**.

## Paramètres de simulation

- Composés : eau (Water), lactose (Lactose), chlorure de sodium (Sodium Chloride), acide citrique anhydre (Citric acid).
- Paquet thermodynamique : Raoult's Law (solution idéale, sans paramètres d'interaction binaires).
- Unités : débits en kg/h, températures en °C, pressions en bar, puissances en kW.
- Base de calcul : 1000 kg/h de lactosérum, 30 °C, 1,01325 bar.
- Composition massique de l'alimentation : eau 93,8 %, lactose 4,3 %, acide citrique 1,0 %, NaCl 0,9 %.

## Partie 1 : procédé sans recyclage

### Schéma

Lactosérum, ultrafiltration (UF), osmose inverse (RO), chauffage à 71 °C (HT-1), évaporateur sous vide, refroidissement jusqu'à 15 °C (CL-1 à CL-3), centrifugeuse, séchoir. La liqueur mère de la centrifugeuse est séparée (CS-6) en RECYCLE_BRUT (80 %) et PURGE (20 %), mais RECYCLE_BRUT n'est pas renvoyé dans le procédé.

### Spécifications des opérations

Toutes les séparations utilisent la spécification « % du débit massique entrant » (Component Separator).

| Bloc | Spécification |
|---|---|
| Ultrafiltration | Acide citrique 98 % vers FILTRE, autres composés 0 % |
| Osmose inverse | Eau 77,74 % retirée, autres composés 0 % |
| Chauffage HT-1 | Sortie 71 °C, rendement 100 %, perte de charge 0 |
| Évaporateur | Eau 83,33 % vers VAPEUR, autres composés 0 % (sirop à 60 % de matière sèche) |
| Refroidisseurs | 45 °C, 30 °C puis 15 °C |
| Centrifugeuse | Gâteau : lactose 86,2 %, eau 10,28 %, NaCl 5 %, acide citrique 5 % |
| Séchoir | Eau 45,93 % éliminée, autres composés 0 % |
| CS-6 (liqueur mère) | 80 % de chaque composé vers RECYCLE_BRUT, 20 % vers PURGE |

### Résultats obtenus (kg/h)

| Flux | Débit |
|---|---|
| Lactosérum (entrée) | 1000,0 |
| FILTRE (acide citrique) | 9,8 |
| EAU (osmose inverse) | 729,2 |
| CONCENTRE / CHAUD (71 °C) | 261,0 |
| VAPEUR | 174,0 |
| SIROP | 87,0 |
| Cristaux de lactose (gâteau) | 41,10 |
| LIQUEUR_MERE | 45,90 |
| EAU_SECHAGE | 1,64 |
| **Lactose cristallisé (produit final)** | **39,46** |
| RECYCLE_BRUT (non renvoyé) | 36,72 |
| PURGE | 9,18 |

- Lactose dans le produit final : 37,07 kg/h, soit un rendement de 86,2 % sur les 43 kg/h entrants.
- Pureté en lactose du produit : 93,9 %.
- Chauffage HT-1 : 10,68 kW.
- Le bilan global ferme à 1000 kg/h.

## Partie 2 : procédé avec recyclage de la liqueur mère

### Schéma

Même procédé que la partie 1, avec une boucle : RECYCLE_BRUT passe dans le bloc Recycle R-1, dont la sortie (RECYCLE) est mélangée à CONCENTRE dans le mélangeur MIX-1, avant le chauffage HT-1. Seule la purge (20 %) quitte le procédé.

Objectif : récupérer le lactose resté dissous dans la liqueur mère, qui est perdu dans la partie 1.

### Spécifications

Identiques à la partie 1. Seuls changent : le mélangeur MIX-1 (entrées RECYCLE et CONCENTRE, sortie MELANGE), l'entrée de HT-1 (MELANGE) et le bloc Recycle R-1.

### Convergence

- Nombre maximal d'itérations de R-1 : 50.
- Tolérances de R-1 à resserrer (débit massique et composition à 1e-6) : avec les valeurs par défaut, le NaCl et l'acide citrique ne convergent pas.
- Faire plusieurs Solve jusqu'à ce que les débits ne changent plus.

### Résultats obtenus (kg/h)

| Flux | Débit |
|---|---|
| MELANGE | 323,8 |
| VAPEUR | 197,6 |
| SIROP | 126,2 |
| Cristaux de lactose (gâteau) | 47,65 |
| LIQUEUR_MERE | 78,56 |
| RECYCLE | 62,85 |
| PURGE | 15,71 |
| EAU_SECHAGE | 1,87 |
| **Lactose cristallisé (produit final)** | **45,78** |

- Lactose dans le produit final : 41,67 kg/h, soit un rendement de 96,9 % sur les 43 kg/h entrants.
- Pureté en lactose du produit : 91,0 %.

## Comparaison des deux cas

| | Sans recyclage | Avec recyclage | Variation |
|---|---|---|---|
| Lactose cristallisé (kg/h) | 37,07 | 41,67 | +4,60 (+12,4 %) |
| Rendement | 86,2 % | 96,9 % | +10,7 points |
| Lactose perdu dans la purge (kg/h) | 5,93 | 1,33 | −4,60 |
| Pureté du produit | 93,9 % | 91,0 % | −2,9 points |
| VAPEUR (kg/h) | 174,0 | 197,6 | +13,6 % |

Le recyclage augmente le lactose récupéré. En contrepartie, le NaCl s'accumule dans la boucle (la purge de 20 % limite cette accumulation), la pureté du produit baisse et l'évaporation consomme davantage de vapeur.

## Ce qui est simulé et ce qui ne l'est pas

- **Simulé directement par DWSIM :** bilans de matière, bilans d'énergie, évaporation (séparation de l'eau), refroidissement, boucle de recyclage.
- **Fixé par hypothèse :** la cristallisation, la centrifugation et le séchage sont représentés par des séparateurs à pourcentages imposés (86,2 % du lactose récupéré). Ce n'est pas une cristallisation solide-liquide : la solubilité n'est pas calculée par DWSIM.
- **Calculé par un modèle externe :** la solubilité du lactose et le rendement de cristallisation en fonction de la concentration sont calculés par le script Python (dossier `Python/`). La valeur de solubilité vient du brevet US 9315533 (valeur à 12 °C utilisée à 15 °C).
- **Lactose anhydre :** le lactose est modélisé sous forme anhydre. Dans la réalité, la cristallisation sous 93,5 °C donne du α-lactose monohydraté (environ 5 % d'eau de cristallisation).
- **Électrolytes et sels :** le NaCl n'est pas traité comme un électrolyte (solution idéale). Il sert à suivre l'accumulation des sels dans la boucle de recyclage.

## Origine des données

La composition du lactosérum et les pourcentages de séparation sont des hypothèses de modélisation, choisies dans les ordres de grandeur de la littérature (références 1 et 2). Voir la documentation Sphinx (`docs/`) pour les détails.

## Références

1. R. Halfwerk, D. Yntema, J. van Spronsen, A. van der Padt, « A sub-zero crystallization process for the recovery of lactose », *Journal of Food Engineering*, vol. 308, 110677, 2021. https://edepot.wur.nl/548927. Utilisée pour : concentration du perméat de lactosérum par évaporation (39 à 56 % de lactose), sursaturation industrielle de 1,5 à 2, description du procédé.
2. Étude de l'Universidade Federal de Viçosa (UFV), « Influência das variáveis de processo na cristalização da lactose ». https://locus.ufv.br/items/d6b6f40a-da81-45f4-9705-e061368750fd. Utilisée pour : solubilité du lactose de 10 à 90 °C, essai pilote de concentration à 50-60 %.
3. C. C. Pinto, F. C. Pacheco, H. S. de Medeiros, J. A. de Q. Lafetá Junior, « Boiling-point rise of concentrated lactose solutions under vacuum », SLACAN 2025 (Simpósio Latino Americano de Ciência de Alimentos e Nutrição), Águas de Lindóia, 2025. https://proceedings.science/slacan-2025/trabajos/boiling-point-rise-of-concentrated-lactose-solutions-under-vacuum?lang=es. Utilisée pour : élévation du point d'ébullition des solutions concentrées de lactose.
4. Brevets :
   - US 6048565, « Process and apparatus for converting liquid whey into powder » : évaporation sous vide à 65-80 % de matière sèche, forme α-lactose monohydraté.
   - US 2439612, « Process for manufacture of milk sugar » : concentré de 50 à 55 % de matière sèche.
   - US 9315533, « Lactose crystallisation » : solubilité du lactose (valeur à 12 °C utilisée à 15 °C dans cette étude).

Les compositions du lactosérum et les pourcentages de séparation du modèle sont des hypothèses de modélisation (voir « Origine des données »).
