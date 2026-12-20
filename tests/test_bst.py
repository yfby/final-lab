"""Tests for the BST module.

These tests follow the exact worked sequence from the exam spec.
Balancing is off by default, so the tree behaves as a plain BST.
"""

from bst import BST


def build_spec_tree():
    """Build the starting tree by inserting keys in the required order.

    Starting records (ID -> square): 40->5, 30->1, 50->9, 25->2, 35->7, 45->6, 60->4.
    Returns the BST.
    """
    tree = BST()
    records = [(40, 5), (30, 1), (50, 9), (25, 2), (35, 7), (45, 6), (60, 4)]
    for key, data in records:
        result = tree.insert(key, data)
        assert result["inserted"] is True
        assert result["duplicate"] is False
    return tree


def test_traversals_on_starting_tree():
    """Traversals must match the spec exactly for the starting tree."""
    tree = build_spec_tree()
    assert tree.preorder() == [40, 30, 25, 35, 50, 45, 60]
    assert tree.inorder() == [25, 30, 35, 40, 45, 50, 60]
    assert tree.postorder() == [25, 35, 30, 45, 60, 50, 40]
    assert tree.level_order() == [40, 30, 50, 25, 35, 45, 60]


def test_search_paths():
    """Search returns the visited path and whether the key was found."""
    tree = build_spec_tree()
    found = tree.search(45)
    assert found["path"] == [40, 50, 45]
    assert found["found"] is True

    missing = tree.search(47)
    assert missing["path"] == [40, 50, 45]
    assert missing["found"] is False


def test_report_values():
    """Report values must match the spec for the starting tree."""
    tree = build_spec_tree()
    assert tree.min_node().key == 25
    assert tree.max_node().key == 60
    assert tree.height() == 2
    assert tree.root_balance_factor() == 0


def test_spec_sequence_step_by_step():
    """Run the full spec mutation sequence on the SAME tree, step by step.

    After each step we check the required outcome and keep the tree for the next step.
    """
    tree = build_spec_tree()

    # 1. insert 47: it is the right child of 45, height 3
    r1 = tree.insert(47, 3)
    assert r1["inserted"] is True
    assert r1["duplicate"] is False
    node_45 = tree.find_node(45)
    assert node_45 is not None
    assert node_45.right is not None
    assert node_45.right.key == 47
    assert node_45.right.data == 3
    assert node_45.left is None
    assert tree.height() == 3
    assert tree.inorder() == [25, 30, 35, 40, 45, 47, 50, 60]

    # 2. insert 47 again: rejected, still 8 nodes
    r2 = tree.insert(47, 999)
    assert r2["inserted"] is False
    assert r2["duplicate"] is True
    assert len(tree.inorder()) == 8
    # Existing record must remain unchanged.
    assert tree.find_node(47).data == 3

    # 3. delete 25: leaf removed, left link of 30 is empty
    d3 = tree.delete(25)
    assert d3["deleted"] is True
    node_30 = tree.find_node(30)
    assert node_30 is not None
    assert node_30.left is None
    assert tree.find_node(25) is None
    assert tree.inorder() == [30, 35, 40, 45, 47, 50, 60]

    # 4. delete 30: 35 becomes left child of 40
    d4 = tree.delete(30)
    assert d4["deleted"] is True
    node_40 = tree.find_node(40)
    assert node_40 is not None
    assert node_40.left is not None
    assert node_40.left.key == 35
    assert node_40.left.data == 7
    assert tree.find_node(30) is None
    assert tree.inorder() == [35, 40, 45, 47, 50, 60]

    # 5. delete 40: 45 becomes root, 47 becomes left child of 50
    d5 = tree.delete(40)
    assert d5["deleted"] is True
    assert tree.root is not None
    assert tree.root.key == 45
    node_50 = tree.find_node(50)
    assert node_50 is not None
    assert node_50.left is not None
    assert node_50.left.key == 47
    assert node_50.left.data == 3
    assert tree.find_node(40) is None

    # 6. inorder is 35,45,47,50,60
    assert tree.inorder() == [35, 45, 47, 50, 60]

    # Each remaining key keeps its original game data after every step.
    expected_data = {35: 7, 45: 6, 47: 3, 50: 9, 60: 4}
    for key, data in expected_data.items():
        node = tree.find_node(key)
        assert node is not None
        assert node.data == data


def test_delete_missing_key():
    """Deleting a missing key returns a clear result and changes nothing."""
    tree = build_spec_tree()
    before = tree.inorder()
    result = tree.delete(999)
    assert result["deleted"] is False
    assert tree.inorder() == before
