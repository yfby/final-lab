"""Tests for Lantern Lines game logic.

Covers the worked example, validation, win/loss, key power-up, replay,
AVL behavior, and reachability of at least one win and one loss.
"""

from game_logic import LanternGame, STARTING_RECORDS, compute_postorder_lock, check_win
from bst import BST


def test_worked_example_exact():
    """The worked example from the spec must behave exactly as described."""
    game = LanternGame("Tester")

    # Turn 1: postorder is 25,35,30,45,60,50,40, so 30 is locked.
    assert game.tree.postorder() == [25, 35, 30, 45, 60, 50, 40]
    assert game.locked_key == 30

    # Light 25 (square 2), delete 25, insert 47.
    r1 = game.light_lantern(25)
    assert r1["ok"] is True
    assert r1["deleted_id"] == 25
    assert r1["square"] == 2
    assert r1["inserted_id"] == 47
    assert r1["inserted_square"] == 3
    assert game.tree.find_node(25) is None
    assert game.tree.find_node(47) is not None
    assert game.tree.find_node(47).data == 3
    assert 2 in game.lit_squares

    # Turn 2: postorder is 35,30,47,45,60,50,40, so 47 is now locked.
    assert game.tree.postorder() == [35, 30, 47, 45, 60, 50, 40]
    assert game.locked_key == 47

    # Light 30 (square 1) and delete it (one child, 35 is promoted).
    r2 = game.light_lantern(30)
    assert r2["ok"] is True
    assert r2["deleted_id"] == 30
    assert r2["square"] == 1
    assert game.tree.find_node(30) is None
    # 35 should now be the left child of 40 (promoted).
    node_40 = game.tree.find_node(40)
    assert node_40 is not None
    assert node_40.left is not None
    assert node_40.left.key == 35

    # Postorder becomes 35,47,45,60,50,40, so 45 is locked and 47 is free.
    assert game.tree.postorder() == [35, 47, 45, 60, 50, 40]
    assert game.locked_key == 45
    # 47 is free (present and not locked).
    assert game.tree.find_node(47) is not None
    assert game.locked_key != 47

    # Turn 3: light 47 (square 3) to complete the top row and win.
    r3 = game.light_lantern(47)
    assert r3["ok"] is True
    assert r3["square"] == 3
    assert r3["won"] is True
    assert r3["game_over"] is True
    # Top row is squares 1,2,3.
    assert 1 in game.lit_squares
    assert 2 in game.lit_squares
    assert 3 in game.lit_squares
    assert game.winning_line == (1, 2, 3)


def test_locked_id_rejected_without_turn():
    """Selecting a locked lantern changes nothing and costs no turn."""
    game = LanternGame("Tester")
    assert game.locked_key == 30  # initial lock
    before_post = game.tree.postorder()
    before_lit = set(game.lit_squares)
    before_moves = game.moves_made
    before_score = game.score

    result = game.light_lantern(30)
    assert result["ok"] is False
    assert result["locked"] is True
    assert game.moves_made == before_moves
    assert game.score == before_score
    assert game.lit_squares == before_lit
    assert game.tree.postorder() == before_post
    # Locked lantern stays in the tree.
    assert game.tree.find_node(30) is not None


def test_invalid_inputs_rejected():
    """Blank, non-integer, missing, and removed IDs are rejected safely."""
    game = LanternGame("Tester")

    # Blank input.
    r_blank = game.light_lantern("")
    assert r_blank["ok"] is False
    assert game.moves_made == 0

    r_spaces = game.light_lantern("   ")
    assert r_spaces["ok"] is False
    assert game.moves_made == 0

    # Non-integer input.
    r_text = game.light_lantern("abc")
    assert r_text["ok"] is False
    assert game.moves_made == 0

    r_float = game.light_lantern("2.5")
    assert r_float["ok"] is False
    assert game.moves_made == 0

    # Missing ID (never in tree).
    r_missing = game.light_lantern(999)
    assert r_missing["ok"] is False
    assert game.moves_made == 0

    # Removed ID (light 25 first, then try again).
    game.light_lantern(25)
    assert game.moves_made == 1
    r_removed = game.light_lantern(25)
    assert r_removed["ok"] is False
    assert game.moves_made == 1


def test_loss_after_four_moves_no_line():
    """A game with no line after 4 moves is a loss."""
    game = LanternGame("Tester")
    # Turn 1: light 25 (sq 2), inserts 47. lock was 30.
    r1 = game.light_lantern(25)
    assert r1["ok"] is True and not r1["game_over"]
    # Turn 2: lock is 47; light 35 (sq 7).
    assert game.locked_key == 47
    r2 = game.light_lantern(35)
    assert r2["ok"] is True and not r2["game_over"]
    # Turn 3: light 60 (sq 4) - chosen to avoid making a line.
    r3 = game.light_lantern(60)
    assert r3["ok"] is True and not r3["game_over"]
    # Turn 4: light 40 (sq 5) - gives 2,7,4,5 no line.
    r4 = game.light_lantern(40)
    assert r4["ok"] is True
    assert r4["game_over"] is True
    assert r4["won"] is False
    assert game.moves_made == 4
    assert check_win(game.lit_squares) is None


def test_win_detected():
    """A winning line ends the game as a win."""
    game = LanternGame("Tester")
    # Follow the worked example which produces a win.
    game.light_lantern(25)
    game.light_lantern(30)
    result = game.light_lantern(47)
    assert result["won"] is True
    assert result["game_over"] is True
    assert result["winning_line"] == (1, 2, 3)


def test_lantern_key_power_up():
    """Lantern Key allows lighting the currently locked lantern once."""
    game = LanternGame("Tester")
    assert game.key_available is True
    assert game.locked_key == 30

    # Using the key on a non-locked target is rejected.
    bad = game.use_lantern_key(25)
    assert bad["ok"] is False
    assert game.key_available is True
    assert game.moves_made == 0

    # Use key on the locked lantern (30, square 1).
    result = game.use_lantern_key(30)
    assert result["ok"] is True
    assert result["used_key"] is True
    assert game.key_available is False
    assert 1 in game.lit_squares  # square for key 30
    assert game.moves_made == 1

    # Key cannot be used again.
    # Make 45 locked situation? just verify key unavailable.
    again = game.use_lantern_key()
    assert again["ok"] is False
    assert game.key_available is False


def test_replay_resets_everything():
    """Replay rebuilds the starting tree and resets all progress."""
    game = LanternGame("Tester")
    game.light_lantern(25)
    game.light_lantern(30)
    assert game.moves_made == 2
    assert len(game.lit_squares) > 0

    result = game.replay("Tester")
    assert result["ok"] is True
    assert game.moves_made == 0
    assert game.score == 0
    assert game.lit_squares == set()
    assert game.game_over is False
    assert game.won is False
    assert game.key_available is True
    assert game.locked_key == 30
    # Tree rebuilt in original insertion order.
    assert game.tree.preorder() == [40, 30, 25, 35, 50, 45, 60]
    assert game.tree.inorder() == [25, 30, 35, 40, 45, 50, 60]
    assert game.tree.postorder() == [25, 35, 30, 45, 60, 50, 40]
    assert game.tree.level_order() == [40, 30, 50, 25, 35, 45, 60]
    # 47 should not be present after reset.
    assert game.tree.find_node(47) is None


def test_avl_rebalance_keeps_inorder_unchanged():
    """AVL rebalance keeps inorder unchanged and fixes the demo case."""
    game = LanternGame("Tester")
    demo = game.load_avl_demo()
    before = demo["before"]
    assert before["root_bf"] == -2
    assert before["inorder"] == [35, 40, 45, 47, 50, 60]

    info = game.rebalance_tree()
    assert info["inorder_unchanged"] is True
    assert info["before_inorder"] == [35, 40, 45, 47, 50, 60]
    assert info["after_inorder"] == [35, 40, 45, 47, 50, 60]
    # After RL rebalance on the demo case, root should be 45.
    assert game.tree.root.key == 45
    # Rotations should indicate RL (right then left).
    assert len(info["rotations"]) == 2
    assert "rotate_right" in info["rotations"][0]
    assert "rotate_left" in info["rotations"][1]


def test_search_is_free_and_shows_path():
    """Search does not consume a turn and reports the path."""
    game = LanternGame("Tester")
    r = game.search_lantern(45)
    assert r["ok"] is True
    assert r["found"] is True
    assert r["path"] == [40, 50, 45]
    assert game.moves_made == 0

    r2 = game.search_lantern(47)
    assert r2["ok"] is True
    assert r2["found"] is False
    assert r2["path"] == [40, 50, 45]
    assert game.moves_made == 0


def test_bruteforce_reachability_win_and_loss():
    """Brute force over all legal move sequences proves a win and a loss are reachable.

    This respects the postorder lock before each turn and the first-move insert of 47.
    It does not use the Lantern Key (that is optional); it explores normal moves.
    """
    # We DFS over (tree snapshot state) represented by game-like simulation.
    # To keep states small, represent state as (inorder_keys_with_data, moves_made, lit_squares_tuple).
    # But easier to simulate with copies of the game logic using fresh BSTs.
    from copy import deepcopy

    def snapshot_state(g):
        """Create a hashable snapshot for visited-state pruning."""
        return (tuple(g.tree.inorder()), tuple(g.tree.postorder()), tuple(sorted(g.lit_squares)), g.moves_made, g.key_available)

    start = LanternGame("Tester")
    stack = [start]
    seen = set()
    found_win = False
    found_loss = False

    # Limit exploration defensively; the game tree is tiny (<=4 moves, small branching).
    explored = 0
    while stack and (not (found_win and found_loss)) and explored < 20000:
        g = stack.pop()
        explored += 1
        snap = snapshot_state(g)
        if snap in seen:
            continue
        seen.add(snap)

        if g.game_over:
            if g.won:
                found_win = True
            else:
                found_loss = True
            continue

        # Determine legal moves (keys in tree that are not locked).
        lock = compute_postorder_lock(g.tree)
        candidates = g.tree.inorder()  # all available keys
        for key in candidates:
            if lock is not None and key == lock:
                continue
            # Simulate the move on a fresh copy.
            ng = LanternGame(g.player_name)
            # Replay history to reach the same state.
            ng.tree = _clone_bst(g.tree)
            ng.lit_squares = set(g.lit_squares)
            ng.moves_made = g.moves_made
            ng.score = g.score
            ng.key_available = g.key_available
            ng.game_over = g.game_over
            ng.won = g.won
            ng.winning_line = g.winning_line
            ng.locked_key = compute_postorder_lock(ng.tree)
            res = ng.light_lantern(key)
            if res["ok"]:
                stack.append(ng)

    assert found_win, "Expected at least one reachable win sequence"
    assert found_loss, "Expected at least one reachable loss sequence"


def _clone_bst(tree):
    """Clone a BST by reinserting nodes in level order (preserves shape).

    Uses only tree operations/traversal output; no dict-keyed-by-id shortcut.
    """
    new_tree = BST()
    # Rebuild by inserting in level order so the structure is preserved.
    # We need key->data mapping from the original tree.
    # Gather pairs via level order keys and look up data from nodes.
    for key in tree.level_order():
        node = tree.find_node(key)
        new_tree.insert(key, node.data)
    return new_tree
