"""
GameBoard
----------
Handles the game representation for Checkers:
- Board setup and display
- Legal move generation (mandatory captures, multi-jumps)
- State transitions and goal test
"""

from copy import deepcopy

# --- Board and piece codes ---
BOARD_SIZE = 8
EMPTY, LIGHT = ".", " "
W_MAN, W_KING = "w", "W"
B_MAN, B_KING = "b", "B"


# ---------- Basic utilities ----------
def IsInside(r: int, c: int) -> bool:
    """Return True if (r, c) lies inside the board."""
    return 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE

def _is_dark(r: int, c: int) -> bool:
    """Return True if the square (r, c) is a playable dark square."""
    return (r + c) % 2 == 1

def _my_pieces(turn: str):
    """Return the set of pieces belonging to the current player."""
    return {W_MAN, W_KING} if turn == "W" else {B_MAN, B_KING}

def _opp_pieces(turn: str):
    """Return the set of opponent pieces."""
    return {B_MAN, B_KING} if turn == "W" else {W_MAN, W_KING}

def _is_king(piece: str) -> bool:
    """Return True if the given piece is a King."""
    return piece in (W_KING, B_KING)

def _man_dirs(turn: str):
    """Return forward diagonal directions for a normal man."""
    return [(-1, -1), (-1, 1)] if turn == "W" else [(1, -1), (1, 1)]

def _king_dirs():
    """Return all four diagonal directions for a King."""
    return [(-1, -1), (-1, 1), (1, -1), (1, 1)]


# ---------- Board setup and display ----------
def _empty_board():
    """Return an 8×8 board with empty playable squares and light filler squares."""
    return [[(EMPTY if _is_dark(r, c) else LIGHT) for c in range(BOARD_SIZE)]
            for r in range(BOARD_SIZE)]

def CreateInitialState():
    """Create and return the initial game state (White starts)."""
    b = _empty_board()
    for r in range(3):
        for c in range(BOARD_SIZE):
            if _is_dark(r, c):
                b[r][c] = B_MAN
    for r in range(BOARD_SIZE - 3, BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if _is_dark(r, c):
                b[r][c] = W_MAN
    return {"Board": b, "Turn": "W", "MoveNumber": 1}

def DisplayBoard(State):
    """Print the board state in a human-readable text format."""
    b = State["Board"]
    print("    " + " ".join(str(i) for i in range(1, BOARD_SIZE + 1)))
    for r in range(BOARD_SIZE):
        row = [str(r + 1).rjust(2), " "]
        for c in range(BOARD_SIZE):
            row.append(b[r][c])
            if c < BOARD_SIZE - 1:
                row.append(" ")
        print("".join(row))


# ---------- Move generation ----------
def _simple_moves_for(b, r, c, turn):
    """Return all legal non-capturing moves for the piece at (r, c)."""
    moves = []
    dirs = _king_dirs() if _is_king(b[r][c]) else _man_dirs(turn)
    for dr, dc in dirs:
        nr, nc = r + dr, c + dc
        if IsInside(nr, nc) and b[nr][nc] == EMPTY:
            moves.append([(r, c), (nr, nc)])
    return moves

def _capture_dfs(b, r, c, turn, out_paths):
    """
    Explore all capture chains starting from (r, c).
    Uses recursion to handle multi-jumps.
    Appends full move paths (list of coordinates) to out_paths.
    """
    piece = b[r][c]
    dirs = _king_dirs() if _is_king(piece) else _man_dirs(turn)
    found = False

    for dr, dc in dirs:
        mr, mc = r + dr, c + dc           # jumped piece position
        lr, lc = r + 2 * dr, c + 2 * dc   # landing position
        if not (IsInside(mr, mc) and IsInside(lr, lc)):
            continue
        if b[mr][mc] in _opp_pieces(turn) and b[lr][lc] == EMPTY:
            found = True
            t = deepcopy(b)
            # perform capture on a temp board
            t[lr][lc], t[r][c] = t[r][c], EMPTY
            t[mr][mc] = EMPTY
            # promote mid-chain if man reaches back rank
            if turn == "W" and lr == 0 and t[lr][lc] == W_MAN:
                t[lr][lc] = W_KING
            if turn == "B" and lr == BOARD_SIZE - 1 and t[lr][lc] == B_MAN:
                t[lr][lc] = B_KING
            tails = []
            _capture_dfs(t, lr, lc, turn, tails)
            if tails:
                for path in tails:
                    out_paths.append([(r, c)] + path[1:])
            else:
                out_paths.append([(r, c), (lr, lc)])
    return found

def _all_captures(b, turn):
    """Return a list of all possible capture sequences for the current player."""
    caps = []
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if b[r][c] in _my_pieces(turn):
                _capture_dfs(b, r, c, turn, caps)
    return caps

def _all_simple(b, turn):
    """Return all non-capturing moves (only used when no captures exist)."""
    moves = []
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if b[r][c] in _my_pieces(turn):
                moves.extend(_simple_moves_for(b, r, c, turn))
    return moves

def GetAllMoves(State):
    """
    Return all legal moves for the current state.
    Captures are mandatory — if any exist, non-capturing moves are excluded.
    """
    b, turn = State["Board"], State["Turn"]
    caps = _all_captures(b, turn)
    return caps if caps else _all_simple(b, turn)


# ---------- Move application and goal test ----------
def _promote(b, r, c, turn):
    """Promote a man that reaches the opposite end into a King."""
    if turn == "W" and r == 0 and b[r][c] == W_MAN:
        b[r][c] = W_KING
    if turn == "B" and r == BOARD_SIZE - 1 and b[r][c] == B_MAN:
        b[r][c] = B_KING

def ApplyMove(State, Move):
    """
    Apply a move path [(r0,c0), ... ,(rk,ck)] on a copy of the board.
    Handles captures, promotions, turn switch, and move counter.
    Returns a new updated state dictionary.
    """
    s = {
        "Board": deepcopy(State["Board"]),
        "Turn": State["Turn"],
        "MoveNumber": State["MoveNumber"] + 1,
    }
    b, turn = s["Board"], State["Turn"]

    r0, c0 = Move[0]
    piece = b[r0][c0]
    b[r0][c0] = EMPTY

    for i in range(1, len(Move)):
        r1, c1 = Move[i]
        # capture (skip over opponent)
        if abs(r1 - r0) == 2 and abs(c1 - c0) == 2:
            b[(r0 + r1) // 2][(c0 + c1) // 2] = EMPTY
        r0, c0 = r1, c1

    b[r0][c0] = piece
    _promote(b, r0, c0, turn)
    s["Turn"] = "B" if turn == "W" else "W"
    return s

def GoalTest(State) -> bool:
    """
    Return True if the side to move has lost:
    - no remaining pieces, or
    - no legal moves available.
    """
    turn, b = State["Turn"], State["Board"]
    has_piece = any(b[r][c] in _my_pieces(turn)
                    for r in range(BOARD_SIZE) for c in range(BOARD_SIZE))
    if not has_piece:
        return True
    return len(GetAllMoves(State)) == 0
