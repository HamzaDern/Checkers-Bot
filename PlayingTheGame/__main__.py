"""
PlayingTheGame — CLI entrypoint
--------------------------------
Human (White) vs. Bot (Black). The bot picks moves using Minimax or Alpha–Beta
(with optional move ordering) within time/depth limits. Per-move analytics are
printed, a CSV is exported, and text snapshots are saved for the report.
"""

from GameBoard.GameBoard import (
    CreateInitialState, DisplayBoard, GetAllMoves, ApplyMove, GoalTest
)
from SearchToolBox.SearchToolBox import ChooseMove, Evaluate
from OtherStuff.Analytics import (
    PrintAnalytics, PrintFinalSummary, ExportAnalyticsCSV, SaveBoardSnapshot
)

# --- Assignment knobs (edit as needed) ---
P = 6                    # Lookahead depth (allowed: 5–9)
T = 2                    # Time limit in seconds (allowed: 1–3)
STRATEGY = "ALPHABETA"   # "ALPHABETA" or "MINIMAX"
ORDER_MOVES = True       # Root move ordering for Alpha–Beta


def StartingMoveLocation():
    """
    Read 1-based (X,Y) coordinates of the starting square from the user.
    Returns:
        (r, c) tuple in 0-based indexing, or loops until valid.
    """
    while True:
        try:
            x = int(input("StartingMoveLocation(X) [1-8]: "))
            y = int(input("StartingMoveLocation(Y) [1-8]: "))
            r, c = x - 1, y - 1
            if 0 <= r < 8 and 0 <= c < 8:
                return (r, c)
            print("-> Invalid range. Use 1..8.")
        except ValueError:
            print("-> Integers only.")


def TargetingMoveLocation():
    """
    Read 1-based (X,Y) coordinates of the target square from the user.
    Returns:
        (r, c) tuple in 0-based indexing, or loops until valid.
    """
    while True:
        try:
            x = int(input("TargetingMoveLocation(X) [1-8]: "))
            y = int(input("TargetingMoveLocation(Y) [1-8]: "))
            r, c = x - 1, y - 1
            if 0 <= r < 8 and 0 <= c < 8:
                return (r, c)
            print("-> Invalid range. Use 1..8.")
        except ValueError:
            print("-> Integers only.")


def _pick_human_move(state):
    """
    Ask the user for a (start -> target) pair and map it to a legal full path.
    Captures are mandatory; if multiple paths share the same first hop,
    the longest chain is chosen (multi-jumps).
    Args:
        state (dict): current game state.
    Returns:
        list[(r,c)]: a full legal move path, or None if no legal moves exist.
    """
    moves = GetAllMoves(state)
    if not moves:
        return None

    while True:
        start = StartingMoveLocation()
        target = TargetingMoveLocation()

        # Match user's first hop to at least one legal path
        matches = [
            mv for mv in moves
            if len(mv) >= 2 and mv[0] == start and mv[1] == target
        ]
        if not matches:
            print("-> Illegal move. Try again.")
            continue

        chosen = max(matches, key=len)  # prefer multi-jumps if available
        print(f"Chosen full move path: {chosen}")
        return chosen


def Main():
    """
    Main gameplay loop:
      - Show board and evaluation
      - Human plays as White (text input)
      - Bot plays as Black via ChooseMove(S, T, P)
      - Save snapshots and export per-move analytics
      - Print a cumulative summary at the end
    """
    state = CreateInitialState()

    # Cumulative totals for the final summary
    totals = {
        "NodesExpanded": 0,
        "LeavesEvaluated": 0,
        "PrunedBranches": 0,
        "AvgTime": 0.0,
    }
    bot_turns = 0

    # Rows for CSV export (one per bot move)
    rows = []

    # Initial snapshot
    SaveBoardSnapshot(
        state,
        label="Initial Position",
        filepath="snapshot_move_000_initial.txt",
    )

    while True:
        print("\n==============================")
        DisplayBoard(state)
        print(f"Eval (for {state['Turn']}): {Evaluate(state):.2f}")
        print(f"Turn: {state['Turn']} | MoveNumber: {state['MoveNumber']}")

        # Terminal check: side to move has no pieces or no moves
        if GoalTest(state):
            loser = state["Turn"]
            winner = "B" if loser == "W" else "W"
            print(f"\nGame Over! {winner} wins.")
            break

        # --- Human (White) turn ---
        if state["Turn"] == "W":
            mv = _pick_human_move(state)
            if mv is None:
                print("Game Over: White has no legal moves. Winner: B")
                break
            state = ApplyMove(state, mv)
            SaveBoardSnapshot(
                state,
                label=f"After Human Move {state['MoveNumber']}",
                filepath=f"snapshot_move_{state['MoveNumber']:03d}_human.txt",
            )
            continue

        # --- Bot (Black) turn ---
        print(f"\n[Bot] {STRATEGY} thinking (T={T}s, P={P})...")
        best_move, best_val, metrics = ChooseMove(
            state, STRATEGY, DepthLimit=P, TimeLimitSeconds=T, OrderMoves=ORDER_MOVES
        )
        if best_move is None:
            print("Game Over: Black has no legal moves. Winner: W")
            break

        print(f"[Bot] Move: {best_move} | Score: {best_val:.2f}")
        PrintAnalytics("Bot", metrics)

        # Update cumulative totals
        totals["NodesExpanded"] += metrics.NodesExpanded
        totals["LeavesEvaluated"] += metrics.LeavesEvaluated
        totals["PrunedBranches"] += getattr(metrics, "PrunedBranches", 0)
        totals["AvgTime"] += getattr(metrics, "ElapsedTime", 0.0)
        bot_turns += 1

        # Append per-move row for CSV
        rows.append({
            "MoveNumber": state["MoveNumber"],
            "Strategy": STRATEGY,
            "Depth": P,
            "TimeSec": getattr(metrics, "ElapsedTime", 0.0),
            "NodesExpanded": metrics.NodesExpanded,
            "LeavesEvaluated": metrics.LeavesEvaluated,
            "PrunedBranches": getattr(metrics, "PrunedBranches", 0),
            "Ordered": getattr(metrics, "OrderedAtRoot", False),
            "EvalScore": round(best_val, 3),
            "ChosenMove": str(best_move),
        })

        # Apply bot move and snapshot
        state = ApplyMove(state, best_move)
        SaveBoardSnapshot(
            state,
            label=f"After Bot Move {state['MoveNumber']}",
            filepath=f"snapshot_move_{state['MoveNumber']:03d}_bot.txt",
        )

    # Final cumulative report
    if bot_turns > 0:
        totals["AvgTime"] /= bot_turns
    PrintFinalSummary(totals)
    if rows:
        ExportAnalyticsCSV(rows, filepath="analytics_per_move.csv")


if __name__ == "__main__":
    Main()
