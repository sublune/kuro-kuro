"""Board management for the Panechu Tilt Puzzle prototype."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .blocks import Block, BlockType

BOARD_SIZE = 10
CENTER_OBSTACLE_COORDS: Sequence[Tuple[int, int]] = (
    (BOARD_SIZE // 2 - 1, BOARD_SIZE // 2 - 1),
    (BOARD_SIZE // 2 - 1, BOARD_SIZE // 2),
    (BOARD_SIZE // 2, BOARD_SIZE // 2 - 1),
    (BOARD_SIZE // 2, BOARD_SIZE // 2),
)


@dataclass
class Board:
    """Represents the 10x10 playing field."""

    size: int = BOARD_SIZE
    grid: List[List[Optional[Block]]] = field(init=False)

    def __post_init__(self) -> None:
        self.grid = [[None for _ in range(self.size)] for _ in range(self.size)]
        for x, y in CENTER_OBSTACLE_COORDS:
            self.grid[y][x] = Block(BlockType.CENTER_OBSTACLE)

    def inside(self, x: int, y: int) -> bool:
        return 0 <= x < self.size and 0 <= y < self.size

    def get(self, x: int, y: int) -> Optional[Block]:
        if not self.inside(x, y):
            raise IndexError("Coordinates out of bounds")
        return self.grid[y][x]

    def set(self, x: int, y: int, block: Optional[Block]) -> None:
        if not self.inside(x, y):
            raise IndexError("Coordinates out of bounds")
        existing = self.grid[y][x]
        if isinstance(existing, Block) and existing.block_type == BlockType.CENTER_OBSTACLE:
            raise ValueError("Cannot replace a center obstacle block")
        if isinstance(block, Block) and block.block_type == BlockType.CENTER_OBSTACLE:
            raise ValueError("Center obstacles are immutable and set on init")
        self.grid[y][x] = block

    def _iter_coords(self, direction: str) -> Iterable[Tuple[int, int]]:
        range_x = range(self.size)
        range_y = range(self.size)
        if direction == "north":
            range_y = range(self.size)
        elif direction == "south":
            range_y = range(self.size - 1, -1, -1)
        elif direction == "west":
            range_x = range(self.size)
        elif direction == "east":
            range_x = range(self.size - 1, -1, -1)
        else:
            raise ValueError(f"Unknown direction: {direction}")

        for y in range_y:
            for x in range_x:
                yield x, y

    def tilt(self, direction: str) -> bool:
        """Slide movable blocks toward the given direction.

        Returns True if any block moved.
        """

        moved = False
        dx, dy = {
            "north": (0, -1),
            "south": (0, 1),
            "west": (-1, 0),
            "east": (1, 0),
        }[direction]

        for x, y in self._iter_coords(direction):
            block = self.grid[y][x]
            if block is None or block.block_type == BlockType.CENTER_OBSTACLE:
                continue
            if not block.block_type.is_movable:
                continue

            target_x, target_y = x, y
            while True:
                next_x, next_y = target_x + dx, target_y + dy
                if not self.inside(next_x, next_y):
                    break
                next_block = self.grid[next_y][next_x]
                if next_block is None:
                    target_x, target_y = next_x, next_y
                    continue
                if next_block.block_type == BlockType.CENTER_OBSTACLE:
                    break
                if next_block.block_type.is_movable:
                    break
                break
            if (target_x, target_y) != (x, y):
                self.grid[target_y][target_x] = block
                self.grid[y][x] = None
                moved = True
        return moved

    def empty_cells(self) -> List[Tuple[int, int]]:
        empty: List[Tuple[int, int]] = []
        for y in range(self.size):
            for x in range(self.size):
                block = self.grid[y][x]
                if block is None:
                    empty.append((x, y))
        return empty

    def filled_ratio(self) -> float:
        filled = 0
        total = self.size * self.size
        for row in self.grid:
            for block in row:
                if block is not None:
                    filled += 1
        return filled / total

    def matches(self) -> Dict[str, Set[Tuple[int, int]]]:
        """Return matching Panechu groups keyed by color."""

        visited: Set[Tuple[int, int]] = set()
        groups: Dict[str, Set[Tuple[int, int]]] = {}

        for y in range(self.size):
            for x in range(self.size):
                if (x, y) in visited:
                    continue
                block = self.grid[y][x]
                if block is None or block.block_type != BlockType.PANECHU or not block.color:
                    continue
                stack = [(x, y)]
                group: Set[Tuple[int, int]] = set()
                while stack:
                    cx, cy = stack.pop()
                    if (cx, cy) in visited:
                        continue
                    visited.add((cx, cy))
                    current = self.grid[cy][cx]
                    if (
                        current is None
                        or current.block_type != BlockType.PANECHU
                        or current.color != block.color
                    ):
                        continue
                    group.add((cx, cy))
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if self.inside(nx, ny) and (nx, ny) not in visited:
                            stack.append((nx, ny))
                if len(group) >= 3:
                    groups.setdefault(block.color, set()).update(group)
        return groups

    def clear(self, positions: Iterable[Tuple[int, int]]) -> None:
        for x, y in positions:
            if not self.inside(x, y):
                continue
            block = self.grid[y][x]
            if block is None or block.block_type == BlockType.CENTER_OBSTACLE:
                continue
            self.grid[y][x] = None

    def bombs(self) -> List[Tuple[int, int]]:
        coords: List[Tuple[int, int]] = []
        for y in range(self.size):
            for x in range(self.size):
                block = self.grid[y][x]
                if block is not None and block.block_type == BlockType.BOMB:
                    coords.append((x, y))
        return coords

    def garbage_blocks(self) -> List[Tuple[int, int, Block]]:
        results: List[Tuple[int, int, Block]] = []
        for y in range(self.size):
            for x in range(self.size):
                block = self.grid[y][x]
                if block is not None and block.block_type == BlockType.GARBAGE:
                    results.append((x, y, block))
        return results

    def neighborhood(self, x: int, y: int, radius: int = 1) -> List[Tuple[int, int]]:
        coords: List[Tuple[int, int]] = []
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                cx, cy = x + dx, y + dy
                if self.inside(cx, cy):
                    coords.append((cx, cy))
        return coords

    def copy(self) -> "Board":
        clone = Board(size=self.size)
        for y in range(self.size):
            for x in range(self.size):
                block = self.grid[y][x]
                if block is None:
                    clone.grid[y][x] = None
                elif block.block_type == BlockType.CENTER_OBSTACLE:
                    clone.grid[y][x] = Block(BlockType.CENTER_OBSTACLE)
                else:
                    clone.grid[y][x] = block.copy()
        return clone
