"""PySide6 GUI for Lantern Lines.

This module contains only the interface code. Game rules live in game_logic.py
and tree operations live in bst.py.
"""

import sys

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QGraphicsEllipseItem,
    QGraphicsLineItem,
    QGraphicsScene,
    QGraphicsTextItem,
    QGraphicsView,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from game_logic import LanternGame, MAX_MOVES


# Board layout: square number -> (row, col) for a 3x3 grid numbered 1-9.
SQUARE_POSITIONS = {
    1: (0, 0),
    2: (0, 1),
    3: (0, 2),
    4: (1, 0),
    5: (1, 1),
    6: (1, 2),
    7: (2, 0),
    8: (2, 1),
    9: (2, 2),
}


class TreeCanvas(QGraphicsView):
    """A clickable tree view that draws the BST and reports node clicks."""

    def __init__(self, on_node_click, parent=None):
        """Create the tree canvas and store the click callback."""
        super().__init__(parent)
        self.on_node_click = on_node_click
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setMinimumHeight(300)
        self.setStyleSheet("background: white; border: 1px solid #999;")
        # Map node key -> canvas center position for click detection.
        self.node_positions = {}

    def mousePressEvent(self, event):
        """Select a node when the user clicks near a node circle."""
        pos = self.mapToScene(event.pos())
        for key, (cx, cy, node) in self.node_positions.items():
            dx = pos.x() - cx
            dy = pos.y() - cy
            if dx * dx + dy * dy <= 24 * 24:
                self.on_node_click(node)
                return
        super().mousePressEvent(event)

    def draw_tree(self, game, highlight_path):
        """Draw the current BST with locked/path highlighting."""
        self.scene.clear()
        self.node_positions = {}
        if game is None or game.tree.root is None:
            text = self.scene.addText("(empty tree)")
            text.setDefaultTextColor(QColor("#777"))
            text.setPos(10, 10)
            self.scene.setSceneRect(0, 0, 400, 100)
            return

        # Collect logical positions (x=index in inorder, y=depth).
        positions = {}
        self._layout_tree(game.tree.root, depth=0, x_counter=[0], positions=positions)
        if not positions:
            return

        xs = [p[0] for p in positions.values()]
        min_x = min(xs)
        max_x = max(xs)
        span = max(max_x - min_x, 1)
        max_depth = max(p[1] for p in positions.values())

        left_margin = 50
        top_margin = 35
        level_gap = 75
        usable_width = max(120 * (len(positions)), 500)
        width = left_margin * 2 + usable_width
        height = top_margin * 2 + max(level_gap * max_depth, 60) + 40

        def to_canvas(px, depth):
            """Convert logical tree position to canvas coordinates."""
            if span == 0:
                cx = width / 2
            else:
                cx = left_margin + (px - min_x) * usable_width / span
            cy = top_margin + depth * level_gap
            return cx, cy

        # Draw edges first so nodes appear on top.
        self._draw_edges(game.tree.root, positions, to_canvas)

        locked = game.locked_key
        for key, (px, depth, node) in positions.items():
            cx, cy = to_canvas(px, depth)
            self.node_positions[key] = (cx, cy, node)

            fill = QColor("#d9ead3")  # normal
            outline = QColor("#333333")
            if key in highlight_path:
                fill = QColor("#cfe2f3")  # search path
                outline = QColor("#1155cc")
            if locked is not None and key == locked:
                fill = QColor("#f4cccc")  # locked
                outline = QColor("#cc0000")
            if locked is not None and key == locked and key in highlight_path:
                fill = QColor("#f6b26b")  # locked + in path

            r = 24
            circle = QGraphicsEllipseItem(cx - r, cy - r, r * 2, r * 2)
            circle.setBrush(QBrush(fill))
            circle.setPen(QPen(outline, 2))
            self.scene.addItem(circle)

            key_text = QGraphicsTextItem(str(key))
            key_text.setFont(QFont("Arial", 10, QFont.Bold))
            key_text.setPos(cx - 12, cy - 18)
            self.scene.addItem(key_text)

            sq_text = QGraphicsTextItem(f"sq:{node.data}")
            sq_text.setFont(QFont("Arial", 8))
            sq_text.setPos(cx - 14, cy - 2)
            self.scene.addItem(sq_text)

        legend = QGraphicsTextItem(
            "Legend: blue = search path   red = locked (3rd in postorder)   orange = locked + in path   label = ID / square"
        )
        legend.setFont(QFont("Arial", 8))
        legend.setDefaultTextColor(QColor("#555555"))
        legend.setPos(5, height - 28)
        self.scene.addItem(legend)

        self.scene.setSceneRect(0, 0, width, height)

    def _layout_tree(self, node, depth, x_counter, positions):
        """Assign logical positions using inorder x-order and depth for y."""
        if node is None:
            return
        self._layout_tree(node.left, depth + 1, x_counter, positions)
        x = x_counter[0]
        x_counter[0] += 1
        positions[node.key] = (x, depth, node)
        self._layout_tree(node.right, depth + 1, x_counter, positions)

    def _draw_edges(self, node, positions, to_canvas):
        """Draw lines between each parent and its children."""
        if node is None or node.key not in positions:
            return
        px, depth, _ = positions[node.key]
        cx, cy = to_canvas(px, depth)
        for child in (node.left, node.right):
            if child is not None and child.key in positions:
                cpx, cdepth, _ = positions[child.key]
                ccx, ccy = to_canvas(cpx, cdepth)
                line = QGraphicsLineItem(cx, cy + 22, ccx, ccy - 22)
                line.setPen(QPen(QColor("#666666"), 2))
                self.scene.addItem(line)
                self._draw_edges(child, positions, to_canvas)


class LanternLinesWindow(QMainWindow):
    """Main window for the Lantern Lines PySide6 app."""

    def __init__(self):
        """Create the main window and show the start screen."""
        super().__init__()
        self.setWindowTitle("Lantern Lines - CS213 Group 9")
        self.resize(1320, 820)
        self.game = None
        self.selected_key = None
        self.highlight_path = []
        self.last_action_text = "No moves yet."
        self._end_shown = False
        self.show_start_screen()

    # ------------------------------------------------------------------
    # Screen helpers
    # ------------------------------------------------------------------

    def set_screen(self, widget):
        """Replace the central widget with a new screen."""
        self.setCentralWidget(widget)

    def show_start_screen(self):
        """Show the start screen with instructions and name entry."""
        self.game = None
        self.selected_key = None
        self.highlight_path = []
        self.last_action_text = "No moves yet."
        self._end_shown = False

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 24, 30, 24)
        layout.setSpacing(12)

        title = QLabel("Lantern Lines")
        title.setFont(QFont("Arial", 30, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("CS213 Final Lab - Group 9 | A BST-controlled puzzle game")
        subtitle.setFont(QFont("Arial", 13))
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)

        intro = QLabel(
            "<b>Goal:</b> Light lanterns on a 3x3 board. Win by making a row, column, or diagonal of 3 lit squares. "
            "You lose after 4 moves if no line is made.<br><br>"
            "<b>How the BST controls the game (important):</b><br>"
            "1. <b>Delete + Insert rule:</b> When you light a lantern, its ID is <i>deleted from the BST</i> but its square stays lit on the board. "
            "After the <b>first move only</b>, lantern <b>47 (square 3)</b> is inserted into the BST.<br>"
            "2. <b>Postorder lock rule:</b> Before each turn, the game computes the BST's <i>postorder</i>. "
            "The <b>3rd lantern in that postorder is LOCKED</b>. A locked lantern stays in the tree, but you cannot light it (no turn is used). "
            "If the tree has fewer than 3 nodes, nothing is locked.<br>"
            "3. <b>Lantern Key (one-time power-up):</b> Once per game, you may use the key to light the currently locked lantern.<br><br>"
            "<b>Controls during the game:</b><br>"
            "- Type a lantern ID and click <b>Light lantern</b> (uses a turn).<br>"
            "- Click <b>Search (free)</b> to see the BST search path. This does <b>not</b> use a turn.<br>"
            "- Click a node in the tree drawing to select that ID.<br>"
            "- Use <b>Lantern Key</b> to light the locked lantern once.<br>"
            "- <b>Rebalance (AVL)</b> and <b>AVL demo</b> show AVL rotations (AVL auto-balancing is OFF during normal play)."
        )
        intro.setWordWrap(True)
        intro.setFont(QFont("Arial", 11))
        intro.setStyleSheet("background: #f7f7f7; padding: 14px; border: 1px solid #ccc; border-radius: 6px;")
        layout.addWidget(intro)

        form = QHBoxLayout()
        form.addStretch()
        name_label = QLabel("Player name (required):")
        name_label.setFont(QFont("Arial", 12))
        form.addWidget(name_label)
        self.name_entry = QLineEdit()
        self.name_entry.setPlaceholderText("Enter your name")
        self.name_entry.setFixedWidth(260)
        self.name_entry.setFont(QFont("Arial", 12))
        self.name_entry.returnPressed.connect(self.start_game)
        form.addWidget(self.name_entry)
        form.addStretch()
        layout.addLayout(form)

        self.start_error = QLabel("")
        self.start_error.setStyleSheet("color: #b00020;")
        self.start_error.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.start_error)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        start_btn = QPushButton("Start Game")
        start_btn.setFont(QFont("Arial", 13, QFont.Bold))
        start_btn.setFixedWidth(180)
        start_btn.clicked.connect(self.start_game)
        btn_row.addWidget(start_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        layout.addStretch()
        self.set_screen(page)
        self.name_entry.setFocus()

    def start_game(self):
        """Validate the name and open the game screen."""
        name = self.name_entry.text().strip()
        if not name:
            self.start_error.setText("Please enter a non-blank player name to start.")
            return
        self.game = LanternGame(name)
        self.selected_key = None
        self.highlight_path = []
        self.last_action_text = (
            "Game started. The starting BST was built in the required insertion order.\n"
            "Before each turn the 3rd postorder node is locked. Pick an available lantern ID to light."
        )
        self.show_game_screen()

    def show_game_screen(self):
        """Build and show the main game screen."""
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(10, 8, 10, 8)
        outer.setSpacing(6)

        # Status bar.
        status_box = QGroupBox("Current game status")
        status_row = QHBoxLayout(status_box)
        self.name_label = QLabel()
        self.turn_label = QLabel()
        self.score_label = QLabel()
        self.key_label = QLabel()
        self.lock_label = QLabel()
        for lbl in (self.name_label, self.turn_label, self.score_label, self.key_label, self.lock_label):
            lbl.setFont(QFont("Arial", 11))
            status_row.addWidget(lbl)
        status_row.addStretch()
        outer.addWidget(status_box)

        # Main content.
        content = QHBoxLayout()
        content.setSpacing(10)
        outer.addLayout(content, 1)

        # Left column.
        left = QVBoxLayout()
        left_widget = QWidget()
        left_widget.setLayout(left)
        left_widget.setMaximumWidth(430)
        content.addWidget(left_widget)

        how_box = QGroupBox("How to use this screen (read this)")
        how_layout = QVBoxLayout(how_box)
        how = QLabel(
            "1) Look at the <b>Locked lantern</b> above (red node in the tree).\n"
            "2) Click an <b>available lantern</b> (green node, or a button in the Available list).\n"
            "3) <b>Search selected (free)</b> shows the BST path and uses no turn.\n"
            "4) <b>Light selected</b> uses a turn: it deletes that ID from the BST but keeps its square lit.\n"
            "5) After move 1, lantern 47 (square 3) is inserted automatically.\n"
            "6) <b>Lantern Key</b> lights the locked lantern once per game (button enables only when usable).\n"
            "Goal: make 3 lit squares in a row/column/diagonal before 4 moves are used."
        )
        how.setWordWrap(True)
        how.setFont(QFont("Arial", 9))
        how_layout.addWidget(how)
        left.addWidget(how_box)

        board_box = QGroupBox("3x3 Board (square numbers 1-9)")
        board_layout = QGridLayout(board_box)
        board_layout.setSpacing(6)
        self.square_labels = {}
        for square, (row, col) in SQUARE_POSITIONS.items():
            lbl = QLabel(str(square))
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setFixedSize(86, 86)
            lbl.setFont(QFont("Arial", 20, QFont.Bold))
            lbl.setFrameStyle(QFrame.Panel | QFrame.Raised)
            lbl.setLineWidth(2)
            board_layout.addWidget(lbl, row, col)
            self.square_labels[square] = lbl
        board_hint = QLabel("Yellow = lit square. Gray = not lit yet. A lit square stays lit even after its lantern is deleted from the BST.")
        board_hint.setWordWrap(True)
        board_hint.setFont(QFont("Arial", 9))
        board_layout.addWidget(board_hint, 3, 0, 1, 3)
        left.addWidget(board_box)

        controls_box = QGroupBox("Actions (click only)")
        controls_layout = QVBoxLayout(controls_box)

        selected_row = QHBoxLayout()
        selected_row.addWidget(QLabel("Selected lantern:"))
        self.selected_label = QLabel("None")
        self.selected_label.setFont(QFont("Arial", 11, QFont.Bold))
        self.selected_label.setStyleSheet("color: #0b5394;")
        selected_row.addWidget(self.selected_label)
        selected_row.addStretch()
        controls_layout.addLayout(selected_row)

        hint = QLabel("Click a lantern node in the tree (or a button below) to select it. Only valid actions are enabled.")
        hint.setWordWrap(True)
        hint.setFont(QFont("Arial", 9))
        controls_layout.addWidget(hint)

        self.available_box = QGroupBox("Available lanterns (click to select)")
        self.available_layout = QGridLayout(self.available_box)
        controls_layout.addWidget(self.available_box)

        btn_row1 = QHBoxLayout()
        self.light_btn = QPushButton("Light selected (uses turn)")
        self.light_btn.clicked.connect(self.on_light)
        self.light_btn.setToolTip("Lights the selected lantern. Enabled only when the selected lantern is available and not locked.")
        self.search_btn = QPushButton("Search selected (free)")
        self.search_btn.clicked.connect(self.on_search)
        self.search_btn.setToolTip("Shows the BST search path for the selected lantern. Free action.")
        btn_row1.addWidget(self.light_btn)
        btn_row1.addWidget(self.search_btn)
        controls_layout.addLayout(btn_row1)

        btn_row2 = QHBoxLayout()
        self.key_btn = QPushButton("Use Lantern Key (once)")
        self.key_btn.clicked.connect(self.on_use_key)
        self.key_btn.setToolTip("Uses your one-time key to light the currently locked lantern. Enabled only when available.")
        self.replay_btn = QPushButton("Replay / Reset")
        self.replay_btn.clicked.connect(self.on_replay)
        self.replay_btn.setToolTip("Rebuilds the starting BST in the original order and resets all progress.")
        btn_row2.addWidget(self.key_btn)
        btn_row2.addWidget(self.replay_btn)
        controls_layout.addLayout(btn_row2)
        left.addWidget(controls_box)

        report_box = QGroupBox("Tree report (live)")
        report_layout = QVBoxLayout(report_box)
        self.report_label = QLabel()
        self.report_label.setFont(QFont("Consolas", 10))
        self.report_label.setWordWrap(True)
        report_layout.addWidget(self.report_label)
        left.addWidget(report_box)

        avl_box = QGroupBox("AVL panel (demo / rebalance)")
        avl_layout = QVBoxLayout(avl_box)
        avl_info = QLabel("Normal play uses a plain BST (auto-balance OFF). Use these buttons to demonstrate AVL rotations.")
        avl_info.setWordWrap(True)
        avl_info.setFont(QFont("Arial", 9))
        avl_layout.addWidget(avl_info)
        avl_btns = QHBoxLayout()
        avl_demo_btn = QPushButton("AVL demo (load page-4 case)")
        avl_demo_btn.clicked.connect(self.on_avl_demo)
        avl_rebalance_btn = QPushButton("Rebalance (AVL)")
        avl_rebalance_btn.clicked.connect(self.on_rebalance)
        avl_btns.addWidget(avl_demo_btn)
        avl_btns.addWidget(avl_rebalance_btn)
        avl_layout.addLayout(avl_btns)
        self.avl_label = QLabel("")
        self.avl_label.setWordWrap(True)
        self.avl_label.setFont(QFont("Consolas", 9))
        avl_layout.addWidget(self.avl_label)
        left.addWidget(avl_box)
        left.addStretch()

        # Right column.
        right = QVBoxLayout()
        right_widget = QWidget()
        right_widget.setLayout(right)
        content.addWidget(right_widget, 1)

        tree_box = QGroupBox("BST view (click a node to select its ID)")
        tree_layout = QVBoxLayout(tree_box)
        self.tree_view = TreeCanvas(self.on_node_clicked)
        tree_layout.addWidget(self.tree_view)
        right.addWidget(tree_box, 2)

        trav_box = QGroupBox("Traversals (live) — lock is the 3rd item in postorder")
        trav_layout = QVBoxLayout(trav_box)
        self.traversal_label = QLabel()
        self.traversal_label.setFont(QFont("Consolas", 10))
        self.traversal_label.setWordWrap(True)
        trav_layout.addWidget(self.traversal_label)
        right.addWidget(trav_box)

        action_box = QGroupBox("What just happened (action explanation)")
        action_layout = QVBoxLayout(action_box)
        self.action_label = QLabel()
        self.action_label.setFont(QFont("Consolas", 9))
        self.action_label.setWordWrap(True)
        action_layout.addWidget(self.action_label)
        right.addWidget(action_box)

        msg_box = QGroupBox("Message / next step")
        msg_layout = QVBoxLayout(msg_box)
        self.message_label = QLabel()
        self.message_label.setFont(QFont("Arial", 11))
        self.message_label.setWordWrap(True)
        self.message_label.setStyleSheet("color: #0b5394;")
        msg_layout.addWidget(self.message_label)
        right.addWidget(msg_box)

        self.set_screen(page)
        self.refresh_ui()

    # ------------------------------------------------------------------
    # UI refresh
    # ------------------------------------------------------------------

    def refresh_ui(self):
        """Refresh all visible game information."""
        if self.game is None:
            return
        state = self.game.get_state()

        self.name_label.setText(f"<b>Player:</b> {state['player_name']}")
        turn_number = state["moves_made"] if state["game_over"] else min(state["moves_made"] + 1, MAX_MOVES)
        self.turn_label.setText(f"<b>Turn:</b> {turn_number} of {MAX_MOVES}  (moves used: {state['moves_made']})")
        self.score_label.setText(f"<b>Score:</b> {state['score']}")
        key_text = "AVAILABLE" if state["key_available"] else "USED"
        key_color = "#38761d" if state["key_available"] else "#999999"
        self.key_label.setText(f"<b>Lantern Key:</b> <span style='color:{key_color}'>{key_text}</span>")
        locked = state["locked_key"]
        lock_text = str(locked) if locked is not None else "None (fewer than 3 nodes)"
        self.lock_label.setText(f"<b>Locked lantern (postorder #3):</b> <span style='color:#cc0000'>{lock_text}</span>")

        # Board.
        for square, lbl in self.square_labels.items():
            if square in state["lit_squares"]:
                lbl.setStyleSheet("background: #ffd966; color: #333; border: 2px solid #b45f06;")
            else:
                lbl.setStyleSheet("background: #f3f3f3; color: #333; border: 2px solid #888;")

        # Traversals.
        post = state["postorder"]
        post_parts = []
        for k in post:
            if locked is not None and k == locked:
                post_parts.append(f"[{k} LOCKED]")
            else:
                post_parts.append(str(k))
        post_line = ", ".join(post_parts) if post_parts else "(empty)"
        self.traversal_label.setText(
            f"Preorder:    {self._fmt_list(state['preorder'])}\n"
            f"Inorder:     {self._fmt_list(state['inorder'])}\n"
            f"Postorder:   {post_line}\n"
            f"Level order: {self._fmt_list(state['level_order'])}\n"
            f"Locked (3rd in postorder): {locked if locked is not None else 'None'}"
        )

        # Report.
        self.report_label.setText(
            f"Min key: {state['min']}\n"
            f"Max key: {state['max']}\n"
            f"Height:  {state['height']}  (leaf = 0, empty = -1)\n"
            f"Root BF: {state['root_bf']}  (left height - right height)"
        )

        self.action_label.setText(self.last_action_text)
        self.message_label.setText(state["message"])

        # Sync selected lantern and clickable action controls.
        self._sync_selection_and_actions(state)
        self.tree_view.draw_tree(self.game, self.highlight_path)

        if state["game_over"]:
            self.show_end_summary()

    def _fmt_list(self, values):
        """Format a list of keys for display."""
        if not values:
            return "(empty)"
        return ", ".join(str(v) for v in values)

    def _sync_selection_and_actions(self, state):
        """Update selection label, available-lantern buttons, and action enablement."""
        locked = state["locked_key"]
        available_keys = state["inorder"]  # keys currently in the BST
        game_over = state["game_over"]

        # Clear old available-lantern buttons.
        while self.available_layout.count():
            item = self.available_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        # Build clickable lantern buttons (only real actions are clickable).
        for index, key in enumerate(available_keys):
            node = self.game.tree.find_node(key)
            square = node.data if node else "?"
            is_locked = (locked is not None and key == locked)
            btn = QPushButton(f"{key} (sq {square})")
            btn.setFont(QFont("Arial", 9))
            if is_locked:
                btn.setToolTip("Locked (3rd in postorder). Cannot light unless you use Lantern Key.")
                btn.setStyleSheet("background: #f4cccc; color: #666; border: 1px solid #cc0000;")
                # Locked lanterns are not selectable as normal light targets.
                btn.setEnabled(False)
            else:
                btn.setToolTip(f"Select lantern {key} (square {square}).")
                btn.setStyleSheet("background: #d9ead3; border: 1px solid #6aa84f;")
                btn.clicked.connect(lambda checked=False, k=key: self.select_lantern(k))
            if self.selected_key == key:
                # Highlight selected.
                current = btn.styleSheet()
                btn.setStyleSheet(current + "font-weight: bold; border: 2px solid #0b5394;")
            self.available_layout.addWidget(btn, index // 3, index % 3)

        if not available_keys:
            none_lbl = QLabel("(no lanterns in tree)")
            self.available_layout.addWidget(none_lbl, 0, 0)

        # Keep selection valid.
        if self.selected_key is not None and self.selected_key not in available_keys:
            self.selected_key = None

        # Selection label.
        if self.selected_key is None:
            self.selected_label.setText("None (click a lantern)")
        else:
            node = self.game.tree.find_node(self.selected_key)
            sq = node.data if node else "?"
            self.selected_label.setText(f"ID {self.selected_key} (square {sq})")

        # Enable/disable action buttons based on valid actions.
        can_light = (
            (not game_over)
            and self.selected_key is not None
            and self.selected_key in available_keys
            and not (locked is not None and self.selected_key == locked)
        )
        can_search = self.selected_key is not None and self.selected_key in available_keys
        can_use_key = (not game_over) and state["key_available"] and (locked is not None) and (locked in available_keys)

        self.light_btn.setEnabled(can_light)
        self.search_btn.setEnabled(can_search)
        self.key_btn.setEnabled(can_use_key)
        self.replay_btn.setEnabled(True)

        # Make key button text explicit about target.
        if can_use_key:
            self.key_btn.setText(f"Use Lantern Key on locked {locked} (once)")
        elif state["key_available"]:
            self.key_btn.setText("Use Lantern Key (once)")
        else:
            self.key_btn.setText("Lantern Key used")

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def on_node_clicked(self, node):
        """Handle a click on a tree node by selecting it (or showing why it is locked)."""
        if self.game is None:
            return
        state = self.game.get_state()
        locked = state["locked_key"]
        if locked is not None and node.key == locked:
            # Locked node is not a normal selectable target; guide the player to the key.
            self.selected_key = None
            if state["key_available"] and not state["game_over"]:
                self.message_label.setText(
                    f"Lantern {node.key} is LOCKED (3rd in postorder). Use the 'Lantern Key' button to light it once."
                )
            else:
                self.message_label.setText(
                    f"Lantern {node.key} is LOCKED (3rd in postorder). It cannot be lit now."
                )
            # Still show search path for clarity.
            result = self.game.search_lantern(node.key)
            self.highlight_path = result.get("path", [])
            self.last_action_text = (
                f"Locked node clicked (info only, no turn used)\n"
                f"ID: {node.key} (square {node.data})\n"
                f"Search path: {result.get('path', [])}\n"
                f"Status: LOCKED (3rd in postorder)."
            )
            self.refresh_ui()
            return

        self.selected_key = node.key
        self.message_label.setText(
            f"Selected lantern {node.key} (square {node.data}). Use 'Light selected' or 'Search selected'."
        )
        self.refresh_ui()

    def select_lantern(self, key):
        """Select a lantern by key (used by clickable lantern buttons)."""
        self.selected_key = key
        if self.game is not None:
            node = self.game.tree.find_node(key)
            if node is not None:
                self.message_label.setText(
                    f"Selected lantern {key} (square {node.data}). Use 'Light selected' or 'Search selected'."
                )
        self.refresh_ui()

    def on_light(self):
        """Handle the Light selected button."""
        if self.game is None or self.selected_key is None:
            return
        result = self.game.light_lantern(self.selected_key)
        self._apply_action_result(result)
        # Clear selection if the lantern was removed.
        if result.get("ok") and self.game.tree.find_node(self.selected_key) is None:
            self.selected_key = None
        self.refresh_ui()

    def on_search(self):
        """Handle the Search selected button (free action)."""
        if self.game is None or self.selected_key is None:
            return
        result = self.game.search_lantern(self.selected_key)
        self.highlight_path = result.get("path", [])
        if result.get("ok"):
            found_text = "FOUND" if result.get("found") else "NOT FOUND (ended at an empty link)"
            self.last_action_text = (
                f"Search (FREE, no turn used)\n"
                f"ID searched: {result.get('key')}\n"
                f"Path visited: {result.get('path')}\n"
                f"Result: {found_text}"
            )
        else:
            self.last_action_text = f"Search rejected: {result.get('message')}"
        self.refresh_ui()

    def on_use_key(self):
        """Handle the Lantern Key button."""
        if self.game is None:
            return
        # Always target the currently locked lantern (only valid key action).
        result = self.game.use_lantern_key(None)
        self._apply_action_result(result)
        if result.get("ok"):
            self.selected_key = None
        self.refresh_ui()

    def on_replay(self):
        """Reset the game and keep the player name."""
        if self.game is None:
            self.show_start_screen()
            return
        name = self.game.player_name
        self.game.replay(name)
        self.selected_key = None
        self.highlight_path = []
        self._end_shown = False
        self.last_action_text = "Game reset. Starting tree rebuilt in original insertion order. All progress reset."
        self.avl_label.setText("")
        self.refresh_ui()

    def on_rebalance(self):
        """Rebalance the current BST and show AVL details."""
        if self.game is None:
            return
        info = self.game.rebalance_tree()
        rotations = info.get("rotations", [])
        rot_text = ", ".join(rotations) if rotations else "none (already balanced)"
        self.last_action_text = (
            "AVL Rebalance (applied to the current tree)\n"
            f"Before: root={info['before']['root_key']}, BF={info['before_bf']}, height={info['before_height']}\n"
            f"        inorder={info['before_inorder']}\n"
            f"After:  root={info['after']['root_key']}, BF={info['after_bf']}, height={info['after_height']}\n"
            f"        inorder={info['after_inorder']}\n"
            f"Rotation(s): {rot_text}\n"
            f"Inorder unchanged: {info['inorder_unchanged']}"
        )
        self.avl_label.setText(f"Rotation(s): {rot_text} | Inorder unchanged: {info['inorder_unchanged']}")
        self.highlight_path = []
        self.refresh_ui()

    def on_avl_demo(self):
        """Load the page-4 AVL demo case."""
        if self.game is None:
            return
        demo = self.game.load_avl_demo()
        before = demo["before"]
        self.last_action_text = (
            "AVL demo loaded (fresh starting tree, then: insert 47, delete 25, delete 30)\n"
            f"Before rebalance: root={before['root_key']}, BF={before['root_bf']} (Right-Left case), height={before['height']}\n"
            f"Inorder:   {before['inorder']}\n"
            f"Postorder: {before['postorder']}\n"
            "Expected RL fix: rotate right at 50, then rotate left at 40.\n"
            "After rebalance you should see: root 45 and inorder 35,40,45,47,50,60 (unchanged).\n"
            "Now click 'Rebalance (AVL)'."
        )
        self.avl_label.setText("Demo loaded: root BF -2 (Right-Left). Click 'Rebalance (AVL)' to apply the RL fix.")
        self.highlight_path = []
        self._end_shown = False
        self.refresh_ui()

    # ------------------------------------------------------------------
    # Result handling / end screen
    # ------------------------------------------------------------------

    def _apply_action_result(self, result):
        """Update explanation text from a game action result."""
        if result is None:
            return
        self.highlight_path = result.get("path", [])
        if result.get("action") == "light" and result.get("ok"):
            inserted = result.get("inserted_id")
            if inserted is not None:
                inserted_text = f"{inserted} (square {result.get('inserted_square')})"
            else:
                inserted_text = "none (insert happens only after the first move)"
            key_note = " [Lantern Key used]" if result.get("used_key") else ""
            self.last_action_text = (
                f"Move accepted{key_note}\n"
                f"Lantern lit: {result.get('key')}  -> lights square {result.get('square')}\n"
                f"Search path: {result.get('path')}\n"
                f"Deleted from BST: {result.get('deleted_id')} (its square stays lit)\n"
                f"Inserted into BST: {inserted_text}\n"
                f"New postorder: {result.get('new_postorder')}\n"
                f"New lock (3rd in postorder): {result.get('new_lock')}"
            )
        elif not result.get("ok"):
            path = result.get("path", [])
            path_text = f"\nSearch path: {path}" if path else ""
            self.last_action_text = (
                f"Action rejected (NO turn used, NO score change)\n"
                f"Reason: {result.get('message')}{path_text}"
            )

    def show_end_summary(self):
        """Show an end-of-game summary dialog once."""
        if self.game is None or self._end_shown:
            return
        self._end_shown = True
        state = self.game.get_state()
        outcome = "WIN" if state["won"] else "LOSS"
        line_text = f"\nWinning line: {state['winning_line']}" if state.get("winning_line") else ""
        summary = (
            f"Result: {outcome}\n"
            f"Player: {state['player_name']}\n"
            f"Score: {state['score']}\n"
            f"Lit squares: {state['lit_squares']}\n"
            f"Moves made: {state['moves_made']}{line_text}"
        )

        box = QMessageBox(self)
        box.setWindowTitle("Game Over - Summary")
        box.setIcon(QMessageBox.Information if state["won"] else QMessageBox.Warning)
        box.setText(f"You {'won' if state['won'] else 'lost'}!")
        box.setInformativeText(summary)
        replay_btn = box.addButton("Replay", QMessageBox.AcceptRole)
        box.addButton("Close", QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() == replay_btn:
            self._end_shown = False
            self.on_replay()


def run_app():
    """Create the Qt application and show the main window."""
    app = QApplication.instance() or QApplication(sys.argv)
    window = LanternLinesWindow()
    window.show()
    app.exec()
