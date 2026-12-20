# Lantern Lines (CS213 Final Lab - Group 9)

A fully playable, graphical, offline Python game where a Binary Search Tree (BST) controls every turn. The GUI is built with **PySide6 (Qt)** and the project is managed with `uv`.

> Note: the original exam spec requested Tkinter and only `pytest` as a dev dependency. This version was switched to PySide6 at your request, so `PySide6` is now a runtime dependency in `pyproject.toml`.

## Team Members and Roles (placeholders)

| Role | Name | Notes |
|---|---|---|
| Game Producer / Team Leader | [Name Here] | [Responsibilities / evidence] |
| Lead Game Programmer | [Name Here] | [Responsibilities / evidence] |
| Gameplay and Logic Programmer | [Name Here] | [Responsibilities / evidence] |
| Game Designer and Writer | [Name Here] | [Responsibilities / evidence] |
| QA Tester and Documentation Lead | [Name Here] | [Responsibilities / evidence] |

> Update this table with real names and contributions before submission. Also complete `contributions.md`.

## Setup (uv)

This project is already a `uv` environment. Do not recreate the environment.

Requirements:
- Python 3.12+ (project uses `uv`)
- `uv` installed
- A desktop environment/display for the Qt GUI (PySide6)

Install/sync dependencies (pytest is the only dev dependency):

```bash
uv sync
```

PySide6 check:

```bash
uv run python -c "from PySide6 import QtWidgets; print('pyside6 ok')"
```

## Launch

Run the game with:

```bash
uv run python game.py
```

## Run Tests

```bash
uv run pytest
```

## Controls

- **Start screen**: enter a non-blank player name, then click **Start Game**.
- **Light lantern**: type a lantern ID and click **Light lantern** (uses a turn).
- **Search (free)**: type a lantern ID and click **Search (free)** to show the BST search path. This does **not** use a turn or score.
- **Click a tree node**: selects that lantern ID in the input box.
- **Use Lantern Key**: uses the one-time power-up to light the currently locked lantern.
- **Rebalance (AVL)**: rebalances the current BST and shows before/after, rotation(s), and that inorder is unchanged.
- **AVL demo**: loads the page-4 demo scenario (insert 47, delete 25, delete 30) so you can rebalance it.
- **Replay**: resets the game to the starting tree and clears all progress.

## Game Rules (Win/Loss)

- The board is a 3x3 grid numbered 1-9 (left to right, top to bottom). Each lantern lights one square.
- Starting records `(ID -> square)` inserted in this exact order: `40->5, 30->1, 50->9, 25->2, 35->7, 45->6, 60->4`.
- **Win**: as soon as three lit squares form a row, column, or diagonal.
- **Loss**: after 4 moves with no winning line.
- Invalid actions (blank/non-integer/missing/removed/locked IDs) are rejected safely with a message and **do not** consume a turn or score.

## Tree Operations (BST)

The BST implementation (`bst.py`) includes:
- `insert` (rejects duplicates without changing the existing record)
- `search` (returns the path of keys visited and whether found; compares one key at a time and stops at a match or empty link)
- `delete` (leaf, one child, two children; for two children copies the inorder successor's **key and data**, then removes the old successor; updates root when needed)
- Traversals: preorder, inorder, postorder, level order (BFS using `collections.deque`)
- Reports: min (follow left links), max (follow right links), height (leaf = 0, empty = -1), root balance factor = left height - right height
- AVL helpers: `rotate_left`, `rotate_right`, and `rebalance` (handles LL, RR, LR, RL). Automatic balancing is **off by default**.

## The Three Gameplay Changes

1. **Delete and insert rule (tree drives board):** after a lantern is lit, it is deleted from the BST, but its square stays lit on the board. After the **first move only**, lantern `47` with square `3` is inserted into the BST.
2. **Postorder lock rule:** before each turn, postorder is recomputed from the current BST and only the **3rd lantern in that postorder** is locked. A locked lantern stays in the tree. Selecting it changes nothing and costs no turn. If the tree has fewer than 3 nodes, nothing is locked.
3. **Lantern Key power-up (original):** the player has **one Lantern Key per game**. Using it lets the player light the currently locked lantern once. The key status is shown on screen. (This is intentionally isolated in `game_logic.py` so the team can swap it for another idea.)

## Worked Example (must behave exactly)

- Turn 1: postorder is `25,35,30,45,60,50,40`, so `30` is locked. Light `25` (square 2), delete `25`, insert `47`.
- Turn 2: postorder is `35,30,47,45,60,50,40`, so `47` is now locked. Light `30` (square 1) and delete it (one child, `35` promoted). Postorder becomes `35,47,45,60,50,40`, so `45` is locked and `47` is free.
- Turn 3: light `47` (square 3) to complete the top row and win.

## Architecture

- `bst.py` - BST data structure and algorithms only (no Tkinter, no game rules)
- `game_logic.py` - game state/rules (turns, lock, key, score, win/loss, replay)
- `gui.py` - PySide6 (Qt) interface only
- `game.py` - entry point (`uv run python game.py`)
- `tests/test_bst.py` - BST unit tests
- `tests/test_game.py` - game logic tests

## Screenshots

Add screenshots to the `screenshots/` folder and reference them here.

- [ ] Start screen (`screenshots/start-screen.png`)
- [ ] Gameplay / tree view (`screenshots/gameplay.png`)
- [ ] Win or loss summary (`screenshots/end-screen.png`)
- [ ] AVL demo / rebalance (`screenshots/avl-demo.png`)
