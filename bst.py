"""Binary Search Tree module for Lantern Lines.

This module contains only tree data structures and operations.
It has no Tkinter imports and no game rules.
"""

from collections import deque


class Node:
    """A single node in the binary search tree.

    Each node stores a lantern key, its game data (square number),
    and links to left and right children.
    """

    def __init__(self, key, data, left=None, right=None):
        # The lantern ID used for BST ordering.
        self.key = key
        # The game data for this lantern (the board square number).
        self.data = data
        # Reference to the left child node, or None.
        self.left = left
        # Reference to the right child node, or None.
        self.right = right


class BST:
    """A binary search tree for lantern records.

    The tree keeps a reference to the root node. Automatic AVL balancing
    is off by default so plain BST behavior is predictable for tests.
    """

    def __init__(self):
        # Root node of the tree; None means the tree is empty.
        self.root = None
        # When False, insert/delete keep plain BST shape (no auto-rebalancing).
        self.auto_balance = False

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    def insert(self, key, data):
        """Insert a key/data record into the BST.

        Returns a dict describing the result. Duplicate keys are rejected
        and the existing record is left unchanged.
        """
        result = {"inserted": False, "duplicate": False, "key": key, "data": data}
        self.root, inserted, duplicate = self._insert_node(self.root, key, data)
        result["inserted"] = inserted
        result["duplicate"] = duplicate
        return result

    def _insert_node(self, node, key, data):
        """Recursive helper that inserts into a subtree.

        Returns (node, inserted, duplicate). The returned node is the
        (possibly rebalanced) root of this subtree.
        """
        # Empty spot found: create and attach a new node.
        if node is None:
            return Node(key, data), True, False

        # Compare one key at a time to decide where to go.
        if key < node.key:
            node.left, inserted, duplicate = self._insert_node(node.left, key, data)
        elif key > node.key:
            node.right, inserted, duplicate = self._insert_node(node.right, key, data)
        else:
            # Duplicate key: reject without changing the existing record.
            return node, False, True

        # Rebalance only when automatic balancing is enabled.
        if self.auto_balance:
            node, _ = self.rebalance(node)
        return node, inserted, duplicate

    def search(self, key):
        """Search for a key in the BST.

        Compares one key at a time and stops at a match or an empty link.
        Returns a dict with:
          - path: list of keys visited in order
          - found: True if the key exists
          - node: the matching Node, or None if not found
        """
        path = []
        current = self.root
        # Walk down the tree until we find the key or hit an empty link.
        while current is not None:
            path.append(current.key)
            if key == current.key:
                return {"path": path, "found": True, "node": current}
            if key < current.key:
                current = current.left
            else:
                current = current.right
        # Not found: path includes every node checked before the empty link.
        return {"path": path, "found": False, "node": None}

    def delete(self, key):
        """Delete a key from the BST.

        Handles leaf, one-child, and two-children cases. For two children,
        copies the inorder successor's key and data into the node, then
        removes the old successor node. Updates the root when needed.
        Returns a dict describing the result.
        """
        # First confirm whether the key exists so we can report accurately.
        found = self.search(key)["found"]
        if not found:
            return {"deleted": False, "key": key, "reason": "not found"}
        self.root, _ = self._delete_node(self.root, key)
        return {"deleted": True, "key": key}

    def _delete_node(self, node, key):
        """Recursive helper that deletes a key from a subtree.

        Returns (node, removed) where node is the (possibly rebalanced)
        root of this subtree.
        """
        if node is None:
            return None, False

        # Compare one key at a time to find the node to delete.
        if key < node.key:
            node.left, removed = self._delete_node(node.left, key)
        elif key > node.key:
            node.right, removed = self._delete_node(node.right, key)
        else:
            removed = True
            # Case 1: leaf node (no children) - remove it.
            if node.left is None and node.right is None:
                return None, True
            # Case 2: one child - promote the existing child.
            if node.left is None:
                return node.right, True
            if node.right is None:
                return node.left, True
            # Case 3: two children - copy inorder successor's key AND data,
            # then delete the old successor node from the right subtree.
            successor = self._min_node(node.right)
            node.key = successor.key
            node.data = successor.data
            node.right, _ = self._delete_node(node.right, successor.key)

        # Rebalance only when automatic balancing is enabled.
        if self.auto_balance and node is not None:
            node, _ = self.rebalance(node)
        return node, removed

    # ------------------------------------------------------------------
    # Traversals (return lists; lists are used only for output/history/queue)
    # ------------------------------------------------------------------

    def preorder(self):
        """Return keys in preorder (root, left, right) using recursion."""
        result = []
        self._preorder(self.root, result)
        return result

    def _preorder(self, node, result):
        """Recursive helper for preorder traversal."""
        if node is None:
            return
        # Visit root first, then left subtree, then right subtree.
        result.append(node.key)
        self._preorder(node.left, result)
        self._preorder(node.right, result)

    def inorder(self):
        """Return keys in inorder (left, root, right) using recursion."""
        result = []
        self._inorder(self.root, result)
        return result

    def _inorder(self, node, result):
        """Recursive helper for inorder traversal."""
        if node is None:
            return
        # Visit left subtree, then root, then right subtree.
        self._inorder(node.left, result)
        result.append(node.key)
        self._inorder(node.right, result)

    def postorder(self):
        """Return keys in postorder (left, right, root) using recursion."""
        result = []
        self._postorder(self.root, result)
        return result

    def _postorder(self, node, result):
        """Recursive helper for postorder traversal."""
        if node is None:
            return
        # Visit left subtree, then right subtree, then root.
        self._postorder(node.left, result)
        self._postorder(node.right, result)
        result.append(node.key)

    def level_order(self):
        """Return keys in level order (breadth-first) using a FIFO queue.

        Uses collections.deque as a queue; lists are only for output.
        """
        result = []
        if self.root is None:
            return result
        # Queue holds nodes to visit, in FIFO order.
        queue = deque([self.root])
        while queue:
            node = queue.popleft()
            result.append(node.key)
            # Enqueue children left-to-right so the next level is in order.
            if node.left is not None:
                queue.append(node.left)
            if node.right is not None:
                queue.append(node.right)
        return result

    # ------------------------------------------------------------------
    # Reports
    # ------------------------------------------------------------------

    def min_node(self, node=None):
        """Return the node with the minimum key by following left links.

        If node is None, starts from the root. Returns None for an empty tree.
        """
        current = self.root if node is None else node
        if current is None:
            return None
        # Keep moving left until there is no left child.
        while current.left is not None:
            current = current.left
        return current

    def _min_node(self, node):
        """Internal helper: minimum node in a non-empty subtree."""
        current = node
        while current.left is not None:
            current = current.left
        return current

    def max_node(self, node=None):
        """Return the node with the maximum key by following right links.

        If node is None, starts from the root. Returns None for an empty tree.
        """
        current = self.root if node is None else node
        if current is None:
            return None
        # Keep moving right until there is no right child.
        while current.right is not None:
            current = current.right
        return current

    def height(self, node="__root__"):
        """Return the height of a node/subtree.

        Height is measured in edges: a leaf has height 0, an empty tree is -1.
        If called with no argument, returns the height of the whole tree.
        """
        # Default argument means "measure the whole tree from the root".
        if node == "__root__":
            return self._node_height(self.root)
        return self._node_height(node)

    def tree_height(self):
        """Return the height of the whole tree (leaf = 0, empty = -1)."""
        return self._node_height(self.root)

    def _node_height(self, node):
        """Return height of a node (leaf = 0, empty/missing = -1)."""
        if node is None:
            return -1
        left_h = self._node_height(node.left)
        right_h = self._node_height(node.right)
        return 1 + (left_h if left_h >= right_h else right_h)

    def root_balance_factor(self):
        """Return the root balance factor: left height minus right height.

        Uses the height definition where leaf = 0 and empty = -1.
        Returns 0 for an empty tree.
        """
        if self.root is None:
            return 0
        left_h = self._node_height(self.root.left)
        right_h = self._node_height(self.root.right)
        return left_h - right_h

    def node_balance_factor(self, node):
        """Return balance factor for any node: left height minus right height."""
        if node is None:
            return 0
        return self._node_height(node.left) - self._node_height(node.right)

    # ------------------------------------------------------------------
    # AVL rotations and rebalancing
    # ------------------------------------------------------------------

    def rotate_left(self, z):
        """Perform a left rotation around z.

        Used when the right side is heavy (RR case).
        Returns the new root of this subtree.
        """
        # y becomes the new subtree root; z moves down to the left.
        y = z.right
        t2 = y.left
        y.left = z
        z.right = t2
        return y

    def rotate_right(self, z):
        """Perform a right rotation around z.

        Used when the left side is heavy (LL case).
        Returns the new root of this subtree.
        """
        # y becomes the new subtree root; z moves down to the right.
        y = z.left
        t3 = y.right
        y.right = z
        z.left = t3
        return y

    def rebalance(self, node):
        """Rebalance a node if its balance factor is outside [-1, 1].

        Handles LL, RR, LR, and RL cases. Returns (new_node, rotations)
        where rotations is a list describing the rotation(s) applied.
        """
        rotations = []
        if node is None:
            return None, rotations

        bf = self.node_balance_factor(node)

        # Left-heavy cases (BF > 1).
        if bf > 1:
            if self.node_balance_factor(node.left) < 0:
                # LR case: rotate left at left child, then rotate right at node.
                node.left = self.rotate_left(node.left)
                node = self.rotate_right(node)
                rotations.append("rotate_left@left_child")
                rotations.append("rotate_right@node")
            else:
                # LL case: single right rotation at node.
                node = self.rotate_right(node)
                rotations.append("rotate_right@node")

        # Right-heavy cases (BF < -1).
        elif bf < -1:
            if self.node_balance_factor(node.right) > 0:
                # RL case: rotate right at right child, then rotate left at node.
                node.right = self.rotate_right(node.right)
                node = self.rotate_left(node)
                rotations.append("rotate_right@right_child")
                rotations.append("rotate_left@node")
            else:
                # RR case: single left rotation at node.
                node = self.rotate_left(node)
                rotations.append("rotate_left@node")

        return node, rotations

    def rebalance_tree(self):
        """Rebalance the whole tree from the root (used by the AVL button).

        Returns a dict with before/after info for display.
        """
        before_inorder = self.inorder()
        before_bf = self.root_balance_factor()
        before_height = self.tree_height()
        self.root, rotations = self.rebalance(self.root)
        after_inorder = self.inorder()
        after_bf = self.root_balance_factor()
        after_height = self.tree_height()
        return {
            "before_inorder": before_inorder,
            "after_inorder": after_inorder,
            "before_bf": before_bf,
            "after_bf": after_bf,
            "before_height": before_height,
            "after_height": after_height,
            "rotations": rotations,
            "inorder_unchanged": before_inorder == after_inorder,
        }

    def snapshot(self):
        """Return a simple snapshot of the tree for display/comparison."""
        return {
            "preorder": self.preorder(),
            "inorder": self.inorder(),
            "postorder": self.postorder(),
            "level_order": self.level_order(),
            "height": self.tree_height(),
            "root_bf": self.root_balance_factor(),
            "root_key": self.root.key if self.root else None,
        }

    def find_node(self, key):
        """Return the Node with the given key, or None if missing.

        This is a convenience lookup (separate from search() which returns a path).
        """
        result = self.search(key)
        return result["node"]
