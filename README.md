# Panechu Tilt Puzzle Prototype

This repository contains a gameplay prototype for the **Panechu Tilt Puzzle**. The implementation
focuses on the economy-driven Excavator mode described in the design document.

## Key Systems

- **Board Physics** – A 10x10 board with four fixed center obstacles and tilt controls that slide
  movable blocks up to the board edge or the nearest blocker.
- **Matching Engine** – Panechu blocks match in contiguous groups of three or more, increasing the
  Bomb Meter and Garbage Pressure while also building combo chains.
- **Bomb Meter** – Clearing Panechu charges the Bomb Meter. When full, the player can detonate all
  bombs on the field, clearing a 3x3 radius and collecting Gold from any destroyed Garbage blocks.
- **Garbage Pressure** – Tracks the risk of over-clearing. Filling the meter spawns Garbage blocks
  with visible Gold values, raising the stakes for the next detonation.
- **Rogue-lite Progression** – `Progression` and `Upgrade` helpers manage the persistent economy for
  permanent upgrades and temporary run modifiers.

## Running the Tests

```bash
pytest
```
