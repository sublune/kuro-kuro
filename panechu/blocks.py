"""Block definitions for the Panechu Tilt Puzzle prototype."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional


class BlockType(Enum):
    """Enumerates the different block roles on the board."""

    PANECHU = 0
    BOMB = 1
    GARBAGE = 2
    CENTER_OBSTACLE = auto()

    @property
    def is_movable(self) -> bool:
        """Return True if the block can be moved by tilting."""

        return self in {BlockType.PANECHU, BlockType.BOMB, BlockType.GARBAGE}


@dataclass(slots=True)
class Block:
    """Represents a single board entity."""

    block_type: BlockType
    color: Optional[str] = None
    currency_value: Optional[int] = None

    def copy(self) -> "Block":
        """Return a shallow copy of the block."""

        return Block(
            block_type=self.block_type,
            color=self.color,
            currency_value=self.currency_value,
        )
