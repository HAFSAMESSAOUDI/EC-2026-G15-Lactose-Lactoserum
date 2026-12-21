"""
Gestion des courants matière et vérification des bilans matière
(bilan global et bilans par composant).

Unités par défaut : kg/h.
"""

from dataclasses import dataclass
from typing import Dict, Iterable
import math


COMPONENTS = ("eau", "lactose", "proteines", "mineraux")
DRY_MATTER_COMPONENTS = ("lactose", "proteines", "mineraux")


def _ensure_finite_real(value, label: str) -> float:
    """Vérifie qu'une valeur est un réel fini (exclut bool, NaN, inf)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{label} doit être un nombre réel : {value!r}")

    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError(f"{label} doit être fini : {numeric!r}")

    return numeric


@dataclass
class Stream:
    """Courant matière défini par ses débits massiques par composant (kg/h)."""

    name: str
    flows: Dict[str, float]

    def __post_init__(self):
        if not isinstance(self.flows, dict):
            raise TypeError("flows doit être un dictionnaire.")

        unknown = set(self.flows) - set(COMPONENTS)
        if unknown:
            raise ValueError(f"Composants inconnus : {sorted(unknown)}")

        normalized: Dict[str, float] = {}
        for component in COMPONENTS:
            raw_value = self.flows.get(component, 0.0)
            value = _ensure_finite_real(
                raw_value, f"Débit de {component} ({self.name})"
            )
            if value < 0.0:
                raise ValueError(
                    f"Débit invalide (négatif) pour {component} ({self.name}) : {value}"
                )
            normalized[component] = value

        self.flows = normalized

    @property
    def total_flow(self) -> float:
        """Débit massique total du courant (kg/h)."""
        return sum(self.flows[c] for c in COMPONENTS)

    @property
    def dry_matter_flow(self) -> float:
        """Débit massique de matière sèche (hors eau, kg/h)."""
        return sum(self.flows[c] for c in DRY_MATTER_COMPONENTS)

    @property
    def dry_matter_fraction(self) -> float:
        """Fraction massique de matière sèche (kg MS / kg total)."""
        total = self.total_flow
        if total == 0.0:
            return 0.0
        return self.dry_matter_flow / total

    @property
    def mass_fractions(self) -> Dict[str, float]:
        """Fractions massiques de chaque composant."""
        total = self.total_flow
        if total == 0.0:
            return {c: 0.0 for c in COMPONENTS}
        return {c: self.flows[c] / total for c in COMPONENTS}

    def mass_fraction(self, component: str) -> float:
        """Fraction massique d'un composant donné."""
        if component not in COMPONENTS:
            raise ValueError(f"Composant inconnu : {component}")

        total = self.total_flow
        if total == 0.0:
            return 0.0

        return self.flows[component] / total


def check_mass_balance(
    inlet_streams: Iterable[Stream],
    outlet_streams: Iterable[Stream],
    rel_tol: float = 1e-9,
    abs_tol: float = 1e-9,
) -> Dict:
    """
    Vérifie la conservation de la masse globalement et par composant.

    Paramètres
    ----------
    inlet_streams : itérable de Stream
        Courants entrants dans le volume de contrôle.
    outlet_streams : itérable de Stream
        Courants sortants du volume de contrôle.
    rel_tol : float
        Tolérance relative pour la validation du bilan.
    abs_tol : float
        Tolérance absolue (kg/h) pour la validation du bilan.
    """
    rel_tol = _ensure_finite_real(rel_tol, "rel_tol")
    abs_tol = _ensure_finite_real(abs_tol, "abs_tol")
    if rel_tol < 0.0 or abs_tol < 0.0:
        raise ValueError("Les tolérances doivent être positives ou nulles.")

    inlets = list(inlet_streams)
    outlets = list(outlet_streams)

    for stream in inlets + outlets:
        if not isinstance(stream, Stream):
            raise TypeError(f"Courant invalide (Stream attendu) : {stream!r}")

    inlet = {
        component: sum(stream.flows[component] for stream in inlets)
        for component in COMPONENTS
    }
    outlet = {
        component: sum(stream.flows[component] for stream in outlets)
        for component in COMPONENTS
    }

    component_errors = {
        component: inlet[component] - outlet[component]
        for component in COMPONENTS
    }

    component_relative_errors = {
        component: (
            abs(component_errors[component]) / inlet[component] * 100.0
            if inlet[component] > 0.0
            else (0.0 if math.isclose(outlet[component], 0.0, abs_tol=abs_tol) else 100.0)
        )
        for component in COMPONENTS
    }

    total_inlet = sum(inlet.values())
    total_outlet = sum(outlet.values())
    total_error = total_inlet - total_outlet

    relative_error = (
        abs(total_error) / total_inlet * 100.0
        if total_inlet > 0.0
        else (0.0 if math.isclose(total_outlet, 0.0, abs_tol=abs_tol) else 100.0)
    )

    components_balanced = all(
        math.isclose(
            inlet[component],
            outlet[component],
            rel_tol=rel_tol,
            abs_tol=abs_tol,
        )
        for component in COMPONENTS
    )
    total_balanced = math.isclose(
        total_inlet,
        total_outlet,
        rel_tol=rel_tol,
        abs_tol=abs_tol,
    )

    return {
        "inlet_kg_h": total_inlet,
        "outlet_kg_h": total_outlet,
        "error_kg_h": total_error,
        "relative_error_percent": relative_error,
        "inlet_by_component_kg_h": inlet,
        "outlet_by_component_kg_h": outlet,
        "component_errors_kg_h": component_errors,
        "component_relative_errors_percent": component_relative_errors,
        "is_balanced": components_balanced and total_balanced,
    }
