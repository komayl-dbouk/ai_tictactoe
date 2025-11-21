# main.py
# Responsive AI Tic-Tac-Toe UI
# - Resizable window
# - Professional dark/light UI
# - Board always fully visible (auto-resize tiles, max 90px)
# - Game modes: PvAI, PvP, AIvAI
# - Difficulty + personality for AI
# - Player symbol, who starts
# - Move suggestion
# - Apply & Restart button
# - Countdown (20s per move) & Stopwatch timers
# - Low-time warning (red + beep)
# - Game analyzer window

import time
import customtkinter as ctk
from tkinter import messagebox

try:
    import winsound
    HAS_SOUND = True
except Exception:
    HAS_SOUND = False

from game import GameState, EMPTY
from ai import best_move, suggest_move_for_player


class TicTacToeApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Global CTk theme
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # Window
        self.title("AI Tic-Tac-Toe Platform")
        self.geometry("1280x760")
        self.resizable(True, True)
        self.configure(fg_color="#0d1117")

        # -------- Game / AI state --------
        self.gs = GameState(size=4)
        self.board_buttons = []
        self.board_outer = None  # container for resize events

        self.game_mode = "pvsai"       # pvsai, pvp, aivai
        self.difficulty = "medium"     # easy, medium, hard
        self.personality = "predictive"

        self.player_symbol = "O"
        self.ai_symbol = "X"
        self.starter = "player"
        self.current_turn = "player"
        self.board_size = 4

        # Suggestions
        self.suggestion_enabled = False
        self.suggested_cell = None

        # AI vs AI
        self.ai_vs_ai_speed = 500
        self.ai_vs_ai_running = False

        # Stats
        self.stats = {
            "player_wins": 0,
            "ai_wins": 0,
            "draws": 0,
            "games_played": 0,
            "total_ai_time": 0.0,
            "ai_moves_count": 0,
        }

        self.move_scores = []

        # Timers
        self.timer_mode = "off"  # off, countdown, stopwatch
        self.countdown_init = 20.0
        self.countdown_val = 0.0
        self.timer_running = False
        self.timer_tick_ms = 100
        self.active_timer = None  # "player", "ai", "p1", "p2"
        self.stopwatch_start = None
        self.time_p1_total = 0.0
        self.time_p2_total = 0.0
        self.last_beep_second = None

        # Will be set after labels are created
        self.time_normal_color = "#e5e7eb"
        self.time_alert_color = "#f97373"

        # -------- Build UI --------
        self._build_layout()
        self._apply_settings(initial=True)

    # ======================================================================
    #  LAYOUT
    # ======================================================================

    def _build_layout(self):
        left_scroll = ctk.CTkScrollableFrame(
            self, width=300, corner_radius=18, fg_color="#161b22"
            )
        left_scroll.pack(side="left", fill="y", padx=(18, 12), pady=18)
        self.left_panel = left_scroll
        # RIGHT panel (info)
        self.right_panel = ctk.CTkFrame(
            self, width=290, corner_radius=18, fg_color="#161b22"
        )
        self.right_panel.pack(side="right", fill="y", padx=(12, 18), pady=18)

        # CENTER panel (board area)
        self.center_panel = ctk.CTkFrame(self, fg_color="#0d1117")
        self.center_panel.pack(side="left", expand=True, fill="both")
        self.center_panel.grid_rowconfigure(0, weight=1)
        self.center_panel.grid_columnconfigure(0, weight=1)

        # BOTTOM status bar
        self.status_bar = ctk.CTkFrame(
            self, height=40, fg_color="#11151a", corner_radius=0
        )
        self.status_bar.pack(side="bottom", fill="x")

        self.status_label = ctk.CTkLabel(
            self.status_bar,
            text="Ready",
            font=("Inter", 15),
            text_color="#e5e7eb",
        )
        self.status_label.pack(side="left", padx=20)

        self.stats_label = ctk.CTkLabel(
            self.status_bar,
            text="Stats: 0W / 0L / 0D  |  Avg AI: 0.000s",
            font=("Inter", 14),
            text_color="#9ca3af",
        )
        self.stats_label.pack(side="right", padx=20)

        # Build sub-panels
        self._build_left_panel()
        self._build_right_panel()
        self._build_board()

    # ---------------- LEFT PANEL: SETTINGS ----------------
    def _build_left_panel(self):
        title = ctk.CTkLabel(
            self.left_panel, text="⚙️ Settings", font=("Montserrat SemiBold", 23)
        )
        title.pack(pady=(12, 8))

        # Theme
        self.theme_switch = ctk.CTkSwitch(
            self.left_panel,
            text="🌗 Light / Dark",
            command=self._toggle_theme,
        )
        self.theme_switch.pack(anchor="w", padx=20, pady=(0, 10))

        # Game mode
        lbl_mode = ctk.CTkLabel(self.left_panel, text="🎮 Game Mode", font=("Inter", 16))
        lbl_mode.pack(anchor="w", padx=20, pady=(4, 2))

        self.mode_var = ctk.StringVar(value="pvsai")
        for text, val in [
            ("👤 vs 🤖 (PvAI)", "pvsai"),
            ("👤 vs 👤 (PvP)", "pvp"),
            ("🤖 vs 🤖 (AIvAI)", "aivai"),
        ]:
            ctk.CTkRadioButton(
                self.left_panel,
                text=text,
                variable=self.mode_var,
                value=val,
                command=self._on_settings_changed,
            ).pack(anchor="w", padx=34)

        # Board size
        lbl_size = ctk.CTkLabel(self.left_panel, text="📐 Board Size", font=("Inter", 16))
        lbl_size.pack(anchor="w", padx=20, pady=(10, 2))

        self.size_var = ctk.StringVar(value="4")
        self.size_combo = ctk.CTkComboBox(
            self.left_panel,
            values=["3", "4", "5", "6"],
            variable=self.size_var,
            width=80,
            command=self._on_settings_changed,
        )
        self.size_combo.pack(anchor="w", padx=34)

        # Difficulty
        lbl_diff = ctk.CTkLabel(self.left_panel, text="🧠 Difficulty", font=("Inter", 16))
        lbl_diff.pack(anchor="w", padx=20, pady=(10, 2))

        self.diff_var = ctk.StringVar(value="medium")
        for txt, val in [("Easy", "easy"), ("Medium", "medium"), ("Hard", "hard")]:
            ctk.CTkRadioButton(
                self.left_panel,
                text=f"• {txt}",
                variable=self.diff_var,
                value=val,
                command=self._on_settings_changed,
            ).pack(anchor="w", padx=34)

        # Personality
        lbl_pers = ctk.CTkLabel(
            self.left_panel, text="🎭 Personality", font=("Inter", 16)
        )
        lbl_pers.pack(anchor="w", padx=20, pady=(10, 2))

        self.pers_var = ctk.StringVar(value="predictive")
        for txt, val in [
            ("Aggressive", "aggressive"),
            ("Defensive", "defensive"),
            ("Predictive", "predictive"),
            ("Tricky", "tricky"),
        ]:
            ctk.CTkRadioButton(
                self.left_panel,
                text=f"• {txt}",
                variable=self.pers_var,
                value=val,
                command=self._on_settings_changed,
            ).pack(anchor="w", padx=34)

        # Player symbol
        lbl_sym = ctk.CTkLabel(
            self.left_panel, text="🔤 Player Symbol", font=("Inter", 16)
        )
        lbl_sym.pack(anchor="w", padx=20, pady=(10, 2))

        self.sym_var = ctk.StringVar(value="O")
        ctk.CTkRadioButton(
            self.left_panel,
            text="❌ (X)",
            variable=self.sym_var,
            value="X",
            command=self._on_settings_changed,
        ).pack(anchor="w", padx=34)
        ctk.CTkRadioButton(
            self.left_panel,
            text="⭕ (O)",
            variable=self.sym_var,
            value="O",
            command=self._on_settings_changed,
        ).pack(anchor="w", padx=34)

        # Who starts
        lbl_start = ctk.CTkLabel(
            self.left_panel, text="🏁 Who Starts?", font=("Inter", 16)
        )
        lbl_start.pack(anchor="w", padx=20, pady=(10, 2))

        self.start_var = ctk.StringVar(value="player")
        ctk.CTkRadioButton(
            self.left_panel,
            text="Player First",
            variable=self.start_var,
            value="player",
            command=self._on_settings_changed,
        ).pack(anchor="w", padx=34)
        ctk.CTkRadioButton(
            self.left_panel,
            text="AI First",
            variable=self.start_var,
            value="ai",
            command=self._on_settings_changed,
        ).pack(anchor="w", padx=34)

        # Suggest move
        self.suggestion_switch = ctk.CTkSwitch(
            self.left_panel,
            text="💡 Suggest Move",
            command=self._toggle_suggestion,
        )
        self.suggestion_switch.pack(anchor="w", padx=20, pady=(10, 4))

        # Timer mode
        lbl_timer = ctk.CTkLabel(
            self.left_panel, text="⏱ Timer Mode", font=("Inter", 16)
        )
        lbl_timer.pack(anchor="w", padx=20, pady=(8, 2))

        self.timer_var = ctk.StringVar(value="off")
        for txt, val in [
            ("Off", "off"),
            ("Countdown (20s)", "countdown"),
            ("Stopwatch", "stopwatch"),
        ]:
            ctk.CTkRadioButton(
                self.left_panel,
                text=txt,
                variable=self.timer_var,
                value=val,
                command=self._on_settings_changed,
            ).pack(anchor="w", padx=34)

        # AI vs AI speed
        lbl_speed = ctk.CTkLabel(
            self.left_panel, text="⏩ AI vs AI Speed", font=("Inter", 16)
        )
        lbl_speed.pack(anchor="w", padx=20, pady=(8, 2))

        self.speed_slider = ctk.CTkSlider(
            self.left_panel, from_=100, to=1000, command=self._speed_changed
        )
        self.speed_slider.set(500)
        self.speed_slider.pack(anchor="w", padx=34, pady=(0, 12))

        # Manual button frame
        btn_frame = ctk.CTkFrame(self.left_panel, corner_radius=14, fg_color="#111827")
        btn_frame.pack(fill="x", padx=16, pady=(8, 10))

        ctk.CTkButton(
            btn_frame,
            text="🔄 Apply & Restart",
            command=lambda: self._apply_settings(initial=False),
        ).pack(fill="x", padx=8, pady=(8, 4))

        ctk.CTkButton(
            btn_frame, text="↩ Undo", command=self._undo
        ).pack(fill="x", padx=8, pady=(0, 4))

        ctk.CTkButton(
            btn_frame, text="📊 Analyzer", command=self._open_analyzer
        ).pack(fill="x", padx=8, pady=(0, 8))

    # ---------------- RIGHT PANEL: INFO ----------------
    def _build_right_panel(self):
        title = ctk.CTkLabel(
            self.right_panel, text="📈 Game Info", font=("Montserrat SemiBold", 23)
        )
        title.pack(pady=(12, 8))

        self.score_label = ctk.CTkLabel(
            self.right_panel,
            text="Scores\nPlayer: 0\nAI: 0\nDraws: 0",
            font=("Inter", 15),
            justify="left",
        )
        self.score_label.pack(anchor="w", padx=20, pady=(0, 10))

        timer_card = ctk.CTkFrame(
            self.right_panel, corner_radius=14, fg_color="#111827"
        )
        timer_card.pack(fill="x", padx=16, pady=(4, 12))

        lbl_t = ctk.CTkLabel(timer_card, text="⏱ Timers", font=("Inter", 16))
        lbl_t.pack(pady=(6, 4))

        self.player_time_label = ctk.CTkLabel(
            timer_card, text="Player Time: 0.00s", font=("Inter", 14)
        )
        self.player_time_label.pack()

        self.opponent_time_label = ctk.CTkLabel(
            timer_card, text="Opponent Time: 0.00s", font=("Inter", 14)
        )
        self.opponent_time_label.pack(pady=(0, 8))

        # Save normal color (for low-time reset)
        self.time_normal_color = self.player_time_label.cget("text_color")
        if isinstance(self.time_normal_color, tuple):
            # CTk sometimes returns a tuple (light, dark)
            self.time_normal_color = self.time_normal_color[0]

        self.sound_switch = ctk.CTkSwitch(
            self.right_panel, text="🔊 Sound"
        )
        self.sound_switch.pack(anchor="w", padx=20, pady=(6, 10))
        self.sound_switch.select()

    # ---------------- CENTER PANEL: BOARD ----------------
    def _build_board(self):
        # clear previous
        for w in self.center_panel.winfo_children():
            w.destroy()
        self.board_buttons = []

        # outer container
        self.board_outer = ctk.CTkFrame(self.center_panel, fg_color="#0d1117")
        self.board_outer.grid(row=0, column=0, sticky="nsew")
        self.board_outer.grid_rowconfigure(0, weight=1)
        self.board_outer.grid_columnconfigure(0, weight=1)

        # inner grid
        grid = ctk.CTkFrame(self.board_outer, fg_color="#0d1117")
        grid.grid(row=0, column=0)
        self.board_outer.bind("<Configure>", self._on_board_resize)

        size = self.gs.size
        tile_size = 90  # initial guess (will be updated by resize)

        for r in range(size):
            row_btns = []
            for c in range(size):
                btn = ctk.CTkButton(
                    grid,
                    text=" ",
                    width=tile_size,
                    height=tile_size,
                    corner_radius=20,
                    fg_color="#1f2937",
                    hover_color="#253243",
                    border_color="#00c8ff",
                    border_width=0,
                    font=("Fira Code", 36, "bold"),
                    command=lambda r=r, c=c: self._cell_clicked(r, c),
                )
                btn.grid(row=r, column=c, padx=6, pady=6)
                btn.bind(
                    "<Enter>", lambda e, rr=r, cc=c: self._on_cell_hover(rr, cc, True)
                )
                btn.bind(
                    "<Leave>", lambda e, rr=r, cc=c: self._on_cell_hover(rr, cc, False)
                )
                row_btns.append(btn)
            self.board_buttons.append(row_btns)

    def _on_board_resize(self, event):
        """Resize tile buttons so the full board is always visible."""
        if not self.board_buttons:
            return
        size = self.gs.size
        if size <= 0:
            return

        avail_w = max(50, event.width - (size + 1) * 12)
        avail_h = max(50, event.height - (size + 1) * 12)
        tile_size = min(avail_w // size, avail_h // size, 90)  # max 90px
        tile_size = max(tile_size, 20)  # min 20px

        for r in range(size):
            for c in range(size):
                self.board_buttons[r][c].configure(
                    width=tile_size, height=tile_size
                )

    # ======================================================================
    #  SETTINGS & APPLY
    # ======================================================================

    def _on_settings_changed(self, *args):
        self._set_status("Settings changed. Press 'Apply & Restart' to use them.")

    def _apply_settings(self, initial=False):
        """Read all controls, reset game state, and (re)start if needed."""
        # Stop timers & AI loops
        self._stop_timer()
        self.ai_vs_ai_running = False

        # Read current settings
        self.game_mode = self.mode_var.get()
        self.difficulty = self.diff_var.get()
        self.personality = self.pers_var.get()
        self.board_size = int(self.size_var.get())
        self.player_symbol = self.sym_var.get()
        self.ai_symbol = "O" if self.player_symbol == "X" else "X"
        self.starter = self.start_var.get()
        self.timer_mode = self.timer_var.get()

        # Reset state
        self.gs.reset(size=self.board_size)
        self.current_turn = "player"
        self.move_scores.clear()
        self._clear_suggestion()

        # Reset stopwatch totals
        self.time_p1_total = 0.0
        self.time_p2_total = 0.0

        # Rebuild UI board
        self._build_board()
        self._set_status("Game reset.")

        # Reset timer labels
        self.player_time_label.configure(text="Player Time: 0.00s",
                                         text_color=self.time_normal_color)
        self.opponent_time_label.configure(text="Opponent Time: 0.00s",
                                           text_color=self.time_normal_color)
        self.last_beep_second = None

        # Decide who starts AFTER board is ready
        if self.game_mode == "pvp":
            self.current_turn = "player"
            if self.timer_mode == "countdown":
                self._start_timer("p1")
            elif self.timer_mode == "stopwatch":
                self._start_timer("p1")

        elif self.game_mode == "pvsai":
            self.current_turn = "player"
            if self.starter == "ai":
                if self.timer_mode in ("countdown", "stopwatch"):
                    self._start_timer("ai")
                if not initial:
                    self.after(300, self._ai_move)
            else:
                if self.timer_mode in ("countdown", "stopwatch"):
                    self._start_timer("player")

        elif self.game_mode == "aivai":
            self.ai_vs_ai_running = True
            if self.timer_mode in ("countdown", "stopwatch"):
                self._start_timer("player")
            if not initial:
                self.after(300, self._ai_vs_ai_step)

    # ======================================================================
    #  CELL INTERACTION
    # ======================================================================

    def _on_cell_hover(self, r, c, entering):
        if self.gs.board[r][c] != EMPTY:
            return
        btn = self.board_buttons[r][c]
        btn.configure(border_width=2 if entering else 0)

    def _cell_clicked(self, r, c):
        if self.gs.board[r][c] != EMPTY or self.gs.is_terminal():
            return

        if self.game_mode == "aivai":
            return

        # PvP
        if self.game_mode == "pvp":
            symbol = "X" if self.current_turn == "player" else "O"
            if not self.gs.make_move(r, c, symbol):
                return
            self.board_buttons[r][c].configure(text=symbol)
            if self._check_game_end(symbol):
                self._stop_timer()
                return
            self._switch_pvp_turn()
            return

        # PvAI
        if self.current_turn != "player":
            return
        if not self.gs.make_move(r, c, self.player_symbol):
            return

        self.board_buttons[r][c].configure(text=self.player_symbol)
        if self._check_game_end(self.player_symbol):
            self._stop_timer()
            return

        # Player finished -> AI turn
        self._stop_timer()
        self._set_status("AI is thinking...")
        self.after(200, self._ai_move)

    def _switch_pvp_turn(self):
        self._stop_timer()
        self.current_turn = "ai" if self.current_turn == "player" else "player"
        if self.timer_mode in ("countdown", "stopwatch"):
            ent = "p1" if self.current_turn == "player" else "p2"
            self._start_timer(ent)
        who = "Player 1" if self.current_turn == "player" else "Player 2"
        self._set_status(f"{who}'s turn")

    # ======================================================================
    #  AI MOVES
    # ======================================================================

    def _ai_move(self):
        if self.gs.is_terminal():
            return

        if self.timer_mode == "stopwatch":
            self._start_timer("ai")
        elif self.timer_mode == "countdown":
            self._start_timer("ai")

        t0 = time.time()
        move, score = best_move(
            self.gs,
            difficulty=self.difficulty,
            ai_symbol=self.ai_symbol,
            human_symbol=self.player_symbol,
            personality=self.personality,
        )
        elapsed = time.time() - t0

        if self.timer_mode in ("countdown", "stopwatch"):
            self._stop_timer()

        if move is None:
            self._check_game_end(self.ai_symbol)
            return

        self.stats["total_ai_time"] += elapsed
        self.stats["ai_moves_count"] += 1
        self._update_stats_label()
        self.opponent_time_label.configure(text=f"AI Last: {elapsed:.3f}s")

        r, c = move
        self.gs.make_move(r, c, self.ai_symbol)
        self.board_buttons[r][c].configure(text=self.ai_symbol)

        # Save for analyzer
        self.move_scores.append(
            {
                "symbol": self.ai_symbol,
                "row": r,
                "col": c,
                "score": score,
                "difficulty": self.difficulty,
                "personality": self.personality,
            }
        )

        if self._check_game_end(self.ai_symbol):
            return

        self.current_turn = "player"
        self._set_status("Your turn")
        if self.timer_mode in ("countdown", "stopwatch"):
            self._start_timer("player")

        self._update_suggestion()

    def _ai_vs_ai_step(self):
        if not self.ai_vs_ai_running or self.gs.is_terminal():
            self._stop_timer()
            return

        x_count = sum(row.count("X") for row in self.gs.board)
        o_count = sum(row.count("O") for row in self.gs.board)
        ai_symbol = "X" if x_count == o_count else "O"
        human_symbol = "O" if ai_symbol == "X" else "X"

        if self.timer_mode in ("countdown", "stopwatch"):
            # Treat current mover as "player" logically
            self._start_timer("player")

        move, score = best_move(
            self.gs,
            difficulty=self.difficulty,
            ai_symbol=ai_symbol,
            human_symbol=human_symbol,
            personality=self.personality,
        )

        if self.timer_mode in ("countdown", "stopwatch"):
            self._stop_timer()

        if move:
            r, c = move
            self.gs.make_move(r, c, ai_symbol)
            self.board_buttons[r][c].configure(text=ai_symbol)

        if self._check_game_end(ai_symbol):
            return

        if self.ai_vs_ai_running:
            self.after(self.ai_vs_ai_speed, self._ai_vs_ai_step)

    # ======================================================================
    #  GAME END / SCORES
    # ======================================================================

    def _check_game_end(self, last_symbol):
        # Clear any suggestion highlight when game ends
        winner, coords = self.gs.check_winner_with_line()
        if winner:
            self._clear_suggestion()
            self._highlight_winner(coords)
            self._update_stats_on_end(winner)
            return True
        if self.gs.is_full():
            self._clear_suggestion()
            self._update_stats_on_end(None)
            messagebox.showinfo("Draw", "Game ended in a draw.")
            return True
        return False

    def _highlight_winner(self, coords):
        for i in range(6):
            color = "#facc15" if i % 2 == 0 else "#1f2937"
            for r, c in coords:
                self.board_buttons[r][c].configure(fg_color=color)
            self.update()
            time.sleep(0.12)
        messagebox.showinfo("Winner", "We have a winner!")

    def _update_stats_on_end(self, winner):
        self.stats["games_played"] += 1
        if winner == self.player_symbol:
            self.stats["player_wins"] += 1
            self._set_status("You win!")
        elif winner == self.ai_symbol:
            self.stats["ai_wins"] += 1
            self._set_status("AI wins!")
        elif winner is None:
            self.stats["draws"] += 1
            self._set_status("Draw.")

        self._update_score_label()
        self._update_stats_label()
        self._stop_timer()

    def _update_score_label(self):
        self.score_label.configure(
            text=f"Scores\nPlayer: {self.stats['player_wins']}\nAI: {self.stats['ai_wins']}\nDraws: {self.stats['draws']}"
        )

    def _update_stats_label(self):
        avg = (
            self.stats["total_ai_time"] / self.stats["ai_moves_count"]
            if self.stats["ai_moves_count"] > 0
            else 0.0
        )
        self.stats_label.configure(
            text=f"Stats: {self.stats['player_wins']}W / {self.stats['ai_wins']}L / {self.stats['draws']}D  |  Avg AI: {avg:.3f}s"
        )

    # ======================================================================
    #  TIMERS
    # ======================================================================

    def _reset_time_label_styles(self):
        self.player_time_label.configure(text_color=self.time_normal_color)
        self.opponent_time_label.configure(text_color=self.time_normal_color)
        self.last_beep_second = None

    def _start_timer(self, entity):
        """Start timer for the active side."""
        if self.timer_mode == "off":
            return

        # Reset colors
        self._reset_time_label_styles()

        # If stopwatch, accumulate previous before switching
        self._stop_timer()

        self.active_timer = entity
        self.timer_running = True

        if self.timer_mode == "countdown":
            self.countdown_val = self.countdown_init
            if entity in ("player", "p1"):
                self.player_time_label.configure(
                    text=f"Player Time: {self.countdown_val:.2f}s"
                )
            else:
                self.opponent_time_label.configure(
                    text=f"Opponent Time: {self.countdown_val:.2f}s"
                )
        elif self.timer_mode == "stopwatch":
            self.stopwatch_start = time.time()

        self.after(self.timer_tick_ms, self._timer_tick)

    def _stop_timer(self):
        if not self.timer_running:
            self.active_timer = None
            self.stopwatch_start = None
            return

        if self.timer_mode == "stopwatch" and self.stopwatch_start is not None:
            elapsed = time.time() - self.stopwatch_start
            if self.active_timer in ("player", "p1"):
                self.time_p1_total += elapsed
            else:
                self.time_p2_total += elapsed

        self.timer_running = False
        self.active_timer = None
        self.stopwatch_start = None

    def _timer_tick(self):
        """Update countdown / stopwatch every tick."""
        if not self.timer_running:
            return

        if self.timer_mode == "countdown":
            self.countdown_val -= self.timer_tick_ms / 1000.0
            remaining = max(self.countdown_val, 0.0)

            if self.active_timer in ("player", "p1"):
                label = self.player_time_label
                prefix = "Player Time"
            else:
                label = self.opponent_time_label
                prefix = "Opponent Time"

            label.configure(text=f"{prefix}: {remaining:.2f}s")

            # Low-time warning
            if remaining <= 5.0:
                label.configure(text_color=self.time_alert_color)
                if HAS_SOUND and self.sound_switch.get():
                    sec = int(remaining)
                    if self.last_beep_second != sec:
                        self.last_beep_second = sec
                        try:
                            winsound.Beep(1000, 80)
                        except Exception:
                            pass
            else:
                label.configure(text_color=self.time_normal_color)

            if self.countdown_val <= 0:
                self.timer_running = False
                self.after(10, self._handle_timeout)
                return

        elif self.timer_mode == "stopwatch":
            if self.stopwatch_start is None:
                return
            elapsed = time.time() - self.stopwatch_start
            if self.active_timer in ("player", "p1"):
                total = self.time_p1_total + elapsed
                self.player_time_label.configure(
                    text=f"Player Time: {total:.2f}s"
                )
            else:
                total = self.time_p2_total + elapsed
                self.opponent_time_label.configure(
                    text=f"Opponent Time: {total:.2f}s"
                )

        self.after(self.timer_tick_ms, self._timer_tick)

    def _handle_timeout(self):
        """Called when 20 seconds elapsed for whoever is active."""
        if self.active_timer is None:
            return

        # PvP: just announce who lost on time
        if self.game_mode == "pvp":
            if self.active_timer in ("player", "p1"):
                messagebox.showinfo("Time Out", "Player 1 ran out of time!")
            else:
                messagebox.showinfo("Time Out", "Player 2 ran out of time!")
            self._stop_timer()
            return

        # PvAI / AIvAI
        if self.active_timer in ("player", "p1"):
            messagebox.showinfo("Time Out", "You ran out of time! You lose.")
            self._update_stats_on_end(self.ai_symbol)
        else:
            messagebox.showinfo("Time Out", "AI ran out of time! You win.")
            self._update_stats_on_end(self.player_symbol)

    # ======================================================================
    #  UNDO / ANALYZER / SUGGESTIONS / MISC
    # ======================================================================

    def _undo(self):
        if self.gs.undo_last_move():
            self._redraw_board()
            self._set_status("Last move undone.")

    def _redraw_board(self):
        for r in range(self.gs.size):
            for c in range(self.gs.size):
                val = self.gs.board[r][c]
                self.board_buttons[r][c].configure(text=val if val != EMPTY else " ")

    def _open_analyzer(self):
        if not self.move_scores:
            messagebox.showinfo("Analyzer", "No AI moves yet.")
            return

        win = ctk.CTkToplevel(self)
        win.title("Game Analyzer")
        win.geometry("420x420")

        txt = ctk.CTkTextbox(win, font=("Fira Code", 11))
        txt.pack(fill="both", expand=True, padx=10, pady=10)

        txt.insert("end", "AI move history:\n\n")
        for i, m in enumerate(self.move_scores, start=1):
            txt.insert(
                "end",
                f"{i:02d}. {m['symbol']} -> ({m['row']},{m['col']}) "
                f"| score={m['score']} | diff={m['difficulty']} | pers={m['personality']}\n",
            )
        txt.configure(state="disabled")

    def _toggle_suggestion(self):
        self.suggestion_enabled = bool(self.suggestion_switch.get())
        if not self.suggestion_enabled:
            self._clear_suggestion()
        else:
            self._update_suggestion()

    def _clear_suggestion(self):
        if self.suggested_cell:
            r, c = self.suggested_cell
            self.board_buttons[r][c].configure(border_width=0)
            self.suggested_cell = None

    def _update_suggestion(self):
        self._clear_suggestion()
        if not self.suggestion_enabled or self.game_mode != "pvsai":
            return
        if self.gs.is_terminal():
            return

        move, score = suggest_move_for_player(
            self.gs,
            difficulty=self.difficulty,
            player_symbol=self.player_symbol,
            opponent_symbol=self.ai_symbol,
        )
        if move:
            r, c = move
            self.board_buttons[r][c].configure(border_width=3, border_color="#00eaff")
            self.suggested_cell = (r, c)
            self._set_status(f"Suggested move: ({r},{c}), score={score}")

    def _speed_changed(self, value):
        self.ai_vs_ai_speed = int(float(value))

    def _toggle_theme(self):
        current = ctk.get_appearance_mode()
        if isinstance(current, str):
            current = current.lower()
        if current == "dark":
            ctk.set_appearance_mode("light")
        else:
            ctk.set_appearance_mode("dark")

    def _set_status(self, msg):
        self.status_label.configure(text=msg)


if __name__ == "__main__":
    app = TicTacToeApp()
    app.mainloop()
