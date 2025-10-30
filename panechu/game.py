"""Core gameplay systems for the Panechu Tilt Puzzle prototype."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple

from .blocks import Block, BlockType
from .board import BOARD_SIZE, Board

CHAIN_DELAY_SECONDS = 0.4
BOMB_METER_MAX_DEFAULT = 100
GARBAGE_PRESSURE_MAX = 100
GARBAGE_VALUE_RANGE = (5, 20)
GARBAGE_SPAWN_COUNT = 8
BOMB_BLAST_RADIUS = 1  # 3x3 neighborhood


@dataclass
class GameConfig:
    """Configuration for a game session."""

    bomb_meter_max: int = BOMB_METER_MAX_DEFAULT
    garbage_pressure_max: int = GARBAGE_PRESSURE_MAX
    garbage_value_range: Tuple[int, int] = GARBAGE_VALUE_RANGE
    garbage_spawn_count: int = GARBAGE_SPAWN_COUNT
    board_size: int = BOARD_SIZE


@dataclass
class GameStepResult:
    """Outcome of a single action."""

    moved: bool = False
    matches_cleared: int = 0
    garbage_spawned: int = 0
    bomb_meter: int = 0
    garbage_pressure: int = 0
    combo_level: int = 0
    bomb_ready: bool = False
    gold_gained: int = 0
    total_gold: int = 0


class Game:
    """Encapsulates the Excavator mode loop."""

    def __init__(
        self,
        config: Optional[GameConfig] = None,
        rng: Optional[random.Random] = None,
    ) -> None:
        self.config = config or GameConfig()
        self.board = Board(size=self.config.board_size)
        self.rng = rng or random.Random()
        self.bomb_meter: int = 0
        self.garbage_pressure: int = 0
        self.combo_level: int = 0
        self.total_gold: int = 0
        self.chain_delay_seconds: float = CHAIN_DELAY_SECONDS

    def spawn_block(self, block: Block, *, prefer_top: bool = False) -> bool:
        """Place a block in a random empty cell.

        Returns True if a spawn location was found.
        """

        empty = self.board.empty_cells()
        if not empty:
            return False
        if prefer_top:
            top_cells = [(x, y) for x, y in empty if y < self.board.size // 2]
            if top_cells:
                empty = top_cells
        x, y = self.rng.choice(empty)
        self.board.set(x, y, block)
        return True

    def spawn_random_panechu(self, colors: Iterable[str]) -> bool:
        color_list = list(colors)
        if not color_list:
            raise ValueError("At least one color is required to spawn Panechu blocks")
        block = Block(BlockType.PANECHU, color=self.rng.choice(color_list))
        return self.spawn_block(block, prefer_top=True)

    def spawn_bomb(self) -> bool:
        return self.spawn_block(Block(BlockType.BOMB), prefer_top=True)

    def apply_matches(self) -> GameStepResult:
        result = GameStepResult(
            bomb_meter=self.bomb_meter,
            garbage_pressure=self.garbage_pressure,
            combo_level=self.combo_level,
            bomb_ready=self.bomb_meter >= self.config.bomb_meter_max,
            total_gold=self.total_gold,
        )

        groups = self.board.matches()
        if not groups:
            self.combo_level = 0
            result.combo_level = self.combo_level
            return result

        cleared_positions: List[Tuple[int, int]] = []
        total_cleared = 0
        for positions in groups.values():
            cleared_positions.extend(list(positions))
            total_cleared += len(positions)

        self.board.clear(cleared_positions)
        self.bomb_meter += total_cleared * 10
        self.garbage_pressure += total_cleared
        self.combo_level += 1

        spawned = 0
        if self.garbage_pressure >= self.config.garbage_pressure_max:
            self.garbage_pressure = 0
            spawned = self.spawn_garbage_penalty()

        if self.bomb_meter >= self.config.bomb_meter_max:
            self.bomb_meter = min(self.bomb_meter, self.config.bomb_meter_max)

        result.matches_cleared = total_cleared
        result.bomb_meter = self.bomb_meter
        result.garbage_pressure = self.garbage_pressure
        result.combo_level = self.combo_level
        result.garbage_spawned = spawned
        result.bomb_ready = self.bomb_meter >= self.config.bomb_meter_max
        return result

    def spawn_garbage_penalty(self) -> int:
        value_min, value_max = self.config.garbage_value_range
        count = 0
        for _ in range(self.config.garbage_spawn_count):
            block = Block(
                BlockType.GARBAGE,
                currency_value=self.rng.randint(value_min, value_max),
            )
            placed = self.spawn_block(block)
            if not placed:
                break
            count += 1
        return count

    def tilt(self, direction: str) -> GameStepResult:
        moved = self.board.tilt(direction)
        result = self.apply_matches()
        result.moved = moved
        return result

    def bomb_multiplier(self) -> float:
        return 1.0 + (self.combo_level * 0.25)

    def detonate(self) -> GameStepResult:
        if self.bomb_meter < self.config.bomb_meter_max:
            raise RuntimeError("Bomb meter is not full")

        total_value = 0
        destroyed_coords: List[Tuple[int, int]] = []

        for x, y in self.board.bombs():
            for nx, ny in self.board.neighborhood(x, y, radius=BOMB_BLAST_RADIUS):
                block = self.board.get(nx, ny)
                if block is None:
                    continue
                if block.block_type == BlockType.CENTER_OBSTACLE:
                    continue
                if block.block_type == BlockType.GARBAGE and block.currency_value:
                    total_value += block.currency_value
                destroyed_coords.append((nx, ny))

        self.board.clear(destroyed_coords)

        gained = int(total_value * self.bomb_multiplier())
        self.total_gold += gained
        self.bomb_meter = 0
        self.combo_level = 0

        return GameStepResult(
            moved=False,
            matches_cleared=0,
            garbage_spawned=0,
            bomb_meter=self.bomb_meter,
            garbage_pressure=self.garbage_pressure,
            combo_level=self.combo_level,
            bomb_ready=False,
            gold_gained=gained,
            total_gold=self.total_gold,
        )

    def is_game_over(self) -> bool:
        return self.board.filled_ratio() >= 0.75

    def copy(self) -> "Game":
        clone = Game(config=self.config, rng=self.rng)
        clone.board = self.board.copy()
        clone.bomb_meter = self.bomb_meter
        clone.garbage_pressure = self.garbage_pressure
        clone.combo_level = self.combo_level
        clone.total_gold = self.total_gold
        return clone
