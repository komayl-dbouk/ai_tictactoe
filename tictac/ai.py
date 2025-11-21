# ai.py
import math
import random
from copy import deepcopy

from game import EMPTY, GameState  # only for type hints and EMPTY


# ---------- EVALUATION HELPERS ----------

def _winner_eval(gs: GameState, ai_symbol, human_symbol):
    winner, _ = gs.check_winner_with_line()
    if winner == ai_symbol:
        return 100000
    if winner == human_symbol:
        return -100000
    return 0


def eval_easy(gs: GameState, ai_symbol, human_symbol):
    """
    Very simple:
    - Big value if winner
    - Otherwise: piece count
    """
    base = _winner_eval(gs, ai_symbol, human_symbol)
    if base != 0:
        return base

    score = 0
    for r in range(gs.size):
        for c in range(gs.size):
            if gs.board[r][c] == ai_symbol:
                score += 1
            elif gs.board[r][c] == human_symbol:
                score -= 1
    return score


def _score_line(line, player, opponent):
    """
    Used for medium/hard: score a single line for player.
    """
    if opponent in line:
        return 0
    count = line.count(player)
    if count == len(line) - 1:   # N-1 in a row
        return 50
    if count == len(line) - 2:   # N-2 in a row
        return 10
    return 0


def eval_medium(gs: GameState, ai_symbol, human_symbol):
    base = _winner_eval(gs, ai_symbol, human_symbol)
    if base != 0:
        return base * 2

    score = 0
    lines = gs.get_lines_with_coords()
    for line, _coords in lines:
        score += _score_line(line, ai_symbol, human_symbol)
        score -= _score_line(line, human_symbol, ai_symbol)
    return score


def _line_winnable(line, player, opponent):
    return 0 if opponent in line else 1


def eval_hard(gs: GameState, ai_symbol, human_symbol):
    base = _winner_eval(gs, ai_symbol, human_symbol)
    if base != 0:
        return base * 3

    score = 0
    lines = gs.get_lines_with_coords()

    for line, coords in lines:
        score += 40 * _line_winnable(line, ai_symbol, human_symbol)
        score -= 40 * _line_winnable(line, human_symbol, ai_symbol)

        ai_count = line.count(ai_symbol)
        hu_count = line.count(human_symbol)

        if ai_count == len(line) - 1 and hu_count == 0:
            score += 120
        if ai_count == len(line) - 2 and hu_count == 0:
            score += 30

        if hu_count == len(line) - 1 and ai_count == 0:
            score -= 120
        if hu_count == len(line) - 2 and ai_count == 0:
            score -= 30

    # Mild preference for center cells
    center_indices = []
    if gs.size % 2 == 0:
        mid1 = gs.size // 2 - 1
        mid2 = gs.size // 2
        for r in (mid1, mid2):
            for c in (mid1, mid2):
                center_indices.append((r, c))
    else:
        mid = gs.size // 2
        center_indices.append((mid, mid))

    for r, c in center_indices:
        if gs.board[r][c] == ai_symbol:
            score += 5
        elif gs.board[r][c] == human_symbol:
            score -= 5

    return score


# ---------- MINIMAX WITH ALPHA-BETA ----------

def minimax(gs: GameState, depth, alpha, beta, maximizing, ai_symbol, human_symbol, eval_func):
    winner, _ = gs.check_winner_with_line()
    if winner == ai_symbol:
        return 1000000
    if winner == human_symbol:
        return -1000000
    if depth == 0 or gs.is_full():
        return eval_func(gs, ai_symbol, human_symbol)

    if maximizing:
        best = -math.inf
        for (r, c) in gs.available_moves():
            gs.board[r][c] = ai_symbol
            val = minimax(gs, depth - 1, alpha, beta, False, ai_symbol, human_symbol, eval_func)
            gs.board[r][c] = EMPTY
            best = max(best, val)
            alpha = max(alpha, val)
            if beta <= alpha:
                break
        return best
    else:
        best = math.inf
        for (r, c) in gs.available_moves():
            gs.board[r][c] = human_symbol
            val = minimax(gs, depth - 1, alpha, beta, True, ai_symbol, human_symbol, eval_func)
            gs.board[r][c] = EMPTY
            best = min(best, val)
            beta = min(beta, val)
            if beta <= alpha:
                break
        return best


# ---------- PERSONALITIES ----------

def _get_eval_and_depth(difficulty: str):
    if difficulty == "easy":
        return eval_easy, 2
    if difficulty == "medium":
        return eval_medium, 4
    return eval_hard, 6


def best_move(gs: GameState, difficulty: str, ai_symbol: str, human_symbol: str, personality: str = "predictive"):
    eval_func, depth = _get_eval_and_depth(difficulty)

    moves = gs.available_moves()
    if not moves:
        return None, None  # move, score

    scored_moves = []

    for (r, c) in moves:
        # simulate
        gs.board[r][c] = ai_symbol
        val = minimax(gs, depth - 1, -math.inf, math.inf, False, ai_symbol, human_symbol, eval_func)
        gs.board[r][c] = EMPTY
        scored_moves.append(((r, c), val))

    # ---- personality shaping ----
    if personality == "aggressive":
        # prefer higher scores very strongly
        scored_moves.sort(key=lambda x: x[1], reverse=True)
        best = scored_moves[0]
    elif personality == "defensive":
        # “simulate” opponent best response and pick move minimizing opponent
        scored_moves.sort(key=lambda x: x[1], reverse=True)
        best = scored_moves[0]
        # simple version; could be extended
    elif personality == "tricky":
        # pick among top 3 randomly
        scored_moves.sort(key=lambda x: x[1], reverse=True)
        top = scored_moves[:min(3, len(scored_moves))]
        best = random.choice(top)
    else:  # predictive / default
        scored_moves.sort(key=lambda x: x[1], reverse=True)
        best = scored_moves[0]

    return best[0], best[1]


def suggest_move_for_player(gs: GameState, difficulty: str, player_symbol: str, opponent_symbol: str):
    """
    Suggests a move for the human by treating the human as AI.
    """
    move, score = best_move(gs, difficulty, player_symbol, opponent_symbol, personality="predictive")
    return move, score
