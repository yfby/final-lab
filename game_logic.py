"""Game logic for Lantern Lines.

This module holds game state and rules. It has no Tkinter imports.
Every action returns a result dict/message instead of raising errors.
"""

from bst import BST


# Starting records (ID -> square), inserted into the BST in exactly this order.
STARTING_RECORDS = [(40, 5), (30, 1), (50, 9), (25, 2), (35, 7), (45, 6), (60, 4)]

# The lantern inserted after the FIRST move only.
FIRST_MOVE_INSERT = (47, 3)

# Maximum number of moves before a loss (if no winning line).
MAX_MOVES = 4

# All winning lines on the 3x3 grid (squares numbered 1-9, row by row).
WIN_LINES = [
    (1, 2, 3),
    (4, 5, 6),
    (7, 8, 9),
    (1, 4, 7),
    (2, 5, 8),
    (3, 6, 9),
    (1, 5, 9),
    (3, 5, 7),
]

# Score values (kept as named constants so they are easy to change).
SCORE_PER_LANTERN = 10
SCORE_WIN_BONUS = 50


def compute_postorder_lock(tree):
    """Compute the locked lantern key from the tree's current postorder.

    Returns the 3rd key in postorder (index 2), or None if the tree has
    fewer than 3 nodes. The locked lantern stays in the tree.
    """
    post = tree.postorder()
    if len(post) < 3:
        return None
    # The 3rd lantern in postorder is at index 2 (0-based).
    return post[2]


def check_win(lit_squares):
    """Check whether any winning line is fully lit.

    Returns the winning line tuple if found, otherwise None.
    """
    lit = set(lit_squares)
    for line in WIN_LINES:
        if line[0] in lit and line[1] in lit and line[2] in lit:
            return line
    return None


class LanternGame:
    """Holds all state and rules for one Lantern Lines game.

    The GUI should call these methods and display the returned result dicts.
    """

    def __init__(self, player_name=""):
        # Player name shown on screen.
        self.player_name = player_name
        # The BST that controls lantern availability.
        self.tree = BST()
        # Set of board squares that are currently lit.
        self.lit_squares = set()
        # Number of successful moves made so far.
        self.moves_made = 0
        # Current score.
        self.score = 0
        # Whether the one-time Lantern Key power-up is still available.
        self.key_available = True
        # Whether the game has ended.
        self.game_over = False
        # Whether the player won.
        self.won = False
        # The winning line, if any.
        self.winning_line = None
        # Human-readable status message for the GUI.
        self.message = "Welcome to Lantern Lines!"
        # History of action results (dicts) for display/debugging.
        self.history = []
        # The currently locked key (recomputed before each turn).
        self.locked_key = None
        # Build the starting tree.
        self._build_starting_tree()
        # Compute the initial lock for turn 1.
        self.locked_key = compute_postorder_lock(self.tree)

    def _build_starting_tree(self):
        """Build a fresh BST and insert starting records in the required order."""
        self.tree = BST()
        for key, square in STARTING_RECORDS:
            # Insert each starting record; order matters for the BST shape.
            self.tree.insert(key, square)

    def reset(self, player_name=None):
        """Reset all game progress and rebuild the starting tree.

        Keeps the existing player name unless a new one is provided.
        Returns a result dict.
        """
        if player_name is not None:
            self.player_name = player_name
        self.tree = BST()
        self.lit_squares = set()
        self.moves_made = 0
        self.score = 0
        self.key_available = True
        self.game_over = False
        self.won = False
        self.winning_line = None
        self.message = "Game reset. Good luck!"
        self.history = []
        self._build_starting_tree()
        self.locked_key = compute_postorder_lock(self.tree)
        return {
            "ok": True,
            "action": "reset",
            "message": self.message,
            "locked_key": self.locked_key,
            "postorder": self.tree.postorder(),
        }

    def replay(self, player_name=None):
        """Replay the game by resetting everything (alias for reset)."""
        return self.reset(player_name=player_name)

    # ------------------------------------------------------------------
    # Input parsing / validation helpers
    # ------------------------------------------------------------------

    def _parse_id(self, raw_value):
        """Parse and validate a lantern ID input.

        Returns (key, error_message). On success error_message is None.
        Rejects blank and non-integer input without using a turn.
        """
        # Reject None or blank input.
        if raw_value is None:
            return None, "Please enter a lantern ID."
        text = str(raw_value).strip()
        if text == "":
            return None, "Please enter a lantern ID."
        # Reject non-integer input.
        try:
            # Allow integer strings like "25" but not floats like "2.5".
            if any(ch not in "+-0123456789" for ch in text):
                return None, "Lantern ID must be a whole number."
            key = int(text)
        except ValueError:
            return None, "Lantern ID must be a whole number."
        return key, None

    # ------------------------------------------------------------------
    # Queries / display helpers
    # ------------------------------------------------------------------

    def get_state(self):
        """Return a snapshot of the current game state for the GUI."""
        return {
            "player_name": self.player_name,
            "moves_made": self.moves_made,
            "max_moves": MAX_MOVES,
            "score": self.score,
            "key_available": self.key_available,
            "locked_key": self.locked_key,
            "lit_squares": sorted(self.lit_squares),
            "game_over": self.game_over,
            "won": self.won,
            "winning_line": self.winning_line,
            "message": self.message,
            "postorder": self.tree.postorder(),
            "preorder": self.tree.preorder(),
            "inorder": self.tree.inorder(),
            "level_order": self.tree.level_order(),
            "min": self.tree.min_node().key if self.tree.min_node() else None,
            "max": self.tree.max_node().key if self.tree.max_node() else None,
            "height": self.tree.height(),
            "root_bf": self.tree.root_balance_factor(),
        }

    # ------------------------------------------------------------------
    # Core actions
    # ------------------------------------------------------------------

    def search_lantern(self, raw_value):
        """Search for a lantern ID without consuming a turn.

        Returns a result dict including the search path and whether it was found.
        Missing IDs end at an empty link (path shows nodes checked).
        """
        key, error = self._parse_id(raw_value)
        if error:
            result = {
                "ok": False,
                "action": "search",
                "message": error,
                "path": [],
                "found": False,
                "key": raw_value,
            }
            self.message = error
            return result

        search_result = self.tree.search(key)
        found = search_result["found"]
        path = search_result["path"]
        if found:
            node = search_result["node"]
            message = f"Search {key}: path {path} -> found (square {node.data})."
        else:
            message = f"Search {key}: path {path} -> not found (ended at empty link)."
        self.message = message
        result = {
            "ok": True,
            "action": "search",
            "key": key,
            "path": path,
            "found": found,
            "message": message,
            "node_data": search_result["node"].data if search_result["node"] else None,
        }
        return result

    def light_lantern(self, raw_value, use_key=False):
        """Light the lantern with the given ID (a player move).

        Validates input and game rules. Invalid/locked/missing IDs do not
        consume a turn or score. On success: deletes the lantern from the BST,
        lights its square, applies first-move insert, updates score/lock/win.
        Returns a detailed result dict.
        """
        # Recompute lock before the turn (rule: before each turn).
        self.locked_key = compute_postorder_lock(self.tree)

        if self.game_over:
            result = self._fail("light", raw_value, "The game is over. Press Replay to start again.")
            return result

        key, error = self._parse_id(raw_value)
        if error:
            return self._fail("light", raw_value, error)

        # Check that the lantern exists in the tree (not removed/missing).
        search_result = self.tree.search(key)
        if not search_result["found"]:
            return self._fail(
                "light",
                key,
                f"Lantern {key} is not available (missing or already removed). No turn used.",
                path=search_result["path"],
            )

        # Enforce the postorder lock (unless the Lantern Key is used).
        used_key = False
        if self.locked_key is not None and key == self.locked_key:
            if use_key and self.key_available:
                # Use the one-time key to allow lighting the locked lantern.
                used_key = True
            else:
                return self._fail(
                    "light",
                    key,
                    f"Lantern {key} is locked (3rd in postorder). No turn used.",
                    path=search_result["path"],
                    locked=True,
                )

        # The move is valid: perform it.
        node = search_result["node"]
        square = node.data
        path = search_result["path"]

        # Consume the key if it was used for this move.
        if used_key:
            self.key_available = False

        # Delete the lantern from the BST; its square stays lit on the board.
        self.tree.delete(key)
        self.lit_squares.add(square)
        self.moves_made += 1
        self.score += SCORE_PER_LANTERN

        # After the FIRST move only, insert lantern 47 with square 3.
        inserted_id = None
        inserted_square = None
        if self.moves_made == 1:
            ins = self.tree.insert(FIRST_MOVE_INSERT[0], FIRST_MOVE_INSERT[1])
            if ins["inserted"]:
                inserted_id = FIRST_MOVE_INSERT[0]
                inserted_square = FIRST_MOVE_INSERT[1]

        # Recompute postorder/lock after the move (this is the next turn's lock).
        new_postorder = self.tree.postorder()
        new_lock = compute_postorder_lock(self.tree)
        self.locked_key = new_lock

        # Check win/loss.
        win_line = check_win(self.lit_squares)
        if win_line is not None:
            self.won = True
            self.game_over = True
            self.winning_line = win_line
            self.score += SCORE_WIN_BONUS
            self.message = f"You win! Lit squares {list(win_line)} form a line."
        elif self.moves_made >= MAX_MOVES:
            self.won = False
            self.game_over = True
            self.message = f"No line after {MAX_MOVES} moves. You lose."
        else:
            self.message = f"Lit lantern {key} (square {square})."

        result = {
            "ok": True,
            "action": "light",
            "key": key,
            "square": square,
            "path": path,
            "deleted_id": key,
            "inserted_id": inserted_id,
            "inserted_square": inserted_square,
            "new_postorder": new_postorder,
            "new_lock": new_lock,
            "moves_made": self.moves_made,
            "score": self.score,
            "lit_squares": sorted(self.lit_squares),
            "won": self.won,
            "game_over": self.game_over,
            "winning_line": win_line,
            "used_key": used_key,
            "key_available": self.key_available,
            "message": self.message,
        }
        self.history.append(result)
        return result

    def use_lantern_key(self, raw_value=None):
        """Use the one-time Lantern Key to light the currently locked lantern.

        If raw_value is provided, it must match the locked lantern. If omitted,
        the currently locked lantern is targeted automatically.
        Returns a result dict (same shape as light_lantern).
        """
        # Recompute lock before the turn.
        self.locked_key = compute_postorder_lock(self.tree)

        if self.game_over:
            return self._fail("key", raw_value, "The game is over. Press Replay to start again.")
        if not self.key_available:
            return self._fail("key", raw_value, "Lantern Key was already used.")
        if self.locked_key is None:
            return self._fail("key", raw_value, "There is no locked lantern to use the key on.")

        # If a specific ID was given, make sure it is the locked one.
        if raw_value is not None and str(raw_value).strip() != "":
            key, error = self._parse_id(raw_value)
            if error:
                return self._fail("key", raw_value, error)
            if key != self.locked_key:
                return self._fail(
                    "key",
                    key,
                    f"Lantern Key can only be used on the locked lantern ({self.locked_key}).",
                )

        # Light the locked lantern using the key.
        return self.light_lantern(self.locked_key, use_key=True)

    def _fail(self, action, key, message, path=None, locked=False):
        """Build a failure result dict without changing game state.

        Used for invalid/locked/missing input so no turn or score is consumed.
        """
        self.message = message
        return {
            "ok": False,
            "action": action,
            "key": key,
            "message": message,
            "path": path or [],
            "locked": locked,
            "moves_made": self.moves_made,
            "score": self.score,
            "lit_squares": sorted(self.lit_squares),
            "game_over": self.game_over,
            "won": self.won,
            "key_available": self.key_available,
            "locked_key": self.locked_key,
        }

    # ------------------------------------------------------------------
    # AVL demo / rebalance helpers (for GUI panel)
    # ------------------------------------------------------------------

    def rebalance_tree(self):
        """Rebalance the current game's BST and return before/after info.

        This uses the BST's rebalance_tree() method. It does not change
        game rules/state except the tree shape.
        """
        before = self.tree.snapshot()
        info = self.tree.rebalance_tree()
        after = self.tree.snapshot()
        # Lock may change because postorder changes after rebalancing.
        self.locked_key = compute_postorder_lock(self.tree)
        info["before"] = before
        info["after"] = after
        info["new_lock"] = self.locked_key
        info["message"] = (
            f"Rebalanced. Rotations: {info['rotations'] or ['none']}. "
            f"Inorder unchanged: {info['inorder_unchanged']}."
        )
        self.message = info["message"]
        return info

    def load_avl_demo(self):
        """Load the page-4 AVL demo scenario on a fresh BST.

        Steps: insert 47, delete 25, delete 30 (starting from the spec starting tree).
        This creates root BF -2 with a Right-Left case. Does not affect score/moves;
        it is a demonstration mode that resets the board to a clean demo state.
        """
        # Reset to a clean state, then apply the demo operations.
        self.reset(self.player_name)
        self.tree.insert(47, 3)
        self.tree.delete(25)
        self.tree.delete(30)
        # Sync lock to the demo tree.
        self.locked_key = compute_postorder_lock(self.tree)
        before = self.tree.snapshot()
        self.message = (
            "AVL demo loaded (insert 47, delete 25, delete 30). "
            f"Root BF is {before['root_bf']} (Right-Left case)."
        )
        return {
            "ok": True,
            "action": "avl_demo",
            "message": self.message,
            "before": before,
            "locked_key": self.locked_key,
        }
