# game.py
# Generic Tic-Tac-Toe-style game logic with variable board size.

EMPTY = " "


class GameState:
    

    def __init__(self, size=4):
        self.size = size
        self.board = self._create_board()
        self.move_history = []  # list of (row, col, symbol)

    def _create_board(self):
        return [[EMPTY for _ in range(self.size)] for _ in range(self.size)]

    def reset(self, size=None):
        if size is not None:
            self.size = size
        self.board = self._create_board()
        self.move_history = []

    def available_moves(self):
        moves = []
        for r in range(self.size):
            for c in range(self.size):
                if self.board[r][c] == EMPTY:
                    moves.append((r, c))
        return moves

    def make_move(self, row, col, symbol):
        """
        Place symbol at (row, col) if empty. Returns True if success.
        """
        if self.board[row][col] == EMPTY:
            self.board[row][col] = symbol
            self.move_history.append((row, col, symbol))
            return True
        return False

    def undo_last_move(self):
        """
        Undo the last move. Returns True if something was undone.
        """
        if not self.move_history:
            return False
        r, c, _ = self.move_history.pop()
        self.board[r][c] = EMPTY
        return True

    def is_full(self):
        for row in self.board:
            if EMPTY in row:
                return False
        return True

    def get_lines_with_coords(self):
        """
        Return a list of (line_cells, coords)
        where:
          - line_cells is a list of cell values
          - coords is a list of (row, col) pairs
        """
        lines = []

        # rows
        for r in range(self.size):
            line = []
            coords = []
            for c in range(self.size):
                line.append(self.board[r][c])
                coords.append((r, c))
            lines.append((line, coords))

        # columns
        for c in range(self.size):
            line = []
            coords = []
            for r in range(self.size):
                line.append(self.board[r][c])
                coords.append((r, c))
            lines.append((line, coords))

        # main diagonal
        line = []
        coords = []
        for i in range(self.size):
            line.append(self.board[i][i])
            coords.append((i, i))
        lines.append((line, coords))

        # anti-diagonal
        line = []
        coords = []
        for i in range(self.size):
            line.append(self.board[i][self.size - 1 - i])
            coords.append((i, self.size - 1 - i))
        lines.append((line, coords))

        return lines

    def check_winner_with_line(self):
        """
        Return (winner_symbol, winning_coords) or (None, None)
        Winner is any line with same non-empty symbol across entire row/col/diag.
        """
        lines = self.get_lines_with_coords()
        for line, coords in lines:
            if line[0] != EMPTY and all(cell == line[0] for cell in line):
                return line[0], coords
        return None, None

    def is_terminal(self):
        winner, _ = self.check_winner_with_line()
        if winner is not None:
            return True
        if self.is_full():
            return True
        return False
