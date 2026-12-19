import re
from typing import Any, Dict, List, Optional, Set, Tuple

import textarena as ta
from textarena.envs.Kamea.renderer import BLACK, EMPTY, KAMEA_BOARD, WHITE, create_board_str

FILES = "abcdefg"
ORTHO_DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))
DIAG_DIRS = ((-1, -1), (-1, 1), (1, -1), (1, 1))
KNIGHT_OFFSETS = (
    (-2, -1), (-2, 1), (-1, -2), (-1, 2),
    (1, -2), (1, 2), (2, -1), (2, 1),
)
MOVE_PATTERN = re.compile(r"\[\s*([a-g][1-7])\s*(?:->|→|-|\s)?\s*([a-g][1-7])\s*\]", re.IGNORECASE)


def opp(side: int) -> int:
    return BLACK if side == WHITE else WHITE


def sq_to_coord(sq: int) -> str:
    return f"{FILES[sq % 7]}{7 - (sq // 7)}"


def coord_to_sq(label: str) -> Optional[int]:
    s = label.strip().lower()
    if len(s) != 2 or s[0] not in FILES or s[1] not in "1234567":
        return None
    return (7 - int(s[1])) * 7 + FILES.index(s[0])


def initial_board() -> List[int]:
    board = [EMPTY] * 49
    for c in range(7):
        board[c] = BLACK       # rank 7 (row 0)
        board[42 + c] = WHITE  # rank 1 (row 6)
    return board


def count_pieces(board: List[int], side: int) -> int:
    return sum(1 for v in board if v == side)


def last_stand_active(board: List[int], side: int) -> bool:
    return count_pieces(board, side) == 2 and count_pieces(board, opp(side)) > 2


def effective_color(board: List[int], sq: int, side: int) -> str:
    if last_stand_active(board, side):
        return "p"
    return KAMEA_BOARD[sq]


def legal_moves(board: List[int], side: int) -> List[Tuple[int, int, bool]]:
    moves: List[Tuple[int, int, bool]] = []
    enemy = opp(side)
    for sq, occ in enumerate(board):
        if occ != side:
            continue
        r, c = divmod(sq, 7)
        color = effective_color(board, sq, side)
        if color == "y":
            for dr, dc in KNIGHT_OFFSETS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < 7 and 0 <= nc < 7:
                    to = nr * 7 + nc
                    if board[to] != side:
                        moves.append((sq, to, board[to] == enemy))
        else:
            dirs = (
                ORTHO_DIRS if color == "r"
                else DIAG_DIRS if color == "b"
                else ORTHO_DIRS + DIAG_DIRS
            )
            for dr, dc in dirs:
                for dist in (1, 2, 3):
                    nr, nc = r + dr * dist, c + dc * dist
                    if not (0 <= nr < 7 and 0 <= nc < 7):
                        break
                    to = nr * 7 + nc
                    if board[to] == side:
                        break
                    moves.append((sq, to, board[to] == enemy))
                    if board[to] == enemy:
                        break
    return moves


def apply_move(board: List[int], frm: int, to: int) -> List[int]:
    nxt = board.copy()
    nxt[to] = nxt[frm]
    nxt[frm] = EMPTY
    return nxt


def back_row_colors(board: List[int], side: int) -> Set[str]:
    row = 0 if side == WHITE else 6
    colors: Set[str] = set()
    for c in range(7):
        sq = row * 7 + c
        if board[sq] == side and KAMEA_BOARD[sq] in ("r", "b", "y"):
            colors.add(KAMEA_BOARD[sq])
    return colors


def has_goal_formation(board: List[int], side: int) -> bool:
    return len(back_row_colors(board, side)) >= 2


def pos_key(board: List[int], turn: int) -> str:
    return f"{turn}:{''.join(str(x) for x in board)}"


def evaluate_terminal(
    board: List[int],
    turn: int,
    ply: int,
    rep_counts: Dict[str, int],
    max_turns: int = 120,
) -> Optional[Tuple[int, str]]:
    """Return (winner_side_or_0_for_draw, reason_key) or None if the game continues."""
    mover = opp(turn)

    # 1. Mover captured opponent down to <= 1 piece
    if count_pieces(board, turn) <= 1:
        return (mover, "capture")

    # 2. Defender (turn) held 2+ printed tile colors on mover's back row through mover's reply
    if has_goal_formation(board, turn):
        return (turn, "back_row_held")

    # 3. Defender has 0 legal moves -> stalemate win for mover
    replies = legal_moves(board, turn)
    if not replies:
        return (mover, "stalemate")

    # 4. Unstoppable back-row win: mover has 2+ colors on defender's back row and no legal reply breaks it
    if has_goal_formation(board, mover):
        can_survive = False
        for frm, to, _ in replies:
            after_reply = apply_move(board, frm, to)
            if count_pieces(after_reply, mover) <= 1 or not has_goal_formation(after_reply, mover):
                can_survive = True
                break
        if not can_survive:
            return (mover, "unstoppable_back_row")

    # 5. Repetition or turn-limit draw
    key = pos_key(board, turn)
    if rep_counts.get(key, 0) >= 3:
        return (0, "threefold_repetition")
    if ply >= max_turns:
        return (0, "move_limit_draw")
    return None


class KameaEnv(ta.Env):
    """TextArena two-player environment for Kamea (7x7 magic-square abstract strategy)."""

    def __init__(self, is_open: bool = True, max_turns: int = 120, show_legal_moves: bool = True):
        """
        Args:
            is_open: If True, broadcast the board state after every valid move.
            max_turns: Maximum number of plies before declaring a draw (default 120).
            show_legal_moves: If True, include the current player's legal moves beneath the board.
        """
        self.is_open = is_open
        self.max_turns = max_turns
        self.show_legal_moves = show_legal_moves

    def get_board_str(self) -> str:
        gs = self.state.game_state
        board = gs["board"]
        turn_side = gs["turn_side"]
        w_cnt = count_pieces(board, WHITE)
        b_cnt = count_pieces(board, BLACK)
        w_ls = " [LAST STAND: PRISMS]" if last_stand_active(board, WHITE) else ""
        b_ls = " [LAST STAND: PRISMS]" if last_stand_active(board, BLACK) else ""
        turn_label = "White (W)" if turn_side == WHITE else "Black (B)"
        lines = [
            create_board_str(board),
            f"Turn: {turn_label} | Ply: {gs['ply']}/{self.max_turns} | White: {w_cnt}{w_ls} | Black: {b_cnt}{b_ls}",
            f"Back-row colors — White on rank 7: {sorted(back_row_colors(board, WHITE))} | "
            f"Black on rank 1: {sorted(back_row_colors(board, BLACK))}",
        ]
        if self.show_legal_moves and not self.state.done:
            moves = [f"[{sq_to_coord(f)}-{sq_to_coord(t)}]" for f, t, _ in legal_moves(board, turn_side)]
            lines.append("Legal moves: " + " ".join(moves))
        return "\n".join(lines)

    def reset(self, num_players: int, seed: Optional[int] = None):
        self.state = ta.TwoPlayerState(num_players=num_players, seed=seed, max_turns=self.max_turns)
        board = initial_board()
        game_state = {
            "board": board,
            "turn_side": WHITE,
            "ply": 0,
            "rep_counts": {pos_key(board, WHITE): 1},
            "last_move": None,
        }
        self.state.reset(
            game_state=game_state,
            player_prompt_function=self._generate_player_prompt,
            role_mapping={0: "White", 1: "Black"},
        )
        self._augment_observations()

    def _generate_player_prompt(self, player_id: int, game_state: Dict[str, Any]) -> str:
        if player_id == 0:
            return self.m("player_prompt", "intro", color="White", piece="W", start_rank=1, goal_rank=7)
        return self.m("player_prompt", "intro", color="Black", piece="B", start_rank=7, goal_rank=1)

    def step(self, action: str) -> Tuple[bool, ta.Info]:
        self.state.add_observation(
            from_id=self.state.current_player_id,
            message=action,
            observation_type=ta.ObservationType.PLAYER_ACTION,
        )
        self._execute_player_move(action)
        if not self.state.made_invalid_move:
            self._check_winner()
        self._augment_observations()
        return self.state.step()

    def _execute_player_move(self, action: str):
        match = MOVE_PATTERN.search(action or "")
        if not match:
            self.state.set_invalid_move(reason=self.m("invalid_move", "wrong_format"))
            return

        frm = coord_to_sq(match.group(1))
        to = coord_to_sq(match.group(2))
        gs = self.state.game_state
        mover = WHITE if self.state.current_player_id == 0 else BLACK
        legal = legal_moves(gs["board"], mover)
        chosen = next((m for m in legal if m[0] == frm and m[1] == to), None)
        if chosen is None:
            move_str = f"[{match.group(1).lower()}-{match.group(2).lower()}]"
            self.state.set_invalid_move(reason=self.m("invalid_move", "illegal", move_str=move_str))
            return

        gs["board"] = apply_move(gs["board"], chosen[0], chosen[1])
        gs["ply"] += 1
        next_side = opp(mover)
        gs["turn_side"] = next_side
        move_str = f"[{sq_to_coord(chosen[0])}-{sq_to_coord(chosen[1])}]"
        gs["last_move"] = move_str
        key = pos_key(gs["board"], next_side)
        gs["rep_counts"][key] = gs["rep_counts"].get(key, 0) + 1

        role = "White" if mover == WHITE else "Black"
        capture_note = " (capture)" if chosen[2] else ""
        threat_note = ""
        if has_goal_formation(gs["board"], mover):
            threat_note = f" WARNING: {role} holds 2 colors on the enemy back row — break it this turn!"
        self.state.add_observation(
            message=self.m("game_action", "moved", role=role, move_str=move_str, capture_note=capture_note, threat_note=threat_note),
            observation_type=ta.ObservationType.GAME_ACTION_DESCRIPTION,
        )

    def _check_winner(self):
        gs = self.state.game_state
        term = evaluate_terminal(
            gs["board"],
            gs["turn_side"],
            gs["ply"],
            gs["rep_counts"],
            max_turns=self.max_turns,
        )
        if term is None:
            return
        winner_side, reason_key = term
        if winner_side == 0:
            self.state.set_draw(reason=self.m("outcome", reason_key, max_turns=self.max_turns))
        else:
            winner_pid = 0 if winner_side == WHITE else 1
            winner_role = "White" if winner_side == WHITE else "Black"
            self.state.set_winner(
                player_id=winner_pid,
                reason=self.m("outcome", reason_key, winner_role=winner_role),
            )

    def _augment_observations(self):
        if self.is_open and not self.state.done and not self.state.made_invalid_move:
            self.state.add_observation(
                message="\n" + self.get_board_str(),
                observation_type=ta.ObservationType.GAME_BOARD,
            )
