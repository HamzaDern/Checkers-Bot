"""
PlayingTheGame.gui_tk
---------------------
Simple Tkinter GUI for the Checkers Bot.
- White (human) plays by clicking the start square, then a highlighted target.
- Legal targets are shown: green = simple move, red = capture (mandatory).
- After the human move, the bot plays automatically using ChooseMove().
Run:
    python -m PlayingTheGame.gui_tk
"""

import tkinter as tk
from tkinter import messagebox

from GameBoard.GameBoard import (
    CreateInitialState, GetAllMoves, ApplyMove, GoalTest
)
from SearchToolBox.SearchToolBox import ChooseMove, Evaluate

# ---- Config knobs (search limits and strategy) ----
P = 6
T = 2
STRATEGY = "ALPHABETA"  # or "MINIMAX"
ORDER_MOVES = True

# ---- Board drawing constants ----
CELL = 70
MARGIN = 20
BOARD_PIX = CELL * 8
LIGHT_COLOR = "#f0d9b5"
DARK_COLOR  = "#b58863"
WHITE_PIECE = "#ffffff"
BLACK_PIECE = "#000000"
KING_RING   = "#ffcc00"
HILITE_START = "cyan"
HILITE_STEP  = "#1FAA59"   # green ring = simple move
HILITE_JUMP  = "#E21717"   # red ring   = capture


class CheckersGUI:
    """Minimal GUI controller for rendering the board and handling click-to-move input."""
    def __init__(self, root: tk.Tk):
        """
        Build widgets, initialize the game state, and bind mouse events.
        Args:
            root: the Tk root window.
        """
        self.root = root
        root.title("Checkers (GUI) — White = Human, Black = Bot")

        # Canvas for the board
        self.canvas = tk.Canvas(root, width=BOARD_PIX + 2*MARGIN,
                                height=BOARD_PIX + 2*MARGIN, bg="white")
        self.canvas.pack()

        # Status bar
        self.status = tk.Label(root, text="", anchor="w", justify="left")
        self.status.pack(fill="x")

        # Reset button
        self.reset_btn = tk.Button(root, text="Reset Game", command=self.reset_game)
        self.reset_btn.pack(pady=6)

        # Game state
        self.state = CreateInitialState()
        self.pending_start = None     # (row, col) after first click
        self.legal_targets = []       # list of (row, col, is_capture) for that start

        self.draw_board()
        self.update_status()

        # Mouse input
        self.canvas.bind("<Button-1>", self.on_click)

    # ---------- Drawing / UI ----------
    def draw_board(self):
        """Redraw the full board: squares, pieces, selected start, and legal targets."""
        self.canvas.delete("all")

        # Dark/light squares
        for r in range(8):
            for c in range(8):
                x0 = MARGIN + c*CELL
                y0 = MARGIN + r*CELL
                x1, y1 = x0 + CELL, y0 + CELL
                color = DARK_COLOR if (r + c) % 2 == 1 else LIGHT_COLOR
                self.canvas.create_rectangle(x0, y0, x1, y1,
                                             fill=color, outline="black")

        # Pieces
        b = self.state["Board"]
        for r in range(8):
            for c in range(8):
                v = b[r][c]
                if v in ("w", "W", "b", "B"):
                    self._draw_piece(r, c, v)

        # Selected start (cyan box)
        if self.pending_start is not None:
            r, c = self.pending_start
            x0 = MARGIN + c*CELL
            y0 = MARGIN + r*CELL
            x1, y1 = x0 + CELL, y0 + CELL
            self.canvas.create_rectangle(x0, y0, x1, y1,
                                         outline=HILITE_START, width=4)

        # Legal targets (rings)
        for (tr, tc, is_cap) in self.legal_targets:
            cx = MARGIN + tc*CELL + CELL/2
            cy = MARGIN + tr*CELL + CELL/2
            rad = CELL/2 - 8
            color = HILITE_JUMP if is_cap else HILITE_STEP
            self.canvas.create_oval(cx-rad, cy-rad, cx+rad, cy+rad,
                                    outline=color, width=4)

    def _draw_piece(self, r: int, c: int, code: str):
        """Draw a single piece (circle) and a gold ring if it is a king."""
        x0 = MARGIN + c*CELL + 8
        y0 = MARGIN + r*CELL + 8
        x1 = x0 + CELL - 16
        y1 = y0 + CELL - 16
        fill = WHITE_PIECE if code.lower() == "w" else BLACK_PIECE
        self.canvas.create_oval(x0, y0, x1, y1, fill=fill, outline="black", width=2)
        if code.isupper():  # King piece
            self.canvas.create_oval(x0+8, y0+8, x1-8, y1-8,
                                    outline=KING_RING, width=4)

    def board_coords_from_xy(self, x: int, y: int):
        """
        Convert canvas pixel coordinates to (row, col) on the 8×8 board.
        Returns None if outside the board area.
        """
        if not (MARGIN <= x < MARGIN + BOARD_PIX and MARGIN <= y < MARGIN + BOARD_PIX):
            return None
        col = (x - MARGIN) // CELL
        row = (y - MARGIN) // CELL
        return int(row), int(col)

    def update_status(self, extra: str = ""):
        """
        Update the status bar with turn, move number, and evaluation.
        Args:
            extra: optional suffix message.
        """
        e = Evaluate(self.state)
        self.status.config(
            text=f"Turn: {self.state['Turn']} | Move: {self.state['MoveNumber']} "
                 f"| Eval(for {self.state['Turn']}): {e:.2f}{extra}"
        )

    # ---------- Move helpers ----------
    def compute_legal_targets(self, start_rc):
        """
        Compute legal first-hop targets for the selected start square.
        - Returns a list of (target_row, target_col, is_capture).
        - If any capture exists from that start, only capture targets are returned.
        """
        moves = GetAllMoves(self.state)
        if not moves:
            return []

        sr, sc = start_rc
        # Full legal paths that start at (sr, sc)
        paths = [mv for mv in moves if mv and mv[0] == (sr, sc)]
        if not paths:
            return []

        targets, any_capture, seen = [], False, set()
        for mv in paths:
            if len(mv) < 2:
                continue
            fr, fc = mv[0]
            tr, tc = mv[1]
            is_cap = (abs(tr - fr) == 2 and abs(tc - fc) == 2)
            if is_cap:
                any_capture = True
            if (tr, tc) not in seen:
                seen.add((tr, tc))
                targets.append((tr, tc, is_cap))

        # Mandatory capture rule: keep only capture targets when available
        if any_capture:
            targets = [t for t in targets if t[2]]
        return targets

    # ---------- Game flow ----------
    def reset_game(self):
        """Reset the game to the initial state and clear selection/highlights."""
        self.state = CreateInitialState()
        self.pending_start = None
        self.legal_targets = []
        self.draw_board()
        self.update_status(" | Game reset.")

    def on_click(self, event):
        """
        Handle a mouse click:
        - First click selects the start square and shows legal targets.
        - Second click selects a highlighted target and applies the human move.
        Then the bot replies.
        """
        if GoalTest(self.state):
            messagebox.showinfo("Game Over", "The game has already finished.")
            return

        sq = self.board_coords_from_xy(event.x, event.y)
        if sq is None:
            return

        # Only White (human) clicks
        if self.state["Turn"] != "W":
            messagebox.showinfo("Wait", "It's the bot's turn.")
            return

        # First click: choose start
        if self.pending_start is None:
            self.pending_start = sq
            self.legal_targets = self.compute_legal_targets(self.pending_start)
            if not self.legal_targets:
                self.update_status(" | No legal moves from that square.")
            else:
                captures_exist = any(flag for (_, _, flag) in self.legal_targets)
                if captures_exist:
                    self.update_status(" | Red rings = capture (mandatory).")
                else:
                    self.update_status(" | Green rings = simple moves.")
            self.draw_board()
            return

        # Second click: choose target
        start = self.pending_start
        target = sq
        self.pending_start = None

        allowed = [(r, c) for (r, c, _) in self.legal_targets]
        self.legal_targets = []
        if target not in allowed:
            self.draw_board()
            self.update_status(" | Illegal (start→target). Pick a highlighted ring.")
            return

        # Map (start→target) to a full legal path; prefer longest chain (multi-jumps)
        moves = GetAllMoves(self.state)
        candidates = [mv for mv in moves if len(mv) >= 2 and mv[0] == start and mv[1] == target]
        if not candidates:
            self.draw_board()
            self.update_status(" | Unexpected: no matching full path. Try again.")
            return
        full = max(candidates, key=len)

        # Apply human move
        self.state = ApplyMove(self.state, full)
        self.draw_board()
        self.update_status(f" | You moved {full}")

        if GoalTest(self.state):
            messagebox.showinfo("Game Over", "Black cannot move. White wins!")
            return

        # Bot reply after a tiny delay (keeps UI responsive)
        self.root.after(50, self.bot_move)

    def bot_move(self):
        """
        Compute and apply the bot's move using ChooseMove().
        Updates status with basic analytics. Ends the game if terminal.
        """
        if GoalTest(self.state):
            return

        best_move, best_val, metrics = ChooseMove(
            self.state, STRATEGY, DepthLimit=P, TimeLimitSeconds=T, OrderMoves=ORDER_MOVES
        )
        if best_move is None:
            messagebox.showinfo("Game Over", "Black has no legal moves. White wins!")
            return

        self.state = ApplyMove(self.state, best_move)
        msg = (f" | Bot: {best_move}  Score={best_val:.2f}  "
               f"Nodes={metrics.NodesExpanded}  "
               f"Pruned={getattr(metrics,'PrunedBranches',0)}  "
               f"Time={getattr(metrics,'ElapsedTime',0.0):.2f}s")
        self.draw_board()
        self.update_status(msg)

        if GoalTest(self.state):
            messagebox.showinfo("Game Over", "White has no legal moves. Black wins!")
            return


def main():
    """Tkinter entrypoint: create the window and start the event loop."""
    root = tk.Tk()
    app = CheckersGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
