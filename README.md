# 🧠♟️ Checkers-Bot  
**Project 2 — AI Game Agent (Checkers)**
---

## 🎯 Project Overview
This project implements a **Checkers bot** that plays against a **live human**.  
The bot uses classic search to pick moves within a **time limit (T)** and **depth limit (P)**:
- **S (Strategy):** Minimax, Alpha–Beta Pruning, Alpha–Beta + Move Ordering  
- **T (Seconds):** 1–3 seconds  
- **P (Plies):** 5–9 plies

The bot tracks and reports analytics:
- Nodes expanded, leaves evaluated  
- Pruned branches (Alpha–Beta)  
- Whether move ordering was applied  
- Per-move elapsed time (seconds)  
- Final cumulative summary + CSV export

A **simple Tkinter GUI** is included for the extra-credit portion.

---

## 🧩 Project Structure (required 4 packages)

```
checkers_bot/
├─ GameBoard/
│  ├─ __init__.py
│  └─ GameBoard.py          
├─ SearchToolBox/
│  ├─ __init__.py
│  └─ SearchToolBox.py      
├─ PlayingTheGame/
│  ├─ __init__.py
│  ├─ __main__.py           
│  └─ gui_tk.py             
└─ OtherStuff/
   ├─ __init__.py
   └─ Analytics.py          
```

---

## ▶️ How to Run (CLI)

```
python -m PlayingTheGame
```

White (you) plays first. Input:
- `StartingMoveLocation(X)` / `StartingMoveLocation(Y)`  
- `TargetingMoveLocation(X)` / `TargetingMoveLocation(Y)`

Captures are mandatory, multi-jumps auto-complete.

---

## 🖱️ How to Run (GUI)

```
python -m PlayingTheGame.gui_tk
```

Click:
- White piece → select start  
- Highlighted square → target  
- Green ring = move, Red ring = capture  
- Bot plays automatically  

---

## ⚙️ Configuration

Edit in `__main__.py` or `gui_tk.py`:

```python
P = 6                    # Depth 5–9
T = 2                    # Time 1–3 seconds
STRATEGY = "ALPHABETA"   # or "MINIMAX"
ORDER_MOVES = True       # ordering at root
```

---

## 🧠 Evaluation Function
Considers:
- Material (men, kings)
- Mobility (move count)
- Center control
- Advancement
- Back-row guard

---

## 📊 Analytics Output
Console and CSV include:
- NodesExpanded  
- LeavesEvaluated  
- DepthReached  
- PrunedBranches  
- OrderedAtRoot  
- ElapsedTime  

Snapshots are saved per move and a **final summary** is printed.

---

## ✅ Submission Checklist
1. PDF Report (with analytics + screenshots)  
2. Source Code (organized into 4 packages)  
3. Works with:
   - `python -m PlayingTheGame`
   - `python -m PlayingTheGame.gui_tk`

---

## ✔️ Status
✅ Core game logic  
✅ Minimax + Alpha–Beta + Ordering  
✅ Time control + Analytics  
✅ GUI with highlights  
✅ Ready for submission
