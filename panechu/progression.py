"""Rogue-lite progression scaffolding for Panechu Tilt Puzzle."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict


@dataclass
class Upgrade:
    """Represents a single upgrade option."""

    name: str
    description: str
    cost: int
    purchased: bool = False


@dataclass
class Progression:
    """Tracks banked gold and available upgrades."""

    banked_gold: int = 0
    permanent_upgrades: Dict[str, Upgrade] = field(default_factory=dict)
    run_modifiers: Dict[str, Upgrade] = field(default_factory=dict)

    def earn_gold(self, amount: int) -> None:
        if amount < 0:
            raise ValueError("Cannot earn a negative amount of gold")
        self.banked_gold += amount

    def register_upgrade(self, upgrade: Upgrade, *, permanent: bool = True) -> None:
        target = self.permanent_upgrades if permanent else self.run_modifiers
        if upgrade.name in target:
            raise ValueError(f"Upgrade '{upgrade.name}' is already registered")
        target[upgrade.name] = upgrade

    def purchase(self, name: str, *, permanent: bool = True) -> Upgrade:
        target = self.permanent_upgrades if permanent else self.run_modifiers
        if name not in target:
            raise KeyError(f"Upgrade '{name}' is not available")
        upgrade = target[name]
        if upgrade.purchased:
            raise ValueError(f"Upgrade '{name}' has already been purchased")
        if self.banked_gold < upgrade.cost:
            raise ValueError("Insufficient gold")
        self.banked_gold -= upgrade.cost
        upgrade.purchased = True
        return upgrade

    def reset_run_modifiers(self) -> None:
        for upgrade in self.run_modifiers.values():
            upgrade.purchased = False
