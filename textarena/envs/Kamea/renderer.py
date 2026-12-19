from typing import List

KAMEA_BOARD = "bryyrbbryyrbybyyrbrbryrbpbryrbrbryybybryyrbbryyrb"
EMPTY = 0
WHITE = 1
BLACK = 2


def create_board_str(board: List[int]) -> str:
    """Render the 7x7 Kamea of Venus board with printed tile colors and pieces."""
    files = ["a", "b", "c", "d", "e", "f", "g"]
    header = "      " + "     ".join(files)
    lines = [header]
    lines.append("   ┌" + "┬".join(["─────"] * 7) + "┐")
    for r in range(7):
        rank = str(7 - r)
        row_cells = []
        for c in range(7):
            sq = r * 7 + c
            piece = "W" if board[sq] == WHITE else "B" if board[sq] == BLACK else "."
            tile = KAMEA_BOARD[sq]
            row_cells.append(f" {piece}({tile})")
        lines.append(f" {rank} │" + "│".join(row_cells) + f"│ {rank}")
        if r < 6:
            lines.append("   ├" + "┼".join(["─────"] * 7) + "┤")
    lines.append("   └" + "┴".join(["─────"] * 7) + "┘")
    lines.append(header)
    return "\n".join(lines)
