import os
import sys
import shutil
import textwrap

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

APP_NAME = "Book Recommender"
ITEMS = "books"          

ratings = {
    "Harry Potter and the Philosopher's Stone": [5, 5, 4, 5],
    "The Hobbit":                               [5, 4, 4],
    "The Lord of the Rings":                    [5, 5, 4, 3],
    "Dune":                                     [5, 4, 3, 5],
    "1984":                                     [5, 4, 5],
    "Ender's Game":                             [4, 4, 5],
    "The Girl with the Dragon Tattoo":          [4, 4, 3],
    "Gone Girl":                                [4, 5, 3, 4],
    "And Then There Were None":                 [5, 5, 4],
    "Pride and Prejudice":                      [5, 4, 5, 4],
    "Me Before You":                            [4, 5, 4],
    "The Notebook":                             [3, 4, 4],
    "Atomic Habits":                            [5, 5, 4, 5],
    "Rich Dad Poor Dad":                        [4, 4, 3, 4],
    "The 7 Habits of Highly Effective People":  [4, 4, 5],
    "To Kill a Mockingbird":                    [5, 5, 5, 4],
}

genres_of = {
    "Harry Potter and the Philosopher's Stone": {"Fantasy"},
    "The Hobbit":                               {"Fantasy"},
    "The Lord of the Rings":                    {"Fantasy"},
    "Dune":                                     {"Sci-Fi"},
    "1984":                                     {"Sci-Fi", "Classic"},
    "Ender's Game":                             {"Sci-Fi"},
    "The Girl with the Dragon Tattoo":          {"Mystery"},
    "Gone Girl":                                {"Mystery"},
    "And Then There Were None":                 {"Mystery", "Classic"},
    "Pride and Prejudice":                      {"Romance", "Classic"},
    "Me Before You":                            {"Romance"},
    "The Notebook":                             {"Romance"},
    "Atomic Habits":                            {"Self-Help"},
    "Rich Dad Poor Dad":                        {"Self-Help"},
    "The 7 Habits of Highly Effective People":  {"Self-Help"},
    "To Kill a Mockingbird":                    {"Classic"},
}

def average_rating(name):
    """Average of all ratings given to an item."""
    scores = ratings[name]
    return sum(scores) / len(scores)


def genre_recommend(genre, top_n=3):
    in_genre = [n for n, g in genres_of.items() if genre in g]
    in_genre.sort(key=average_rating, reverse=True)
    results = [(n, average_rating(n), True) for n in in_genre[:top_n]]

    if len(results) < top_n:
        others = [n for n in genres_of if n not in in_genre]
        others.sort(key=average_rating, reverse=True)
        for n in others[: top_n - len(results)]:
            results.append((n, average_rating(n), False))
    return results

# Colours are used only in a real terminal (or when FORCE_COLOR is set).
USE_COLOR = bool(sys.stdout.isatty() or os.environ.get("FORCE_COLOR")) \
    and not os.environ.get("NO_COLOR")
if USE_COLOR and os.name == "nt":
    os.system("")                     

RESET = "\033[0m"
WINE = 88         
BOT = 236          
ACCENT = 124     
WHITE = 255
GREY = 245


def fg(n):
    return f"\033[38;5;{n}m"


def bg(n):
    return f"\033[48;5;{n}m"


def paint(text, color=None, bold=False):
    """Colour a piece of text (plain text when colours are off)."""
    if not USE_COLOR:
        return text
    return (("\033[1m" if bold else "") + (fg(color) if color else "")
            + text + RESET)


def term_width():
    return max(50, min(shutil.get_terminal_size((80, 24)).columns, 90))


def bubble(text, side):
    """Print one chat bubble. side = 'bot' (left) or 'you' (right)."""
    width = term_width()
    max_text = min(46, width - 14)
    lines = []
    for part in text.split("\n"):
        lines += textwrap.wrap(part, max_text) or [""]
    inner = max(len(line) for line in lines)
    w = inner + 4                                  
    pad = " " * (1 if side == "bot" else width - w - 1)

    if USE_COLOR:
        color = BOT if side == "bot" else WINE
        print(pad + " " + fg(color) + "▄" * (w - 2) + RESET)       
        for line in lines:
            print(pad + bg(color) + fg(WHITE) + "  " + line.ljust(inner)
                  + "  " + RESET)
        print(pad + " " + fg(color) + "▀" * (w - 2) + RESET)       
    else:
        print(pad + "╭" + "─" * (w - 2) + "╮")
        for line in lines:
            print(pad + "│ " + line.ljust(inner) + " │")
        print(pad + "╰" + "─" * (w - 2) + "╯")
    print()


def say(text):
    bubble(text, "bot")


def you(text):
    bubble(text, "you")


def header():
    width = term_width()
    rule = paint("─" * width, ACCENT)
    print()
    print(rule)
    print(paint(f"●  {APP_NAME.upper()}  ●".center(width), WHITE, bold=True))
    print(paint("Content-based filtering by genre".center(width), GREY))
    print(rule)
    print()


def stars(rating):
    """Rating as stars, e.g. 4.33 -> ★★★★☆ (rounded to the nearest star)."""
    filled = int(rating + 0.5)
    return "★" * filled + "☆" * (5 - filled)


def menu_text(genres, first):
    intro = ("What genre are you in the mood for? Type its number:" if first
             else "Want another one? Type a number:")
    rows = [f"[{n}] {g}" for n, g in enumerate(genres, start=1)]
    return intro + "\n" + "\n".join(rows + ["[0] Exit"])


def ask():
    """Read the user's message and swap the typed line for a bubble."""
    prompt = paint("  Your reply ▸ ", ACCENT, bold=True) if USE_COLOR \
        else "  Your reply > "
    try:
        reply = input(prompt).strip()
    except EOFError:
        return None
    if USE_COLOR and sys.stdout.isatty():
        sys.stdout.write("\033[F\033[2K")         
    return reply

def main():
    genres = sorted({g for gs in genres_of.values() for g in gs})

    header()
    say(f"Hi! I'm your {ITEMS[:-1]} recommender. I'll suggest the top 3 "
        f"{ITEMS} for any genre.")
    say(menu_text(genres, first=True))

    while True:
        reply = ask()
        if reply is None:
            break

        if reply == "0":
            you("Exit")
            say(f"Goodbye! Enjoy your {ITEMS}.")
            break

        if not reply.isdigit() or not 1 <= int(reply) <= len(genres):
            you(reply or "...")
            say(f"Sorry, that's not an option. Please type a number "
                f"from 0 to {len(genres)}.")
            continue

        genre = genres[int(reply) - 1]
        you(genre)
        say(f"Great choice! Here are the top 3 {genre} {ITEMS}:")

        results = genre_recommend(genre)
        for rank, (name, avg, exact) in enumerate(results, start=1):
            tag = "" if exact else "  (related pick)"
            say(f"{rank}. {name}\n{stars(avg)}  {avg:.2f}{tag}")

        if any(not exact for _, _, exact in results):
            say(f"Note: my data has few {genre} {ITEMS}, so I added the "
                f"best-rated {ITEMS} from other genres.")

        say(menu_text(genres, first=False))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Goodbye!\n")