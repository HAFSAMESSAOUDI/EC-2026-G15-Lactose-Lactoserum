"""Étude de sensibilité et d'optimisation : concentration, température finale, recyclage.

Lancement depuis la racine du dépôt : python Resultats/etude_optimisation.py

Produit :
  - scenarios_optimisation.csv : comparaison des scénarios (séparateur « ; », virgule décimale)
  - opt_recyclage.png          : rendement et pureté selon la fraction de liqueur mère recyclée
  - opt_energie.png            : énergie spécifique selon la fraction recyclée
  - opt_temperature.png        : rendement selon la température finale de cristallisation
  - incertitudes.csv           : effet de la solubilité et de la rétention sur les résultats

Le modèle est celui de docs/05_python.rst (solubilité de McLeod, hydratation, rétention de
5 %), complété par une boucle de recyclage de la liqueur mère résolue par itération.
Les points « DWSIM » sont ceux de la simulation DWSIM avec recyclage (variante à 60 %).
"""
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DOSSIER = Path(__file__).resolve().parent
STATIC = DOSSIER.parent / "docs" / "_static"

AW = 18.015 / 342.30      # kg d'eau de cristallisation par kg de lactose anhydre
RETENTION = 0.05          # liqueur mère retenue dans le gâteau
HFG = 2334.76             # kJ/kg
CP = 3.6597               # kJ/(kg·K)
CONCENTRE = {"w": 208.8, "l": 43.0, "n": 9.0, "c": 0.2}   # perméat de l'osmose inverse, kg/h


def solubilite(t_c):
    """kg de lactose anhydre dissous par kg d'eau libre (corrélation de McLeod)."""
    return 10.9109 * math.exp(0.02804 * t_c) / 100


def modele(ms=0.60, t_final=15.0, r=0.0, fs=1.0, ret=RETENTION, iterations=3000):
    """Cas stationnaire pour une matière sèche ms, une température finale et une fraction
    r de liqueur mère recyclée (fs : facteur appliqué à la solubilité,
    ret : rétention de liqueur mère). Retourne les indicateurs du procédé (kg/h, kW, %)."""
    s = fs * solubilite(t_final)
    rec = {k: 0.0 for k in CONCENTRE}
    for _ in range(iterations):
        mix = {k: CONCENTRE[k] + rec[k] for k in CONCENTRE}
        ms_kg = mix["l"] + mix["n"] + mix["c"]
        eau_sirop = ms_kg * (1 - ms) / ms
        crist = (mix["l"] - s * eau_sirop) / (1 - AW * s)
        dissous = mix["l"] - crist
        eau_libre = eau_sirop - AW * crist
        liqueur = {"w": (1 - ret) * eau_libre, "l": (1 - ret) * dissous,
                   "n": (1 - ret) * mix["n"], "c": (1 - ret) * mix["c"]}
        rec = {k: r * liqueur[k] for k in liqueur}
    vapeur = mix["w"] - eau_sirop
    lactose_gateau = crist + ret * dissous
    produit = lactose_gateau + ret * mix["n"] + ret * mix["c"] + AW * crist
    debit_mix = sum(mix.values())
    debit_rec = sum(rec.values())
    t_mix = (261.0 * 30.0 + debit_rec * 15.0) / (261.0 + debit_rec)
    energie = debit_mix * CP * (71.0 - t_mix) / 3600 + vapeur * HFG / 3600
    return {
        "rendement": 100 * lactose_gateau / 43.0,
        "purete": 100 * lactose_gateau / produit,
        "vapeur": vapeur, "energie": energie,
        "energie_spec": energie / lactose_gateau,
        "lactose": lactose_gateau, "nacl_sirop": mix["n"],
        "perte_purge": (1 - r) * liqueur["l"],
    }


def fr(x, nd):
    return f"{x:.{nd}f}".replace(".", ",")


# --- Scénarios comparés ------------------------------------------------------
scenarios = [
    ("S0 Référence (60 %, 15 °C, sans recyclage)", 0.60, 15.0, 0.0),
    ("S1 Sirop à 65 %", 0.65, 15.0, 0.0),
    ("S2 Cristallisation à 10 °C", 0.60, 10.0, 0.0),
    ("S3 Recyclage de 50 %", 0.60, 15.0, 0.5),
    ("S4 Recyclage de 80 %", 0.60, 15.0, 0.8),
    ("S5 Sirop à 65 % et recyclage de 50 %", 0.65, 15.0, 0.5),
]
with open(DOSSIER / "scenarios_optimisation.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["Scénario", "Rendement (%)", "Pureté (%)", "Lactose (kg/h)",
                "Énergie (kW)", "Énergie spécifique (kWh/kg)"])
    for nom, ms, t, r in scenarios:
        m = modele(ms, t, r)
        w.writerow([nom, fr(m["rendement"], 1), fr(m["purete"], 1), fr(m["lactose"], 2),
                    fr(m["energie"], 1), fr(m["energie_spec"], 2)])
        print(nom, {k: round(v, 3) for k, v in m.items()})

# --- Balayage de la fraction recyclée ---------------------------------------
rs = [i / 100 for i in range(0, 91, 5)]
bal_r = [modele(r=r) for r in rs]
print("\nr  rendement purete energie E_spec nacl purge")
for r, m in zip(rs, bal_r):
    if round(r * 100) % 20 == 0 or round(r * 100) == 90:
        print(r, round(m["rendement"], 1), round(m["purete"], 1), round(m["energie"], 1),
              round(m["energie_spec"], 3), round(m["nacl_sirop"], 1), round(m["perte_purge"], 2))

# fraction recyclée maximale pour une pureté de 90 %
bas, haut = 0.0, 0.95
for _ in range(60):
    milieu = (bas + haut) / 2
    if modele(r=milieu)["purete"] >= 90.0:
        bas = milieu
    else:
        haut = milieu
print("r max pour pureté 90 % :", round(bas, 3))

# --- Balayage de la température finale --------------------------------------
temperatures = [5, 8, 10, 12, 15, 18, 20, 25]
bal_t = [modele(t_final=t) for t in temperatures]
print("\nT rendement")
for t, m in zip(temperatures, bal_t):
    print(t, round(m["rendement"], 1), round(solubilite(t), 4))


# --- Incertitudes sur les hypothèses ----------------------------------------
variantes = [
    ("Référence", 1.0, RETENTION),
    ("Solubilité −10 %", 0.9, RETENTION),
    ("Solubilité +10 %", 1.1, RETENTION),
    ("Rétention 2 %", 1.0, 0.02),
    ("Rétention 10 %", 1.0, 0.10),
]
with open(DOSSIER / "incertitudes.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["Hypothèse", "Rendement sans recyclage (%)", "Pureté sans recyclage (%)",
                "Rendement avec recyclage de 80 % (%)", "Pureté avec recyclage de 80 % (%)"])
    for nom, fs, ret in variantes:
        a0 = modele(fs=fs, ret=ret)
        a8 = modele(r=0.8, fs=fs, ret=ret)
        w.writerow([nom, fr(a0["rendement"], 1), fr(a0["purete"], 1),
                    fr(a8["rendement"], 1), fr(a8["purete"], 1)])
        print(nom, round(a0["rendement"], 1), round(a0["purete"], 1),
              round(a8["rendement"], 1), round(a8["purete"], 1))


def enregistrer(nom):
    plt.savefig(DOSSIER / nom, dpi=150)
    if STATIC.exists():
        plt.savefig(STATIC / nom, dpi=150)


# --- Figures ----------------------------------------------------------------
x = [100 * r for r in rs]
fig, ax1 = plt.subplots(figsize=(7, 4.2))
ax1.plot(x, [m["rendement"] for m in bal_r], "-o", color="#1f6f8b", label="Rendement (Python)")
ax1.plot([80], [95.2], "s", color="#1f6f8b", markerfacecolor="white", markersize=9,
         label="Rendement (DWSIM, 80 %)")
ax1.set_xlabel("Fraction de liqueur mère recyclée (%)")
ax1.set_ylabel("Rendement global en lactose (%)", color="#1f6f8b")
ax2 = ax1.twinx()
ax2.plot(x, [m["purete"] for m in bal_r], "-^", color="#d9822b", label="Pureté (Python)")
ax2.plot([80], [91.0], "D", color="#d9822b", markerfacecolor="white", markersize=8,
         label="Pureté (DWSIM, 80 %)")
ax2.axhline(90, color="grey", linestyle=":", linewidth=1)
ax2.set_ylabel("Pureté en lactose du produit sec (%)", color="#d9822b")
lignes_a, noms_a = ax1.get_legend_handles_labels()
lignes_b, noms_b = ax2.get_legend_handles_labels()
ax1.legend(lignes_a + lignes_b, noms_a + noms_b, loc="center left", fontsize=8)
ax1.grid(alpha=0.3)
plt.title("Recyclage : le rendement monte, la pureté baisse (60 %, 15 °C)")
fig.tight_layout()
enregistrer("opt_recyclage.png")
plt.close()

plt.figure(figsize=(7, 4.2))
plt.plot(x, [m["energie_spec"] for m in bal_r], "-o", color="#1f6f8b")
plt.xlabel("Fraction de liqueur mère recyclée (%)")
plt.ylabel("Énergie spécifique (kWh par kg de lactose)")
plt.title("Recyclage : énergie spécifique (60 %, 15 °C)")
plt.grid(alpha=0.3)
plt.tight_layout()
enregistrer("opt_energie.png")
plt.close()

plt.figure(figsize=(7, 4.2))
plt.plot(temperatures, [m["rendement"] for m in bal_t], "-o", color="#1f6f8b")
plt.axvspan(8, 25, color="#d9822b", alpha=0.12, label="Plage industrielle (8 à 25 °C)")
plt.xlabel("Température finale de cristallisation (°C)")
plt.ylabel("Rendement global en lactose (%)")
plt.title("Rendement selon la température finale (60 %, sans recyclage)")
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
enregistrer("opt_temperature.png")
plt.close()
