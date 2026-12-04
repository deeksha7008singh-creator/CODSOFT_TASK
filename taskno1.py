import os
import traceback
import sys
import time
import random
import shutil
import string
import difflib
import textwrap
from datetime import datetime

os.system("") 
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

COLOR = (sys.stdout.isatty() and os.environ.get("TERM") != "dumb"
         and not os.environ.get("NO_COLOR")) or bool(os.environ.get("FORCE_COLOR"))

HOT    = "#FF69B4"   # hot pink (borders, accents)
DEEP   = "#D63384"   # deep pink (your bubbles)
PETAL  = "#FFE0EE"   # pale petal pink (bot bubbles)
PLUM   = "#7A1048"   # dark plum text
SOFT   = "#FFA8D2"   # soft pink details
WHITE  = "#FFFFFF"

RESET, BOLD, DIM = ("\033[0m", "\033[1m", "\033[2m") if COLOR else ("", "", "")


def color(hex_code, background=False):
    if not COLOR:
        return ""
    r, g, b = (int(hex_code[i:i + 2], 16) for i in (1, 3, 5))
    return f"\033[{48 if background else 38};2;{r};{g};{b}m"


COLS = max(60, min(shutil.get_terminal_size((80, 24)).columns, 92))
BUBBLE_MAX = int(COLS * 0.6)
LIVE = COLOR and sys.stdout.isatty() and not os.environ.get("CHAT_FAST")  # animations only in a real terminal


def pause(seconds):
    if LIVE:
        time.sleep(seconds)


def out(text=""):
    print(text, flush=True)


def stamp():
    return datetime.now().strftime("%I:%M %p").lstrip("0")


def wrap(text):
    lines = []
    for part in text.split("\n"):
        lines += textwrap.wrap(part, BUBBLE_MAX - 4) or [""]
    return lines


def header():
    width = COLS - 4
    line1 = "  ◉ Sparky   " + "● online"
    line2 = "  keyword-scoring chatbot · say 'bye' to leave"
    b = color(HOT)
    out("  " + b + "╭" + "─" * (width - 2) + "╮" + RESET)
    out("  " + b + "│" + RESET + color(DEEP) + BOLD + "  ◉ Sparky" + RESET + color(HOT)
        + "   ● online" + RESET + " " * (width - 2 - len(line1)) + b + "│" + RESET)
    out("  " + b + "│" + RESET + color(SOFT) + line2.ljust(width - 2) + RESET + b + "│" + RESET)
    out("  " + b + "╰" + "─" * (width - 2) + "╯" + RESET)
    out()
    out(color(SOFT) + f"Today, {datetime.now():%d %B}".center(COLS) + RESET)
    out()


def meta_bot():
    out("  " + color(DEEP) + BOLD + "◉ Sparky" + RESET + color(SOFT) + "  ·  " + stamp() + RESET)


def receipt(inner, indent):
    text = "Seen ✓✓"
    out(" " * (indent + inner + 2 - len(text)) + color(SOFT) + text + RESET)


def bubble(text, who, reveal=False):
    """Rounded bubble: pale pink for Sparky, deep pink for you."""
    lines = wrap(text)
    inner = max(len(l) for l in lines) + 2
    if who == "bot":
        bg, border, fg, indent = PETAL, HOT, PLUM, 2
    else:
        bg, border, fg, indent = DEEP, SOFT, WHITE, COLS - inner - 4
    pad = " " * indent
    base = color(bg, True)
    edge = base + color(border)

    rows = [pad + edge + "╭" + "─" * inner + "╮" + RESET]
    for l in lines:
        rows.append(pad + edge + "│" + color(fg) + " " + l.ljust(inner - 2) + " " + edge + "│" + RESET)
    rows.append(pad + edge + "╰" + "─" * inner + "╯" + RESET)
    for row in rows:
        out(row)
        if reveal:
            pause(0.12)   # line-by-line, like it's being typed
    return inner, indent


def typing(duration):
    """Three bouncing dots: 'Sparky is typing'."""
    if not LIVE:
        return
    end, i = time.time() + duration, 0
    while time.time() < end:
        dots = ""
        for k in range(3):
            dots += (color(DEEP) + BOLD + "●" if k == i % 3 else color(SOFT) + "●") + RESET + " "
        sys.stdout.write("\r  " + dots + color(SOFT) + DIM + " Sparky is typing" + RESET)
        sys.stdout.flush()
        time.sleep(0.25)
        i += 1
    sys.stdout.write("\r\033[K")
    sys.stdout.flush()


def show_bot(text):
    typing(0.7 + min(len(text) * 0.014, 1.3))
    meta_bot()
    bubble(text, "bot", reveal=True)
    out()


def show_user(text):
    inner, indent = bubble(text, "you")
    receipt(inner, indent)
    out()


def ask():
    """Read a message, then erase the raw input line so only the bubble remains."""
    prompt = "  " + color(DEEP) + BOLD + "♡" + RESET + " "
    try:
        text = input("" if os.environ.get("CHAT_FAST") else prompt)
    except (EOFError, KeyboardInterrupt):
        out()
        return None
    if LIVE:
        rows = max(1, -(-(4 + len(text)) // COLS))
        sys.stdout.write("\033[1A\r\033[2K" * rows)
        sys.stdout.flush()
    return text


# ---------------------------------------------------------------
# BOT ENGINE (keyword scoring) - same logic as the second program
# ---------------------------------------------------------------

BOT_NAME = "Sparky"

# ---------------------------------------------------------------
# 1. KNOWLEDGE BASE: topic -> keywords + possible responses
# ---------------------------------------------------------------
INTENTS = {
    "greeting": {
        "keywords": ["hi", "hello", "hey", "namaste", "hola", "morning", "afternoon", "evening"],
        "responses": ["Hello! I'm {bot}. How can I help?",
                      "Hey there! Great to see you.",
                      "Hi! What's on your mind today?"],
    },
    "how_are_you": {
        "keywords": [],
        "phrases": ["how are you", "how are u", "how r u", "how r you",
                    "how do you do", "how is it going", "hows it going"],
        "responses": ["I'm doing great, thanks for asking! How are you?",
                      "Running at full speed! And you?"],
    },
    "good_mood": {
        "keywords": ["happy", "good", "great", "fine", "awesome", "excited", "well"],
        "responses": ["Love to hear that! Keep the good vibes going.",
                      "Wonderful! What made your day good?"],
        "mood": "positive",
    },
    "bad_mood": {
        "keywords": ["sad", "upset", "angry", "stressed", "tired", "lonely", "depressed", "worried"],
        "responses": ["I'm sorry you feel that way. Want to talk about it?",
                      "That sounds tough. Take a deep breath, I'm here to listen."],
        "mood": "negative",
    },
    "identity": {
        "keywords": ["name", "who", "yourself", "introduce"],
        "phrases": ["your name", "who are you", "about you"],
        "responses": ["I'm {bot}, a rule-based chatbot built with Python.",
                      "Call me {bot}! I match keywords and pick the best reply."],
    },
    "abilities": {
        "keywords": ["help", "can", "do", "abilities", "features", "options", "menu"],
        "phrases": ["what can you do", "help me"],
        "responses": ["MENU"],  # special: prints the topic menu
    },
    "joke": {
        "keywords": ["joke", "funny", "laugh", "humor", "humour"],
        "responses": ["Why do Java developers wear glasses? Because they don't C#!",
                      "A SQL query walks into a bar, sees two tables and asks: 'Can I join you?'",
                      "Why was the computer cold? It left its Windows open!",
                      "I would tell you a UDP joke, but you might not get it."],
        "repeatable": True,
    },
    "fact": {
        "keywords": ["fact", "facts", "interesting", "trivia", "know", "learn"],
        "responses": ["The first computer bug was a real moth found in a Harvard Mark II in 1947.",
                      "Python is named after Monty Python, not the snake.",
                      "The first chatbot, ELIZA, was created in 1966 at MIT.",
                      "Honey never spoils. Archaeologists found edible honey in ancient tombs."],
        "repeatable": True,
    },
    "quote": {
        "keywords": ["quote", "motivate", "motivation", "inspire", "inspiration", "encourage"],
        "responses": ["The secret of getting ahead is getting started.",
                      "It always seems impossible until it's done.",
                      "Small progress each day adds up to big results."],
        "repeatable": True,
    },
    "time": {
        "keywords": ["time", "clock", "hour"],
        "responses": ["TIME"],
    },
    "date": {
        "keywords": ["date", "today", "day", "month", "year"],
        "responses": ["DATE"],
    },
    "coding": {
        "keywords": ["python", "code", "coding", "program", "programming", "java", "developer"],
        "responses": ["Coding is like solving puzzles. Python is a great place to start!",
                      "Practice a little every day and programming gets much easier."],
    },
    "study": {
        "keywords": ["study", "exam", "test", "college", "school", "homework", "assignment", "marks"],
        "responses": ["Study in short sessions with breaks. Try 25 minutes on, 5 off!",
                      "Revise a bit every day instead of cramming. You've got this!"],
    },
    "entertainment": {
        "keywords": ["movie", "film", "music", "song", "series", "netflix", "game", "gaming"],
        "responses": ["Nice choice! What's your favourite one?",
                      "I'd love to hear your recommendations!"],
    },
    "food": {
        "keywords": ["food", "hungry", "eat", "lunch", "dinner", "breakfast", "pizza", "biryani"],
        "responses": ["Now I'm 'hungry' for data! What's your favourite dish?",
                      "Food is always a good topic. Sweet or spicy?"],
    },
    "weather": {
        "keywords": ["weather", "rain", "hot", "cold", "sunny", "temperature"],
        "responses": ["I can't see outside, but a weather app can tell you the forecast!"],
    },
    "compliment": {
        "keywords": ["smart", "awesome", "amazing", "brilliant", "clever", "best"],
        "responses": ["Aw, thank you! You're pretty awesome too.",
                      "You're making my circuits blush!"],
    },
    "thanks": {
        "keywords": ["thanks", "thank", "thx", "appreciate"],
        "responses": ["You're welcome!", "Happy to help!", "Anytime!"],
    },
    "bye": {
        "keywords": ["bye", "goodbye", "exit", "quit", "later", "cya"],
        "responses": ["Goodbye {name}! Have a great day.", "See you soon, {name}!"],
    },
}

FOLLOW_UPS = ["more", "again", "another", "next", "else"]

FALLBACKS = [
    "I didn't quite get that. Type 'menu' to see what I can talk about.",
    "Hmm, that's new to me. Could you rephrase?",
    "I'm still learning! Try asking for a joke, fact or quote.",
]

ALL_KEYWORDS = sorted({kw for data in INTENTS.values() for kw in data["keywords"]})

def tokenize(text):
    """Lowercase, remove punctuation and split into words."""
    text = text.lower().translate(str.maketrans("", "", string.punctuation.replace("'", "")))
    return text.split()


def fix_typos(words):
    """Replace misspelled words with the closest known keyword."""
    fixed = []
    for w in words:
        if w in ALL_KEYWORDS or len(w) < 4:
            fixed.append(w)
        else:
            close = difflib.get_close_matches(w, ALL_KEYWORDS, n=1, cutoff=0.8)
            fixed.append(close[0] if close else w)
    return fixed


def score_intents(words, sentence):
    """Return {intent: score}. Keyword = 1 point, phrase = 3 points."""
    scores = {}
    for name, data in INTENTS.items():
        score = sum(1 for w in words if w in data["keywords"])
        for phrase in data.get("phrases", []):
            if phrase in sentence:
                score += 3
        if score:
            scores[name] = score
    return scores

class ChatBot:
    def __init__(self):
        self.name = "friend"
        self.mood = None
        self.last_intent = None
        self.last_response = None
        self.turns = 0

    def menu(self):
        topics = ["greetings", "jokes", "facts", "quotes", "time & date",
                  "coding", "study", "movies & music", "food", "weather"]
        return ("I can talk about: " + ", ".join(topics) +
                ".\nYou can also say 'my name is ...' so I remember you.")

    def special_input(self, raw):
        """Handle inputs that need extra logic (name, commands)."""
        low = raw.lower().strip().replace("what's", "what is").replace("whats", "what is")

        if "my name is" in low:
            self.name = low.split("my name is")[-1].strip().split()[0].capitalize()
            return f"Nice to meet you, {self.name}!"
        if low.startswith("call me "):
            self.name = low[8:].strip().split()[0].capitalize()
            return f"Okay, I'll call you {self.name}."
        if "what is my name" in low or "who am i" in low:
            if self.name != "friend":
                return f"You're {self.name}!"
            return "I don't know yet. Tell me with 'my name is ...'"
        if "my mood" in low or "how do i feel" in low:
            return f"You seemed {self.mood} earlier." if self.mood else "I haven't sensed your mood yet."
        if low in ("menu", "help", "options"):
            return self.menu()
        return None

    def reply(self, raw):
        self.turns += 1
        if not raw.strip():
            return "Say something, I'm listening!"

        special = self.special_input(raw)
        if special:
            return special

        words = fix_typos(tokenize(raw))
        sentence = " ".join(words)

        # Follow-up like "tell me more" / "another one" repeats the last topic
        if self.last_intent and any(w in FOLLOW_UPS for w in words):
            if INTENTS[self.last_intent].get("repeatable"):
                return self.build_reply(self.last_intent)

        scores = score_intents(words, sentence)
        if not scores:
            return random.choice(FALLBACKS)

        best = max(scores, key=scores.get)
        self.last_intent = best
        mood = INTENTS[best].get("mood")
        if mood:
            self.mood = mood
        return self.build_reply(best)

    def build_reply(self, intent):
        options = INTENTS[intent]["responses"]
        if len(options) > 1:  # avoid repeating the previous reply
            options = [r for r in options if r != self.last_response] or options
        response = random.choice(options)
        self.last_response = response
        if response == "MENU":
            return self.menu()
        if response == "TIME":
            return "It's " + datetime.now().strftime("%I:%M %p") + " right now."
        if response == "DATE":
            return "Today is " + datetime.now().strftime("%A, %d %B %Y") + "."
        return response.format(bot=BOT_NAME, name=self.name)

    def is_goodbye(self, raw):
        words = fix_typos(tokenize(raw))
        return any(w in INTENTS["bye"]["keywords"] for w in words)

class Deck:
    """Draws items in random order without repeating until all are used."""

    def __init__(self, items):
        self.items, self.pool = items, []

    def draw(self):
        if not self.pool:
            self.pool = random.sample(self.items, len(self.items))
        return self.pool.pop()


NEXT_QUESTIONS = Deck([
    "What's been the best part of your day?",
    "What are you into these days?",
    "Tell me something that made you smile recently.",
    "What would you like to talk about next?",
    "Anything exciting coming up for you?",
    "What's a small thing that makes you happy?",
])

NAME_BLOCKLIST = {"hi", "hello", "hey", "hola", "namaste", "bye", "exit", "quit", "help", "menu", "joke", "fact", "quote"}


REPEATABLE = ("joke", "fact", "quote")


def smooth_reply(bot, text):
    # "yes" after a joke / fact / quote means "give me another one"
    if text.lower() in ("yes", "yeah", "yep", "sure", "ok", "okay") and bot.last_intent in REPEATABLE:
        text = "another one"
    reply = bot.reply(text)
    if bot.last_intent in REPEATABLE and not bot.is_goodbye(text):
        return reply + " Want another one?"
    skip = reply in FALLBACKS or reply.startswith("I can talk about") or bot.is_goodbye(text)
    if "?" not in reply and not skip and random.random() < 0.6:
        reply += " " + NEXT_QUESTIONS.draw()
    return reply


# ---------------------------------------------------------------
# MAIN CHAT LOOP
# ---------------------------------------------------------------
def main():
    bot = ChatBot()
    header()
    show_bot("Hii! I'm Sparky. What's your name?")

    first, count = True, 0
    while True:
        text = ask()
        if text is None:
            break
        text = text.strip()
        if not text:
            continue
        show_user(text)
        count += 1

        # the very first answer is usually the user's name
        if first and len(text.split()) <= 2 and text.replace(" ", "").isalpha() \
                and text.lower() not in NAME_BLOCKLIST:
            text_for_bot = "my name is " + text.split()[-1]
        else:
            text_for_bot = text
        first = False

        show_bot(smooth_reply(bot, text_for_bot))
        if bot.is_goodbye(text):
            break

    out(color(SOFT) + f"Chat ended · {count} messages sent · {stamp()}".center(COLS) + RESET)


def opened_by_double_click():
    """True on Windows when the file was double-clicked (window would close at once)."""
    if os.name != "nt":
        return False
    try:
        import ctypes
        buf = (ctypes.c_uint * 4)()
        return ctypes.windll.kernel32.GetConsoleProcessList(buf, 4) <= 2
    except Exception:
        return False


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
    finally:
        if opened_by_double_click():
            input("\nPress Enter to close...")