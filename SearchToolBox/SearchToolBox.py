import time
from OtherStuff.Analytics import Metrics
from GameBoard.GameBoard import (
    GetAllMoves, ApplyMove, GoalTest, BOARD_SIZE,
    W_MAN, W_KING, B_MAN, B_KING
)

# ---------------- Heuristic evaluation ----------------

# Tunable feature weights
Weights = {
    "Material_Man": 1.0,
    "Material_King": 1.5,
    "Mobility": 0.10,
    "Center": 0.10,
    "BackRow": 0.10,
    "Advance": 0.03,
}

def _CountPieces(Board):
    """Return piece counts (wm, wk, bm, bk) on the board."""
    wm = wk = bm = bk = 0
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            v = Board[r][c]
            if v == W_MAN: wm += 1
            elif v == W_KING: wk += 1
            elif v == B_MAN: bm += 1
            elif v == B_KING: bk += 1
    return wm, wk, bm, bk

def _MaterialScore(Board, turn):
    """
    Material difference (men + kings*weight), from side-to-move's perspective.
    Positive is good for State['Turn'].
    """
    wm, wk, bm, bk = _CountPieces(Board)
    white_val = Weights["Material_Man"] * wm + Weights["Material_King"] * wk
    black_val = Weights["Material_Man"] * bm + Weights["Material_King"] * bk
    base = white_val - black_val
    return base if turn == "W" else -base

def _MobilityScore(State):
    """Moves(State) - Moves(OppositeState), scaled by weight."""
    my_moves = len(GetAllMoves(State))
    opp_state = {
        "Board": State["Board"],
        "Turn": "B" if State["Turn"] == "W" else "W",
        "MoveNumber": State["MoveNumber"],
    }
    opp_moves = len(GetAllMoves(opp_state))
    return Weights["Mobility"] * (my_moves - opp_moves)

def _CenterScore(Board, turn):
    """Bonus for controlling the central 4×4 region."""
    my, opp = 0, 0
    my_set  = {W_MAN, W_KING} if turn == "W" else {B_MAN, B_KING}
    opp_set = {B_MAN, B_KING} if turn == "W" else {W_MAN, W_KING}
    for r in range(2, 6):
        for c in range(2, 6):
            v = Board[r][c]
            if v in my_set: my += 1
            elif v in opp_set: opp += 1
    return Weights["Center"] * (my - opp)

def _BackRowScore(Board, turn):
    """Encourage keeping men on the home row (light defensive bonus)."""
    if turn == "W":
        my_row, opp_row, my_man, opp_man = 7, 0, W_MAN, B_MAN
    else:
        my_row, opp_row, my_man, opp_man = 0, 7, B_MAN, W_MAN
    my_cnt  = sum(1 for c in range(BOARD_SIZE) if Board[my_row][c]  == my_man)
    opp_cnt = sum(1 for c in range(BOARD_SIZE) if Board[opp_row][c] == opp_man)
    return Weights["BackRow"] * (my_cnt - opp_cnt)

def _AdvanceScore(Board, turn):
    """Reward men that are closer to promotion (advancing forward)."""
    my_adv = opp_adv = 0
    if turn == "W":
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                if Board[r][c] == W_MAN: my_adv += (7 - r)
                elif Board[r][c] == B_MAN: opp_adv += r
    else:
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                if Board[r][c] == B_MAN: my_adv += r
                elif Board[r][c] == W_MAN: opp_adv += (7 - r)
    return Weights["Advance"] * (my_adv - opp_adv)

def Evaluate(State):
    """
    Heuristic evaluation; higher is better for the side to move.
    Combines: material, mobility, center, back-row, and advancement.
    """
    b = State["Board"]; turn = State["Turn"]
    s = 0.0
    s += _MaterialScore(b, turn)
    s += _MobilityScore(State)
    s += _CenterScore(b, turn)
    s += _BackRowScore(b, turn)
    s += _AdvanceScore(b, turn)
    return float(s)


# ---------------- Minimax  ----------------

def MinimaxRoot(State, DepthLimit, DeadlineSeconds=None):
    """
    Root of depth-limited Negamax search (no alpha–beta).
    Args:
        State (dict): current game state
        DepthLimit (int): remaining plies
        DeadlineSeconds (float|None): time cap for the entire root call
    Returns:
        (best_move, best_value, Metrics)
    """
    metrics = Metrics()
    best_val, best_move = float("-inf"), None
    moves = GetAllMoves(State)
    if not moves:
        metrics.LeavesEvaluated += 1
        return None, Evaluate(State), metrics

    start = time.time()
    deadline = start + (DeadlineSeconds if DeadlineSeconds else 10**9)

    for mv in moves:
        if time.time() > deadline:
            break
        child = ApplyMove(State, mv)
        metrics.NodesExpanded += 1
        val = -_negamax(child, DepthLimit - 1, metrics, 1, deadline)
        if val > best_val:
            best_val, best_move = val, mv
    return best_move, best_val, metrics

def _negamax(State, depth, metrics: Metrics, ply, deadline):
    """
    Negamax recursion without pruning.
    Updates metrics for leaves and max depth reached.
    """
    # Terminal / depth / time
    if depth == 0 or GoalTest(State) or time.time() > deadline:
        metrics.LeavesEvaluated += 1
        if ply > metrics.DepthReached:
            metrics.DepthReached = ply
        return Evaluate(State)

    if ply > metrics.DepthReached:
        metrics.DepthReached = ply

    best = float("-inf")
    moves = GetAllMoves(State)
    if not moves:
        metrics.LeavesEvaluated += 1
        return Evaluate(State)

    for mv in moves:
        child = ApplyMove(State, mv)
        metrics.NodesExpanded += 1
        val = -_negamax(child, depth - 1, metrics, ply + 1, deadline)
        if val > best:
            best = val
    return best


# ------------- Alpha–Beta  ----------------

def _order_moves_root(State, moves):
    """
    Cheap root ordering: score each child with a 1-ply Evaluate()
    and sort descending to improve pruning.
    """
    scored = []
    for mv in moves:
        child = ApplyMove(State, mv)
        scored.append((Evaluate(child), mv))
    scored.sort(reverse=True, key=lambda x: x[0])
    return [mv for _, mv in scored]

def AlphaBetaRoot(State, DepthLimit, DeadlineSeconds, OrderMoves=False):
    """
    Root of Negamax with alpha–beta pruning.
    Args:
        State (dict): current game state
        DepthLimit (int): remaining plies
        DeadlineSeconds (float): time cap
        OrderMoves (bool): order children at root using 1-ply heuristic
    Returns:
        (best_move, best_value, Metrics)
    """
    metrics = Metrics()
    best_val, best_move = float("-inf"), None

    moves = GetAllMoves(State)
    if not moves:
        metrics.LeavesEvaluated += 1
        return None, Evaluate(State), metrics

    if OrderMoves:
        moves = _order_moves_root(State, moves)
        metrics.OrderedAtRoot = True
        metrics.OrderedChildren = len(moves)

    start = time.time()
    deadline = start + (DeadlineSeconds if DeadlineSeconds else 10**9)
    alpha, beta = float("-inf"), float("inf")

    for mv in moves:
        if time.time() > deadline:
            break
        child = ApplyMove(State, mv)
        metrics.NodesExpanded += 1
        val = -_alphabeta(child, DepthLimit - 1, -beta, -alpha, metrics, 1, deadline)
        if val > best_val:
            best_val = val
            best_move = mv
        if val > alpha:
            alpha = val
        if alpha >= beta:
            metrics.PrunedBranches += 1  # cutoff at root
            break

    return best_move, best_val, metrics

def _alphabeta(State, depth, alpha, beta, metrics: Metrics, ply, deadline):
    """
    Negamax recursion with alpha–beta pruning.
    Prunes when the current node cannot improve the parent's choice.
    """
    # Terminal / depth / time
    if depth == 0 or GoalTest(State) or time.time() > deadline:
        metrics.LeavesEvaluated += 1
        if ply > metrics.DepthReached:
            metrics.DepthReached = ply
        return Evaluate(State)

    if ply > metrics.DepthReached:
        metrics.DepthReached = ply

    best = float("-inf")
    moves = GetAllMoves(State)
    if not moves:
        metrics.LeavesEvaluated += 1
        return Evaluate(State)

    for mv in moves:
        child = ApplyMove(State, mv)
        metrics.NodesExpanded += 1
        val = -_alphabeta(child, depth - 1, -beta, -alpha, metrics, ply + 1, deadline)
        if val > best:
            best = val
        if val > alpha:
            alpha = val
        if alpha >= beta:
            metrics.PrunedBranches += 1
            break
    return best


# ---------------- Strategy selector & time control  ----------------

def ChooseMove(State, StrategyName, DepthLimit, TimeLimitSeconds, OrderMoves=False):
    """
    Choose a move using the requested strategy within a time limit.
    Args:
        State (dict): current game state
        StrategyName (str): "MINIMAX" or "ALPHABETA"
        DepthLimit (int): P (5–9)
        TimeLimitSeconds (float): T (1–3)
        OrderMoves (bool): use root ordering for alpha–beta
    Returns:
        (best_move, best_val, metrics)
    """
    start = time.time()

    if StrategyName.upper() == "MINIMAX":
        move, val, metrics = MinimaxRoot(State, DepthLimit, DeadlineSeconds=TimeLimitSeconds)
    else:
        move, val, metrics = AlphaBetaRoot(
            State, DepthLimit, DeadlineSeconds=TimeLimitSeconds, OrderMoves=OrderMoves
        )

    metrics.ElapsedTime = round(time.time() - start, 3)
    return move, val, metrics