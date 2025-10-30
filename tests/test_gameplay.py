from __future__ import annotations

import random

import pytest

from panechu.blocks import Block, BlockType
from panechu.board import CENTER_OBSTACLE_COORDS
from panechu.game import Game, GameConfig


@pytest.fixture
def seeded_game() -> Game:
    rng = random.Random(1234)
    config = GameConfig()
    return Game(config=config, rng=rng)


def test_tilt_respects_center_obstacles(seeded_game: Game) -> None:
    board = seeded_game.board
    board.set(0, 0, Block(BlockType.PANECHU, color="red"))
    board.set(1, 0, Block(BlockType.PANECHU, color="blue"))
    board.set(CENTER_OBSTACLE_COORDS[0][0] - 1, CENTER_OBSTACLE_COORDS[0][1], Block(BlockType.BOMB))

    moved = board.tilt("east")
    assert moved is True
    assert board.get(9, 0).block_type == BlockType.PANECHU
    assert board.get(8, 0).block_type == BlockType.PANECHU
    obstacle_neighbor = board.get(CENTER_OBSTACLE_COORDS[0][0] - 1, CENTER_OBSTACLE_COORDS[0][1])
    assert obstacle_neighbor.block_type == BlockType.BOMB


def test_matching_increases_meters(seeded_game: Game) -> None:
    board = seeded_game.board
    board.set(0, 0, Block(BlockType.PANECHU, color="red"))
    board.set(0, 1, Block(BlockType.PANECHU, color="red"))
    board.set(0, 2, Block(BlockType.PANECHU, color="red"))

    result = seeded_game.apply_matches()
    assert result.matches_cleared == 3
    assert result.bomb_meter == 30
    assert result.garbage_pressure == 3
    assert result.combo_level == 1


def test_garbage_penalty_triggers_on_pressure_cap(seeded_game: Game) -> None:
    seeded_game.garbage_pressure = seeded_game.config.garbage_pressure_max - 3
    board = seeded_game.board
    board.set(0, 0, Block(BlockType.PANECHU, color="blue"))
    board.set(0, 1, Block(BlockType.PANECHU, color="blue"))
    board.set(0, 2, Block(BlockType.PANECHU, color="blue"))

    result = seeded_game.apply_matches()
    assert result.garbage_pressure == 0
    assert result.garbage_spawned > 0
    for _, _, block in board.garbage_blocks():
        assert block.currency_value is not None
        assert 5 <= block.currency_value <= 20


def test_detonate_collects_gold_with_multiplier(seeded_game: Game) -> None:
    board = seeded_game.board
    board.set(0, 0, Block(BlockType.PANECHU, color="green"))
    board.set(1, 0, Block(BlockType.PANECHU, color="green"))
    board.set(2, 0, Block(BlockType.PANECHU, color="green"))
    seeded_game.apply_matches()
    assert seeded_game.combo_level == 1

    board.set(0, 0, Block(BlockType.BOMB))
    board.set(0, 1, Block(BlockType.GARBAGE, currency_value=10))
    board.set(1, 1, Block(BlockType.GARBAGE, currency_value=5))

    seeded_game.bomb_meter = seeded_game.config.bomb_meter_max
    result = seeded_game.detonate()
    assert result.gold_gained == int((10 + 5) * 1.25)
    assert result.total_gold == result.gold_gained
    assert seeded_game.combo_level == 0
