import random
import tkinter as tk

COLOR, CELL = "#ff5fb0", 140
SIZE = CELL * 3

SAY = {
    "start":  ["Pick a square, any square. I'll still win (or draw).", "New round! I stretched my algorithms."],
    "center": ["Centre stage. Very dramatic.", "The middle! Every good player's favourite."],
    "corner": ["Ooh, a corner. Sneaky.", "Corner move noted. I'm watching you."],
    "edge":   ["An edge move? Brave... or confused?", "Edges are for pizza crusts, but okay."],
    "bot":    ["Beep boop. Thinking face. Move made.", "That one was calculated. Mostly.", "Placing my O with style."],
    "block":  ["Denied! Not today.", "I saw that line from a mile away."],
    "botWin": ["And that's three. Sorry, not sorry."],
    "win":    ["You actually beat me! I'm filing a bug report.", "Well played! My circuits are blushing."],
    "lose":   ["Victory is mine! Better luck next time.", "GG! Minimax never sleeps."],
    "draw":   ["A draw! We're evenly matched. Rematch?", "Nobody wins. Everybody learns."],
}


class Game:
    """Board rules, 2D grid of ' ', 'X', 'O'."""
    def __init__(self):
        self.grid = [[" "] * 3 for _ in range(3)]

    def moves(self):
        return [(r, c) for r in range(3) for c in range(3) if self.grid[r][c] == " "]

    def play(self, mv, p):
        self.grid[mv[0]][mv[1]] = p

    def undo(self, mv):
        self.grid[mv[0]][mv[1]] = " "

    def winner(self):
        g = self.grid
        lines = [g[i] for i in range(3)] + [[g[r][c] for r in range(3)] for c in range(3)]
        lines += [[g[i][i] for i in range(3)], [g[i][2 - i] for i in range(3)]]
        for l in lines:
            if l[0] != " " and l[0] == l[1] == l[2]:
                return l[0]
        return None

    def over(self):
        return self.winner() is not None or not self.moves()


class Bot:
    """Minimax + alpha-beta. Easy = always random, Medium = random 40% of the time, Hard = unbeatable."""
    def __init__(self, level):
        self.level, self.nodes = level, 0

    def minimax(self, game, depth, is_max, alpha=float("-inf"), beta=float("inf")):
        self.nodes += 1
        w = game.winner()
        if w == "O":
            return 10 - depth
        if w == "X":
            return depth - 10
        moves = game.moves()
        if not moves:
            return 0
        best = float("-inf") if is_max else float("inf")
        for mv in moves:
            game.play(mv, "O" if is_max else "X")
            s = self.minimax(game, depth + 1, not is_max, alpha, beta)
            game.undo(mv)
            if is_max:
                best = max(best, s)
                alpha = max(alpha, best)
            else:
                best = min(best, s)
                beta = min(beta, best)
            if beta <= alpha:
                break
        return best

    def choose(self, game):
        moves, self.nodes = game.moves(), 0
        if random.random() < {"Easy": 1, "Medium": 0.4, "Hard": 0}[self.level]:
            return random.choice(moves)
        best, best_moves = float("-inf"), []
        for mv in moves:
            game.play(mv, "O")
            s = self.minimax(game, 1, False)
            game.undo(mv)
            if s > best:
                best, best_moves = s, [mv]
            elif s == best:
                best_moves.append(mv)
        return random.choice(best_moves)


class App:
    def __init__(self, root):
        self.root, self.job = root, None
        root.title("Tic-Tac-Toe AI v2")
        root.configure(bg="black")
        root.resizable(False, False)

        opts = tk.Frame(root, bg="black")
        opts.pack(pady=(12, 0))
        self.level = tk.StringVar(value="Hard")
        self.first = tk.StringVar(value="You start")
        for var, values in ((self.level, ("Easy", "Medium", "Hard")), (self.first, ("You start", "Bot starts"))):
            om = tk.OptionMenu(opts, var, *values, command=lambda _v: self.new_game())
            om.config(bg="black", fg=COLOR, activebackground="#222222", activeforeground=COLOR,
                      highlightthickness=1, highlightbackground=COLOR, bd=0)
            om["menu"].config(bg="black", fg=COLOR)
            om.pack(side="left", padx=6)

        self.status = tk.Label(root, bg="black", fg=COLOR)
        self.status.pack(pady=(10, 0))
        self.sub = tk.Label(root, bg="black", fg="#dddddd", font=("Helvetica", 12), wraplength=400)
        self.sub.pack()

        self.canvas = tk.Canvas(root, width=SIZE, height=SIZE, bg="black", highlightthickness=0)
        self.canvas.pack(padx=20, pady=8)
        self.canvas.bind("<Button-1>", self.click)          # mouse click / touchscreen tap

        self.nodes = tk.Label(root, bg="black", fg="#888888", font=("Helvetica", 10))
        self.nodes.pack()
        self.chat = tk.Text(root, height=5, width=46, bg="black", fg="#dddddd", wrap="word",
                            state="disabled", highlightthickness=1, highlightbackground=COLOR, bd=0)
        self.chat.pack(padx=20)

        btn = tk.Label(root, text="Play Again", bg=COLOR, fg="black", cursor="hand2",
                       font=("Helvetica", 13, "bold"), padx=26, pady=8)
        btn.bind("<Button-1>", lambda e: self.new_game())
        btn.pack(pady=14)
        self.new_game()

    def draw(self):
        c = self.canvas
        c.delete("all")
        for k in (1, 2):
            c.create_line(k * CELL, 0, k * CELL, SIZE, fill="#777777")
            c.create_line(0, k * CELL, SIZE, k * CELL, fill="#777777")
        for r in range(3):
            for col in range(3):
                v, x, y, p = self.game.grid[r][col], col * CELL, r * CELL, 24
                if v == "X":
                    c.create_line(x + p, y + p, x + CELL - p, y + CELL - p, fill=COLOR, width=9, capstyle="round")
                    c.create_line(x + CELL - p, y + p, x + p, y + CELL - p, fill=COLOR, width=9, capstyle="round")
                elif v == "O":
                    c.create_oval(x + p, y + p, x + CELL - p, y + CELL - p, outline=COLOR, width=9)

    def set_status(self, main, sub="", big=False):
        self.status.config(text=main, font=("Helvetica", 30, "bold") if big else ("Helvetica", 20))
        self.sub.config(text=sub)

    def say(self, text):
        self.chat.config(state="normal")
        self.chat.insert("end", "Bot: " + text + "\n")
        self.chat.see("end")
        self.chat.config(state="disabled")

    def new_game(self):
        if self.job:
            self.root.after_cancel(self.job)
            self.job = None
        self.game, self.bot = Game(), Bot(self.level.get())
        self.over, self.busy = False, False
        self.chat.config(state="normal")
        self.chat.delete("1.0", "end")
        self.chat.config(state="disabled")
        self.nodes.config(text="")
        self.say(random.choice(SAY["start"]))
        self.set_status("Your turn (X)")
        self.draw()
        if self.first.get() == "Bot starts":
            self.bot_turn()

    def check_end(self):
        if not self.game.over():
            return False
        w = self.game.winner()
        msg, key = ("You Win!", "win") if w == "X" else ("You Lose!", "lose") if w == "O" else ("It's a Draw!", "draw")
        self.over = True
        comment = random.choice(SAY[key])
        self.set_status(msg, comment, big=True)
        self.say(comment)
        return True

    def click(self, e):
        r, c = min(e.y // CELL, 2), min(e.x // CELL, 2)
        if self.busy or self.over or self.game.grid[r][c] != " ":
            return
        self.game.play((r, c), "X")
        self.draw()
        if self.check_end():
            return
        self.say(random.choice(SAY["center"] if (r, c) == (1, 1) else SAY["edge"] if (r == 1 or c == 1) else SAY["corner"]))
        self.bot_turn()

    def bot_turn(self):
        self.busy = True
        self.set_status("O's turn")
        self.job = self.root.after(800, self.bot_move)

    def bot_move(self):
        self.job = None
        g = self.game
        mv = self.bot.choose(g)
        g.play(mv, "X")
        blocked = g.winner() == "X"          # would you have won on this square?
        g.undo(mv)
        g.play(mv, "O")
        wins = g.winner() == "O"
        self.busy = False
        self.draw()
        self.nodes.config(text=f"Bot searched {self.bot.nodes} positions" if self.bot.nodes else "")
        if self.check_end():
            return
        self.say(random.choice(SAY["botWin"] if wins else SAY["block"] if blocked else SAY["bot"]))
        self.set_status("Your turn (X)")


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()