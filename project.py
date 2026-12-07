"""The Blank Canvas - a story game made with pygame.

Edmund was torn away from his wife Rosalind by war. When he finally comes
home, she is gone and the garden she used to paint has lost all of its color.
Walk around the mansion, solve a puzzle in each room, and bring the colors
back. An aerial view of the garden fills with color as you find each one.
"""

import csv
import math
import os
import random
import sys

import pygame

# ---------------------------------------------------------------- constants
WIDTH, HEIGHT = 1000, 640
FPS = 60

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
CLUES_FILE = os.path.join(SRC_DIR, "clues.txt")
INVENTORY_FILE = os.path.join(SRC_DIR, "inventory.csv")
GARDEN_PNG = os.path.join(SRC_DIR, "garden.png")

PALETTE_COLORS = {
    "Red": (214, 48, 49),
    "Orange": (243, 140, 30),
    "Yellow": (250, 214, 60),
    "Green": (60, 170, 90),
    "Blue": (52, 120, 220),
    "Purple": (140, 80, 200),
}
COLOR_ORDER = list(PALETTE_COLORS)

# which items each room gives the player
ROOM_REWARDS = {
    "study": ["Red", "Her Letter"],
    "library": ["Yellow", "Brass Key"],
    "kitchen": ["Blue", "Paint Pot"],
    "gate": ["Green", "Silver Brush"],
    "atelier": ["Orange", "Purple"],
}

# mixing two paints makes a new one (used in the atelier)
MIXES = {
    frozenset(["Red", "Yellow"]): "Orange",
    frozenset(["Red", "Blue"]): "Purple",
    frozenset(["Yellow", "Blue"]): "Green",
}

BED_COLS, BED_ROWS = 10, 6

HALL = pygame.Rect(40, 80, 920, 500)
DOORS = [
    {"id": "study", "label": "Study", "rect": pygame.Rect(140, 80, 110, 32)},
    {"id": "library", "label": "Library", "rect": pygame.Rect(445, 80, 110, 32)},
    {"id": "kitchen", "label": "Kitchen", "rect": pygame.Rect(750, 80, 110, 32)},
    {"id": "atelier", "label": "Atelier", "rect": pygame.Rect(140, 548, 110, 32)},
    {"id": "garden", "label": "Garden", "rect": pygame.Rect(445, 548, 110, 32)},
    {"id": "gate", "label": "Gate", "rect": pygame.Rect(750, 548, 110, 32)},
]

BACK_RECT = pygame.Rect(20, 20, 110, 40)
MSG_RECT = pygame.Rect(60, 548, 880, 72)

STORY = [
    "Lord Edmund and Lady Rosalind lived in a grand mansion at the edge of the city. "
    "Every morning she painted in her garden, and every color she used bloomed there.",
    "Then the war came. Soldiers arrived at dawn and dragged Edmund away, because the "
    "army needed a diplomat far across the sea. There was no time to say goodbye.",
    "The borders closed and his letters never reached her. Rosalind waited at the "
    "window every day, and slowly she withered away.",
    "Years later Edmund was finally allowed home. The mansion was silent and covered in dust. "
    "He walked from room to room remembering her.",
    "He stumbled out into the garden where she used to paint. Every flower was gray. "
    "He decided to bring her colors back, one by one.",
]


# ------------------------------------------------------------ pure helpers
def lerp_color(a, b, t):
    """Blend color a into color b. t=0 gives a, t=1 gives b."""
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gray_of(color):
    """Return the gray version of a color."""
    g = int(0.3 * color[0] + 0.59 * color[1] + 0.11 * color[2])
    return (g, g, g)


def caesar_encode(text, shift):
    """Shift every letter forward (the cipher lab idea, using a string loop)."""
    result = ""
    for ch in text.upper():
        if ch.isalpha():
            result += chr((ord(ch) - 65 + shift) % 26 + 65)
        else:
            result += ch
    return result


def caesar_decode(text, shift):
    """Undo caesar_encode."""
    return caesar_encode(text, -shift)


def judge_rps(player, guard):
    """Rock paper scissors with art supplies. Returns win, lose or tie."""
    beats = {"Stone": "Shears", "Shears": "Canvas", "Canvas": "Stone"}
    if player == guard:
        return "tie"
    return "win" if beats[player] == guard else "lose"


def mix_colors(a, b):
    """Return the paint made by mixing a and b, or None for a muddy mess."""
    return MIXES.get(frozenset([a, b]))


def load_clues(path=CLUES_FILE):
    """Read clue templates from a text file, one per line."""
    try:
        with open(path, encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]
    except OSError:
        lines = []
    return lines or ["The key is hidden in the {color} book."]


def save_inventory(items, path=INVENTORY_FILE):
    """Save the player's items to a CSV file."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["item", "kind"])
        for name in items:
            kind = "color" if name in PALETTE_COLORS else "tool"
            writer.writerow([name, kind])


def load_inventory(path=INVENTORY_FILE):
    """Load saved items. Returns an empty list if there is no save."""
    items = []
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("item"):
                    items.append(row["item"])
    except OSError:
        pass
    return items


def assign_beds(rng):
    """Give each flower bed in the garden grid a color, shade and tilt."""
    cells = [(c, r) for c in range(BED_COLS) for r in range(BED_ROWS)]
    rng.shuffle(cells)
    beds = []
    for i, (col, row) in enumerate(cells):
        beds.append({
            "col": col,
            "row": row,
            "color": COLOR_ORDER[i % len(COLOR_ORDER)],
            "shade": rng.uniform(0.82, 1.1),
            "tilt": rng.uniform(0, math.pi),
        })
    return beds


def wrap_text(text, font, max_width):
    """Split text into lines that fit inside max_width pixels."""
    lines, line = [], ""
    for word in text.split():
        trial = (line + " " + word).strip()
        if font.size(trial)[0] <= max_width:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


# --------------------------------------------------------------- drawing
def draw_garden(surface, rect, beds, progress):
    """Draw the aerial garden. progress maps color name -> 0..1 (gray -> color)."""
    rect = pygame.Rect(rect)
    green_t = progress.get("Green", 0.0)
    blue_t = progress.get("Blue", 0.0)
    pygame.draw.rect(surface, lerp_color((70, 70, 70), (40, 105, 55), green_t), rect)
    pad = max(8, int(min(rect.w, rect.h) * 0.045))
    inner = rect.inflate(-pad * 2, -pad * 2)
    pygame.draw.rect(surface, lerp_color((105, 105, 105), (96, 160, 88), green_t), inner)
    cw, ch = inner.w / BED_COLS, inner.h / BED_ROWS
    for bed in beds:
        t = progress.get(bed["color"], 0.0)
        cell = pygame.Rect(int(inner.x + bed["col"] * cw + cw * 0.1),
                           int(inner.y + bed["row"] * ch + ch * 0.1),
                           int(cw * 0.8), int(ch * 0.8))
        pygame.draw.rect(surface, lerp_color((62, 62, 62), (98, 66, 45), t), cell, border_radius=5)
        real = tuple(min(255, int(c * bed["shade"])) for c in PALETTE_COLORS[bed["color"]])
        petal = lerp_color(gray_of(real), real, t)
        middle = lerp_color((200, 200, 200), (255, 232, 130), t)
        cx, cy = cell.center
        pr = min(cw, ch) * 0.13
        for k in range(6):
            a = k * math.pi / 3 + bed["tilt"]
            pygame.draw.circle(surface, petal,
                               (int(cx + math.cos(a) * pr * 1.15), int(cy + math.sin(a) * pr * 1.15)),
                               max(2, int(pr)))
        pygame.draw.circle(surface, middle, (cx, cy), max(2, int(pr * 0.7)))
    # fountain where the paths cross
    fx, fy = int(inner.x + 5 * cw), int(inner.y + 3 * ch)
    radius = int(min(cw, ch) * 0.34)
    pygame.draw.circle(surface, lerp_color((150, 150, 150), (185, 170, 150), blue_t), (fx, fy), radius + 4)
    pygame.draw.circle(surface, lerp_color((120, 120, 120), (80, 165, 235), blue_t), (fx, fy), radius)
    pygame.draw.circle(surface, lerp_color((170, 170, 170), (215, 240, 255), blue_t), (fx, fy), max(3, radius // 3))


def draw_person(surface, x, y, coat, scale=1.0, hat=False, dress=False):
    """Little top-down-ish person made from shapes. (x, y) is the feet."""
    w, h = int(26 * scale), int(34 * scale)
    body = pygame.Rect(x - w // 2, y - h, w, h)
    if dress:
        pygame.draw.polygon(surface, coat, [(x, y - h), (x - w // 2 - 4, y), (x + w // 2 + 4, y)])
    else:
        pygame.draw.rect(surface, coat, body, border_radius=5)
    pygame.draw.circle(surface, (235, 205, 175), (x, y - h - int(8 * scale)), int(9 * scale))
    if hat:
        pygame.draw.rect(surface, (30, 30, 35), (x - int(10 * scale), y - h - int(20 * scale), int(20 * scale), int(8 * scale)))


def draw_story_art(surface, idx, t, beds):
    """Picture for each story slide (top part of the screen)."""
    art = pygame.Rect(0, 0, WIDTH, 400)
    if idx == 0:
        pygame.draw.rect(surface, (190, 225, 245), art)
        draw_garden(surface, pygame.Rect(120, 30, 760, 330), beds, {n: 1.0 for n in COLOR_ORDER})
        draw_person(surface, 450, 395, (50, 70, 120), 1.6, hat=True)
        draw_person(surface, 540, 395, (230, 130, 160), 1.6, dress=True)
    elif idx == 1:
        pygame.draw.rect(surface, (70, 35, 45), art)
        pygame.draw.circle(surface, (230, 120, 70), (820, 120), 60)
        pygame.draw.rect(surface, (45, 25, 30), (0, 330, WIDTH, 70))
        draw_person(surface, 480, 360, (50, 70, 120), 1.7, hat=True)
        for sx in (390, 570, 640):
            draw_person(surface, sx, 365, (25, 25, 30), 1.7, hat=True)
            pygame.draw.line(surface, (90, 90, 95), (sx + 14, 250), (sx + 14, 360), 4)
        draw_person(surface, 230, 360, (230, 130, 160), 1.7, dress=True)
        pygame.draw.line(surface, (235, 205, 175), (250, 300), (330, 295), 4)
    elif idx == 2:
        pygame.draw.rect(surface, (75, 78, 88), art)
        window = pygame.Rect(330, 40, 340, 270)
        pygame.draw.rect(surface, (120, 130, 150), window)
        for i in range(34):
            rx = window.x + (i * 37 + int(t * 220)) % window.w
            ry = window.y + (i * 61 + int(t * 380)) % window.h
            pygame.draw.line(surface, (190, 200, 220), (rx, ry), (rx - 3, ry + 12), 1)
        pygame.draw.rect(surface, (50, 50, 55), window, 8)
        pygame.draw.line(surface, (50, 50, 55), (window.centerx, window.y), (window.centerx, window.bottom), 6)
        draw_person(surface, 500, 380, (150, 150, 160), 1.8, dress=True)
        for i in range(6):
            pygame.draw.rect(surface, (225, 225, 220), (90 + i * 6, 360 - i * 9, 80, 12))
        pygame.draw.line(surface, (90, 100, 90), (820, 370), (820, 300), 5)
        pygame.draw.circle(surface, (130, 130, 130), (835, 305), 14)
    elif idx == 3:
        pygame.draw.rect(surface, (95, 95, 100), art)
        pygame.draw.rect(surface, (150, 150, 150), (250, 150, 500, 250))
        pygame.draw.polygon(surface, (80, 80, 85), [(230, 150), (500, 40), (770, 150)])
        for wx in (290, 420, 580, 670):
            pygame.draw.rect(surface, (60, 60, 65), (wx, 190, 50, 70))
        pygame.draw.rect(surface, (50, 40, 35), (470, 290, 60, 110))
        draw_person(surface, 430, 398, (50, 70, 120), 1.4, hat=True)
        for i in range(40):
            dx = (i * 97 + int(t * 25) * (1 + i % 3)) % WIDTH
            dy = (i * 53 + int(t * 14)) % 400
            pygame.draw.circle(surface, (200, 200, 200), (dx, dy), 2)
    else:
        draw_garden(surface, pygame.Rect(120, 30, 760, 330), beds, {})
        draw_person(surface, 500, 398, (50, 70, 120), 1.6, hat=True)


# ------------------------------------------------------------------ game
class Game:
    def __init__(self, screen):
        self.screen = screen
        self.fonts = {}
        self.beds = assign_beds(random.Random(7))
        self.clue_templates = load_clues()
        self.progress = {name: 0.0 for name in COLOR_ORDER}
        self.items = []
        self.state = "title"
        self.t = 0.0
        self.slide = 0
        self.player = pygame.Rect(480, 320, 26, 34)
        self.msg = ""
        self.msg_timer = 0.0
        self.dust = [[random.uniform(0, WIDTH), random.uniform(HALL.top, HALL.bottom),
                      random.uniform(5, 18)] for _ in range(45)]
        self.end_t = 0.0
        self.saved = len(load_inventory()) > 0

    # ---- small helpers
    def font(self, size):
        if size not in self.fonts:
            self.fonts[size] = pygame.font.Font(None, size)
        return self.fonts[size]

    def text(self, s, size, pos, color=(240, 240, 240), center=False):
        img = self.font(size).render(s, True, color)
        rect = img.get_rect(center=pos) if center else img.get_rect(topleft=pos)
        self.screen.blit(img, rect)
        return rect

    def paragraph(self, s, size, rect, color=(240, 240, 240), line_gap=4):
        f = self.font(size)
        y = rect.y
        for line in wrap_text(s, f, rect.w):
            self.screen.blit(f.render(line, True, color), (rect.x, y))
            y += f.get_height() + line_gap

    def button(self, rect, label, enabled=True):
        hover = rect.collidepoint(pygame.mouse.get_pos()) and enabled
        base = (92, 80, 120) if enabled else (70, 70, 75)
        pygame.draw.rect(self.screen, (130, 115, 170) if hover else base, rect, border_radius=10)
        pygame.draw.rect(self.screen, (230, 225, 245), rect, 2, border_radius=10)
        self.text(label, 30, rect.center, center=True)

    def say(self, message, seconds=4.0):
        self.msg = message
        self.msg_timer = seconds

    def has(self, name):
        return name in self.items

    def room_done(self, room):
        return all(self.has(item) for item in ROOM_REWARDS[room])

    def all_colors(self):
        return all(self.has(c) for c in COLOR_ORDER)

    def give(self, names):
        for name in names:
            if name not in self.items:
                self.items.append(name)
        save_inventory(self.items)
        self.saved = True

    def reset_game(self):
        self.items = []
        self.progress = {name: 0.0 for name in COLOR_ORDER}
        self.slide = 0
        self.player.topleft = (480, 320)
        self.msg = ""

    def go_back_pressed(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return True
        return event.type == pygame.MOUSEBUTTONDOWN and BACK_RECT.collidepoint(event.pos)

    def finish_room(self, room, message):
        self.give(ROOM_REWARDS[room])
        self.state = "hub"
        self.say(message, 6.0)

    # ---- main loop hooks
    def handle_event(self, event):
        getattr(self, "on_" + self.state)(event)

    def update(self, dt):
        self.t += dt
        if self.msg_timer > 0:
            self.msg_timer -= dt
        for name in COLOR_ORDER:
            target = 1.0 if self.has(name) else 0.0
            cur = self.progress[name]
            step = dt * 0.55
            self.progress[name] = min(target, cur + step) if cur < target else max(target, cur - step)
        fn = getattr(self, "update_" + self.state, None)
        if fn:
            fn(dt)

    def draw(self):
        getattr(self, "draw_" + self.state)()

    # ================================================================ title
    def title_buttons(self):
        return {
            "new": pygame.Rect(380, 380, 240, 54),
            "continue": pygame.Rect(380, 450, 240, 54),
            "quit": pygame.Rect(380, 520, 240, 54),
        }

    def on_title(self, event):
        if event.type != pygame.MOUSEBUTTONDOWN:
            return
        btns = self.title_buttons()
        if btns["new"].collidepoint(event.pos):
            self.reset_game()
            save_inventory([])
            self.state = "intro"
        elif btns["continue"].collidepoint(event.pos) and self.saved:
            self.reset_game()
            self.items = load_inventory()
            for name in COLOR_ORDER:
                self.progress[name] = 1.0 if self.has(name) else 0.0
            self.state = "hub"
            self.say("Welcome back, Edmund.")
        elif btns["quit"].collidepoint(event.pos):
            pygame.event.post(pygame.event.Event(pygame.QUIT))

    def draw_title(self):
        self.screen.fill((35, 33, 42))
        wave = (math.sin(self.t * 0.6) + 1) / 2 * 0.25
        draw_garden(self.screen, pygame.Rect(120, 20, 760, 290), self.beds,
                    {n: wave * (i % 2) for i, n in enumerate(COLOR_ORDER)})
        self.text("The Blank Canvas", 80, (WIDTH // 2, 340), (245, 240, 230), center=True)
        btns = self.title_buttons()
        self.button(btns["new"], "New Game")
        self.button(btns["continue"], "Continue", enabled=self.saved)
        self.button(btns["quit"], "Quit")

    # ================================================================ intro
    def on_intro(self, event):
        advance = (event.type == pygame.MOUSEBUTTONDOWN) or (
            event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN))
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.slide = len(STORY)
            advance = True
        if advance:
            self.slide += 1
            if self.slide >= len(STORY):
                self.state = "hub"
                self.say("Use the arrow keys or WASD to walk. Press E at a door.", 7.0)

    def draw_intro(self):
        self.screen.fill((20, 18, 25))
        draw_story_art(self.screen, self.slide, self.t, self.beds)
        self.paragraph(STORY[self.slide], 34, pygame.Rect(70, 425, 860, 150))
        for i in range(len(STORY)):
            col = (240, 240, 240) if i == self.slide else (90, 90, 100)
            pygame.draw.circle(self.screen, col, (WIDTH // 2 - 40 + i * 20, 612), 5)
        hint = self.font(24).render("Click or press Space to continue  (Esc skips)", True, (160, 160, 170))
        self.screen.blit(hint, (WIDTH - hint.get_width() - 20, 602))

    # ================================================================== hub
    def near_door(self):
        for door in DOORS:
            dx = self.player.centerx - door["rect"].centerx
            dy = self.player.centery - door["rect"].centery
            if math.hypot(dx, dy) < 80:
                return door
        return None

    def on_hub(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN):
            door = self.near_door()
            if door:
                self.open_door(door["id"])
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.state = "title"

    def open_door(self, room):
        if room == "garden":
            if self.all_colors():
                self.start_ending()
            else:
                self.state = "garden"
            return
        if self.room_done(room):
            self.say("There is nothing left for you here.")
            return
        if room == "gate" and not self.has("Brass Key"):
            self.say("The gate is locked. Maybe there is a key in the library.")
            return
        if room == "atelier" and not all(self.has(c) for c in ("Red", "Yellow", "Blue")):
            self.say("Her mixing table needs red, yellow and blue paint first.")
            return
        getattr(self, "enter_" + room)()

    def update_hub(self, dt):
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        dy = (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w])
        speed = 280 * dt
        self.player.x += int(dx * speed)
        self.player.y += int(dy * speed)
        self.player.clamp_ip(HALL)
        for d in self.dust:
            d[1] -= d[2] * dt
            if d[1] < HALL.top:
                d[1] = HALL.bottom
                d[0] = random.uniform(HALL.left, HALL.right)

    def draw_hud(self):
        pygame.draw.rect(self.screen, (28, 26, 34), (0, 0, WIDTH, 72))
        self.text("Colors", 24, (20, 10), (180, 180, 190))
        for i, name in enumerate(COLOR_ORDER):
            c = (28 + i * 40 + 30, 44)
            if self.has(name):
                pygame.draw.circle(self.screen, PALETTE_COLORS[name], c, 14)
            else:
                pygame.draw.circle(self.screen, (80, 80, 85), c, 14, 2)
        tools = [i for i in self.items if i not in PALETTE_COLORS]
        self.text("Items: " + (", ".join(tools) if tools else "none yet"), 24, (330, 30), (200, 200, 210))
        mini = pygame.Rect(840, 6, 140, 60)
        draw_garden(self.screen, mini, self.beds, self.progress)

    def draw_hub(self):
        self.screen.fill((24, 22, 28))
        pygame.draw.rect(self.screen, (60, 55, 52), HALL.inflate(16, 16), border_radius=6)
        for tx in range(HALL.left, HALL.right, 46):
            for ty in range(HALL.top, HALL.bottom, 46):
                shade = 112 if ((tx // 46 + ty // 46) % 2) else 100
                pygame.draw.rect(self.screen, (shade, shade - 4, shade - 8), (tx, ty, 46, 46))
        pygame.draw.ellipse(self.screen, (95, 70, 75), (300, 200, 400, 200))
        pygame.draw.ellipse(self.screen, (120, 90, 95), (330, 225, 340, 150), 4)
        for d in self.dust:
            pygame.draw.circle(self.screen, (190, 190, 185), (int(d[0]), int(d[1])), 2)
        near = self.near_door()
        for door in DOORS:
            r = door["rect"]
            done = door["id"] in ROOM_REWARDS and self.room_done(door["id"])
            base = (90, 62, 40)
            if door["id"] == "garden":
                base = lerp_color((90, 90, 90), (70, 150, 80), sum(self.progress.values()) / 6)
            if done:
                base = (70, 110, 70)
            pygame.draw.rect(self.screen, base, r, border_radius=4)
            pygame.draw.rect(self.screen, (230, 220, 200) if door is near else (30, 25, 20), r, 3, border_radius=4)
            ty = r.bottom + 14 if r.y < 300 else r.y - 14
            self.text(door["label"], 26, (r.centerx, ty), (235, 230, 220), center=True)
        # Edmund
        px, py = self.player.midbottom
        draw_person(self.screen, px, py, (50, 70, 120), 1.0, hat=True)
        self.draw_hud()
        pygame.draw.rect(self.screen, (28, 26, 34), (0, 596, WIDTH, 44))
        if self.msg_timer > 0:
            self.text(self.msg, 28, (WIDTH // 2, 618), (255, 240, 200), center=True)
        elif near:
            self.text("Press E to enter: " + near["label"], 28, (WIDTH // 2, 618), (230, 230, 240), center=True)
        else:
            self.text("Walk with arrow keys / WASD", 26, (WIDTH // 2, 618), (140, 140, 150), center=True)

    # ============================================================== helpers
    def draw_room_frame(self, title, wall, floor):
        self.screen.fill(wall)
        pygame.draw.rect(self.screen, floor, (0, 470, WIDTH, 170))
        self.button(BACK_RECT, "Back")
        self.text(title, 48, (WIDTH // 2, 40), (245, 240, 230), center=True)

    def draw_message_panel(self):
        pygame.draw.rect(self.screen, (20, 18, 25), MSG_RECT, border_radius=10)
        pygame.draw.rect(self.screen, (200, 195, 215), MSG_RECT, 2, border_radius=10)
        self.paragraph(self.msg, 28, MSG_RECT.inflate(-24, -16))

    # =============================================================== study
    def enter_study(self):
        self.word = random.choice(["HEART", "ROSES", "PAINT", "GARDEN", "LOVE", "BLOOM", "WAIT"])
        self.shift = random.randint(2, 6)
        self.cipher = caesar_encode(self.word, self.shift)
        self.typed = ""
        self.msg = "Her last letter is in code. Find each coded letter in the top row and read the real letter below it."
        self.state = "study"

    def study_buttons(self):
        return pygame.Rect(430, 470, 140, 50)

    def submit_study(self):
        if self.typed == self.word:
            self.finish_room("study", "The letter reads: " + self.word + ". Red spills out of the page. You found Red!")
        else:
            self.typed = ""
            self.msg = "That is not what she wrote. Check the shift again."

    def on_study(self, event):
        if self.go_back_pressed(event):
            self.state = "hub"
        elif event.type == pygame.MOUSEBUTTONDOWN and self.study_buttons().collidepoint(event.pos):
            self.submit_study()
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                self.submit_study()
            elif event.key == pygame.K_BACKSPACE:
                self.typed = self.typed[:-1]
            elif event.unicode.isalpha() and len(self.typed) < 10:
                self.typed += event.unicode.upper()

    def draw_study(self):
        self.draw_room_frame("The Study", (62, 48, 44), (88, 62, 44))
        pygame.draw.rect(self.screen, (235, 225, 195), (180, 90, 640, 130), border_radius=6)
        self.text("Her letter (in code):", 28, (WIDTH // 2, 112), (90, 70, 50), center=True)
        self.text(self.cipher, 72, (WIDTH // 2, 168), (60, 30, 30), center=True)
        self.text("Every letter was pushed %d places forward." % self.shift, 26, (WIDTH // 2, 205), (90, 70, 50), center=True)
        self.text("Coded", 22, (50, 262), (220, 200, 180))
        self.text("Real", 22, (50, 312), (220, 200, 180))
        for i in range(26):
            x = 120 + i * 29
            coded = chr((i + self.shift) % 26 + 65)
            self.text(coded, 30, (x, 275), (255, 220, 150), center=True)
            self.text(chr(i + 65), 30, (x, 325), (200, 230, 255), center=True)
        box = pygame.Rect(300, 380, 400, 60)
        pygame.draw.rect(self.screen, (30, 25, 25), box, border_radius=8)
        pygame.draw.rect(self.screen, (230, 220, 200), box, 2, border_radius=8)
        cursor = "_" if int(self.t * 2) % 2 == 0 else " "
        self.text(self.typed + cursor, 48, box.center, center=True)
        self.button(self.study_buttons(), "Read it")
        self.draw_message_panel()

    # ============================================================== library
    def enter_library(self):
        names = [("Brown", (120, 80, 50)), ("Teal", (40, 120, 120)), ("Maroon", (110, 30, 50)),
                 ("Navy", (35, 50, 110)), ("Olive", (110, 115, 50))]
        random.shuffle(names)
        self.books = []
        for i, (name, rgb) in enumerate(names):
            h = random.randint(190, 230)
            self.books.append({"name": name, "rgb": rgb,
                               "rect": pygame.Rect(150 + i * 150, 440 - h, 95, h)})
        self.target = random.randrange(len(self.books))
        template = random.choice(self.clue_templates)
        self.clue = template.format(color=self.books[self.target]["name"])
        self.msg = self.clue
        self.state = "library"

    def on_library(self, event):
        if self.go_back_pressed(event):
            self.state = "hub"
        elif event.type == pygame.MOUSEBUTTONDOWN:
            for i, book in enumerate(self.books):
                if book["rect"].collidepoint(event.pos):
                    if i == self.target:
                        self.finish_room("library", "A brass key and a splash of yellow fall out. You found Yellow and the Brass Key!")
                    else:
                        self.msg = "Just dust and old pages. Her clue: " + self.clue

    def draw_library(self):
        self.draw_room_frame("The Library", (48, 40, 52), (70, 50, 45))
        for y in (200, 330, 440):
            pygame.draw.rect(self.screen, (95, 65, 45), (110, y, 780, 14))
        for i, book in enumerate(self.books):
            r = book["rect"]
            hover = r.collidepoint(pygame.mouse.get_pos())
            draw_r = r.move(0, -8) if hover else r
            pygame.draw.rect(self.screen, book["rgb"], draw_r, border_radius=4)
            pygame.draw.rect(self.screen, (230, 210, 150), (draw_r.x, draw_r.y + 20, draw_r.w, 6))
            pygame.draw.rect(self.screen, (230, 210, 150), (draw_r.x, draw_r.bottom - 26, draw_r.w, 6))
            self.text(book["name"], 24, (draw_r.centerx, draw_r.bottom + 28), (235, 230, 220), center=True)
        self.draw_message_panel()

    # ============================================================== kitchen
    POT_COLORS = [(214, 70, 70), (60, 120, 220), (240, 205, 70), (70, 175, 100)]

    def enter_kitchen(self):
        self.seq = [random.randrange(4) for _ in range(4)]
        self.phase = "show"
        self.show_i = 0
        self.show_t = 0.0
        self.input_i = 0
        self.flash = -1
        self.flash_t = 0.0
        self.msg = "Watch the paint pots light up, then repeat the pattern."
        self.state = "kitchen"

    def pot_rect(self, i):
        return pygame.Rect(130 + i * 200, 250, 150, 150)

    def update_kitchen(self, dt):
        if self.flash_t > 0:
            self.flash_t -= dt
            if self.flash_t <= 0:
                self.flash = -1
        if self.phase == "show":
            self.show_t += dt
            if self.show_t > 1.0:
                self.show_t = 0.0
                if self.show_i < len(self.seq):
                    self.flash, self.flash_t = self.seq[self.show_i], 0.6
                    self.show_i += 1
                else:
                    self.phase = "input"
                    self.msg = "Your turn! Click the pots in the same order."

    def on_kitchen(self, event):
        if self.go_back_pressed(event):
            self.state = "hub"
        elif event.type == pygame.MOUSEBUTTONDOWN and self.phase == "input":
            for i in range(4):
                if self.pot_rect(i).collidepoint(event.pos):
                    self.flash, self.flash_t = i, 0.3
                    if i == self.seq[self.input_i]:
                        self.input_i += 1
                        if self.input_i == len(self.seq):
                            self.finish_room("kitchen", "The pots ring like bells and a deep Blue pours out. You found Blue!")
                    else:
                        self.enter_kitchen()
                        self.msg = "Wrong pot! The pattern starts over. Watch closely."

    def draw_kitchen(self):
        self.draw_room_frame("The Kitchen", (70, 66, 62), (84, 78, 70))
        pygame.draw.rect(self.screen, (110, 100, 92), (80, 410, 840, 60), border_radius=6)
        for i in range(4):
            r = self.pot_rect(i)
            lit = self.flash == i
            col = self.POT_COLORS[i] if lit else lerp_color(self.POT_COLORS[i], (60, 60, 60), 0.6)
            pygame.draw.ellipse(self.screen, (40, 40, 45), r.inflate(14, 14))
            pygame.draw.ellipse(self.screen, col, r)
            if lit:
                pygame.draw.ellipse(self.screen, (255, 255, 255), r, 4)
        if self.phase == "input":
            for i in range(len(self.seq)):
                c = (120, 220, 140) if i < self.input_i else (110, 110, 115)
                pygame.draw.circle(self.screen, c, (WIDTH // 2 - 45 + i * 30, 120), 10)
        self.draw_message_panel()

    # ================================================================= gate
    RPS_CHOICES = ["Stone", "Canvas", "Shears"]

    def enter_gate(self):
        self.score = [0, 0]
        self.last = ""
        self.msg = "The guard blocks the road. Beat him two rounds out of three. Stone breaks Shears, Shears cut Canvas, Canvas wraps Stone."
        self.state = "gate"

    def rps_rect(self, i):
        return pygame.Rect(170 + i * 220, 440, 190, 60)

    def on_gate(self, event):
        if self.go_back_pressed(event):
            self.state = "hub"
        elif event.type == pygame.MOUSEBUTTONDOWN:
            for i, choice in enumerate(self.RPS_CHOICES):
                if self.rps_rect(i).collidepoint(event.pos):
                    self.play_round(choice)

    def play_round(self, choice):
        guard = random.choice(self.RPS_CHOICES)
        result = judge_rps(choice, guard)
        if result == "win":
            self.score[0] += 1
        elif result == "lose":
            self.score[1] += 1
        self.last = "You: %s   Guard: %s   -> %s" % (choice, guard, result.upper())
        if self.score[0] == 2:
            self.finish_room("gate", "The guard steps aside and a green glow spills from the road. You found Green!")
        elif self.score[1] == 2:
            self.score = [0, 0]
            self.msg = "The guard laughs and resets the match. Try again!"
        else:
            self.msg = self.last

    def draw_gate(self):
        self.draw_room_frame("The Gate", (30, 34, 56), (45, 55, 45))
        pygame.draw.circle(self.screen, (230, 230, 210), (860, 120), 38)
        for x in range(200, 820, 50):
            pygame.draw.rect(self.screen, (25, 25, 30), (x, 120, 10, 330))
            pygame.draw.polygon(self.screen, (25, 25, 30), [(x - 4, 120), (x + 5, 100), (x + 14, 120)])
        pygame.draw.rect(self.screen, (25, 25, 30), (200, 220, 620, 10))
        draw_person(self.screen, 500, 440, (60, 60, 70), 2.6, hat=True)
        pygame.draw.line(self.screen, (150, 150, 155), (545, 280), (545, 440), 5)
        self.text("You %d  -  %d Guard" % tuple(self.score), 36, (WIDTH // 2, 95), (240, 240, 240), center=True)
        for i, choice in enumerate(self.RPS_CHOICES):
            self.button(self.rps_rect(i), choice)
        self.draw_message_panel()

    # ============================================================== atelier
    def enter_atelier(self):
        self.slots = []
        self.mix_result = ""
        self.mix_timer = 0.0
        self.msg = "Rosalind's mixing table. Click two paints to blend them. Make Orange and Purple."
        self.state = "atelier"

    def paint_rect(self, i):
        return pygame.Rect(190 + i * 220, 400, 120, 90)

    def update_atelier(self, dt):
        if self.mix_timer > 0:
            self.mix_timer -= dt
            if self.mix_timer <= 0:
                self.slots = []
                self.mix_result = ""

    def on_atelier(self, event):
        if self.go_back_pressed(event):
            self.state = "hub"
        elif event.type == pygame.MOUSEBUTTONDOWN and self.mix_timer <= 0:
            for i, name in enumerate(["Red", "Yellow", "Blue"]):
                if self.paint_rect(i).collidepoint(event.pos):
                    self.slots.append(name)
            if len(self.slots) == 2:
                self.resolve_mix()

    def resolve_mix(self):
        result = mix_colors(self.slots[0], self.slots[1])
        self.mix_timer = 1.4
        if result is None:
            self.mix_result = ""
            self.msg = "That turned muddy brown. Try two different paints."
        elif result in ("Orange", "Purple") and not self.has(result):
            self.mix_result = result
            self.give([result])
            self.msg = "You made %s!" % result
            if self.room_done("atelier"):
                self.finish_room("atelier", "Rosalind's last two colors are yours. Now go back to the garden.")
        else:
            self.mix_result = result
            self.msg = "You already have %s." % result

    def draw_atelier(self):
        self.draw_room_frame("The Atelier", (90, 82, 92), (110, 92, 80))
        pygame.draw.rect(self.screen, (150, 120, 85), (360, 130, 280, 200), border_radius=6)
        pygame.draw.rect(self.screen, (240, 235, 225), (380, 150, 240, 160))
        pygame.draw.line(self.screen, (110, 80, 55), (430, 330), (400, 460), 8)
        pygame.draw.line(self.screen, (110, 80, 55), (570, 330), (600, 460), 8)
        for i, name in enumerate(["Red", "Yellow", "Blue"]):
            r = self.paint_rect(i)
            pygame.draw.ellipse(self.screen, (60, 45, 40), r.inflate(10, 10))
            pygame.draw.ellipse(self.screen, PALETTE_COLORS[name], r)
            self.text(name, 24, (r.centerx, r.bottom + 22), (240, 240, 240), center=True)
        for k, slot in enumerate(self.slots):
            pygame.draw.circle(self.screen, PALETTE_COLORS[slot], (445 + k * 110, 230), 38)
        if self.mix_result:
            pygame.draw.circle(self.screen, PALETTE_COLORS[self.mix_result], (500, 230), 50)
        self.text("Make:", 26, (820, 120), (240, 240, 240))
        for k, name in enumerate(["Orange", "Purple"]):
            c = PALETTE_COLORS[name]
            pygame.draw.circle(self.screen, c if self.has(name) else gray_of(c), (840, 175 + k * 55), 20)
            self.text("done" if self.has(name) else name, 22, (870, 167 + k * 55), (220, 220, 225))
        self.draw_message_panel()

    # =============================================================== garden
    def on_garden(self, event):
        if self.go_back_pressed(event):
            self.state = "hub"

    def draw_garden_view(self, title):
        self.screen.fill((24, 22, 28))
        draw_garden(self.screen, pygame.Rect(40, 80, 920, 500), self.beds, self.progress)
        self.button(BACK_RECT, "Back")
        self.text(title, 44, (WIDTH // 2, 40), (245, 240, 230), center=True)

    def draw_garden(self):
        found = sum(1 for c in COLOR_ORDER if self.has(c))
        self.draw_garden_view("Rosalind's Garden: %d / 6 colors restored" % found)
        self.text("Find every color to finish the garden.", 28, (WIDTH // 2, 612), (200, 200, 210), center=True)

    # =============================================================== ending
    def start_ending(self):
        self.end_t = 0.0
        full = pygame.Surface((920, 500))
        draw_garden(full, full.get_rect(), self.beds, {n: 1.0 for n in COLOR_ORDER})
        pygame.image.save(full, GARDEN_PNG)
        self.state = "ending"

    def on_ending(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
            self.reset_game()
            save_inventory([])
            self.state = "title"
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            pygame.event.post(pygame.event.Event(pygame.QUIT))

    def update_ending(self, dt):
        self.end_t += dt

    def draw_ending(self):
        self.draw_garden_view("The garden blooms again")
        lines = [
            "Color rushed back into the garden, bed by bed.",
            "Edmund knelt where Rosalind used to paint and finally let himself cry.",
            "She was gone, but everything she loved was blooming again.",
        ]
        overlay = pygame.Surface((WIDTH, 160), pygame.SRCALPHA)
        alpha = int(min(1.0, self.end_t / 3.0) * 200)
        overlay.fill((10, 8, 14, alpha))
        self.screen.blit(overlay, (0, 480))
        for i, line in enumerate(lines):
            a = min(1.0, max(0.0, (self.end_t - 1 - i * 1.5) / 1.2))
            col = lerp_color((10, 8, 14), (245, 240, 230), a)
            self.text(line, 30, (WIDTH // 2, 505 + i * 32), col, center=True)
        if self.end_t > 7:
            self.text("Press R to play again, Esc to quit", 24, (WIDTH // 2, 618), (170, 170, 180), center=True)


def main():
    pygame.init()
    pygame.display.set_caption("The Blank Canvas")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    game = Game(screen)
    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            else:
                game.handle_event(event)
        game.update(dt)
        game.draw()
        pygame.display.flip()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
