import pygame as pg
from settings import *

# the menus and screens: the title screen, settings, rules, the pause menu, and
# the screens for dying, finishing a level, and beating the game.
# they all use one Menu class: a title, some lines of text, and a list of options.
# options can be picked with the arrow keys (or w/s) and enter, or with the mouse

class Option:
# one row of a menu.
#   text: what the row says
#   value: what the menu returns when this row is picked (None = the menu
#          stays open, which is for rows that change a setting)
#   adjust: a function that is called with -1 or 1 when left/right is pressed
#           (or when the row is picked), for rows that change a setting
#   show: a function that returns the current setting to show next to the text
    def __init__(self, text, value=None, adjust=None, show=None):
        self.text = text
        self.value = value
        self.adjust = adjust
        self.show = show
        self.rect = pg.Rect(0, 0, 0, 0)
    def label(self):
        if self.show:
            return f"{self.text}:  < {self.show()} >"
        return self.text

class Menu:
    def __init__(self, game, title, options, lines=None, escape=None, snapshot=False, subtitle=None):
        self.game = game
        self.title = title
        self.subtitle = subtitle
        self.options = options
        # lines of text under the title: (text, color) or (text, color, size)
        self.lines = lines or []
        # what pressing escape returns (None = escape does nothing)
        self.escape = escape
        # if True, the menu is drawn over a dimmed copy of whatever was on
        # the screen (used for pausing and for dying)
        self.background = game.screen.copy() if snapshot else None
        self.selected = 0

    def run(self):
        game = self.game
        while game.running:
            game.clock.tick(FPS)
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    game.running = False
                    return "quit"
                if event.type == pg.KEYDOWN:
                    result = self.key_pressed(event.key)
                    if result is not None:
                        return result
                if event.type == pg.MOUSEMOTION:
                    # the option that the mouse is over gets selected
                    for i, option in enumerate(self.options):
                        if option.rect.collidepoint(event.pos):
                            self.selected = i
                if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                    for i, option in enumerate(self.options):
                        if option.rect.collidepoint(event.pos):
                            self.selected = i
                            result = self.choose()
                            if result is not None:
                                return result
            self.draw()
        return "quit"

    def key_pressed(self, key):
        if key in (pg.K_UP, pg.K_w):
            self.selected = (self.selected - 1) % len(self.options)
        elif key in (pg.K_DOWN, pg.K_s):
            self.selected = (self.selected + 1) % len(self.options)
        elif key in (pg.K_LEFT, pg.K_a):
            option = self.options[self.selected]
            if option.adjust:
                option.adjust(-1)
        elif key in (pg.K_RIGHT, pg.K_d):
            option = self.options[self.selected]
            if option.adjust:
                option.adjust(1)
        elif key in (pg.K_RETURN, pg.K_SPACE, pg.K_e):
            return self.choose()
        elif key == pg.K_ESCAPE:
            return self.escape
        return None

    def choose(self):
        # picks the selected option: returns its value, or for a setting,
        # changes it and keeps the menu open
        option = self.options[self.selected]
        if option.adjust:
            option.adjust(1)
        return option.value

    def draw_background(self):
        game = self.game
        screen = game.screen
        if self.background:
            screen.blit(self.background, (0, 0))
            # dims it
            dim = pg.Surface((WIDTH, SCREEN_HEIGHT), pg.SRCALPHA)
            dim.fill((10, 8, 20, 190))
            screen.blit(dim, (0, 0))
        else:
            # tiles of the floor across the whole screen, dimmed
            floors = [game.sheet.get("floor_a"), game.sheet.get("floor_b")]
            for row in range(SCREEN_HEIGHT // TILESIZE + 1):
                for col in range(COLS):
                    screen.blit(floors[(row + col) % 2], (col*TILESIZE, row*TILESIZE))
            dim = pg.Surface((WIDTH, SCREEN_HEIGHT), pg.SRCALPHA)
            dim.fill((10, 8, 20, 120))
            screen.blit(dim, (0, 0))

    def draw(self):
        game = self.game
        screen = game.screen
        self.draw_background()
        # works out how tall everything is so that it can be centered
        title_height = 80
        subtitle_height = 36 if self.subtitle else 0
        line_height = sum((line[2] if len(line) > 2 else 24) + 8 for line in self.lines)
        option_height, option_gap = 48, 12
        options_height = len(self.options) * (option_height + option_gap)
        total = title_height + subtitle_height + line_height + options_height
        y = max(24, (SCREEN_HEIGHT - total) // 2)
        # a panel behind it all
        panel = pg.Rect(WIDTH//2 - 330, y - 20, 660, total + 40)
        pg.draw.rect(screen, PANEL_COLOR, panel, border_radius=14)
        pg.draw.rect(screen, HUD_LINE, panel, 3, border_radius=14)
        # the title (with a shadow)
        game.draw_text(self.title, 60, BLACK, WIDTH//2 + 3, y + 3)
        game.draw_text(self.title, 60, YELLOW, WIDTH//2, y)
        y += title_height
        if self.subtitle:
            game.draw_text(self.subtitle, 24, GRAY, WIDTH//2, y)
            y += subtitle_height
        for line in self.lines:
            size = line[2] if len(line) > 2 else 24
            game.draw_text(line[0], size, line[1], WIDTH//2, y)
            y += size + 8
        y += 6
        # the options
        for i, option in enumerate(self.options):
            option.rect = pg.Rect(WIDTH//2 - 240, y, 480, option_height)
            selected = (i == self.selected)
            pg.draw.rect(screen, (74, 66, 112) if selected else (46, 42, 68), option.rect, border_radius=10)
            pg.draw.rect(screen, YELLOW if selected else HUD_LINE, option.rect, 3 if selected else 2, border_radius=10)
            game.draw_text(option.label(), 26, WHITE if selected else GRAY, option.rect.centerx, option.rect.y + 9)
            y += option_height + option_gap
        pg.display.flip()

# the title screen has a row of characters at the bottom， so this draws them
# (3 times their size) every frame, so it can't be part of Menu.draw
class TitleMenu(Menu):
    def draw_background(self):
        Menu.draw_background(self)
        game = self.game
        # the sprites switch between their 2 frames about twice a second
        frame = (pg.time.get_ticks() // 400) % 2
        names = [f"player_right_{frame}", f"mob_walker_{frame}", f"mob_sprinter_{frame}", f"mob_brute_{frame}", f"coin_{frame}"]
        for i, name in enumerate(names):
            image = pg.transform.scale(game.sheet.get(name), (TILESIZE*3, TILESIZE*3))
            game.screen.blit(image, (WIDTH//2 - 290 + i*120, SCREEN_HEIGHT - 120))

def title_screen(game):
    options = [
        Option("Play", "play"),
        Option("Rules", "rules"),
        Option("Settings", "settings"),
        Option("Quit", "quit"),
    ]
    lines = [("Escape every level before the mobs catch you!", WHITE, 24),
             (f"High score: {game.high_score}", YELLOW, 22)]
    while game.running:
        result = TitleMenu(game, "ESCAPE", options, lines=lines, escape=None).run()
        if result == "rules":
            rules_screen(game)
        elif result == "settings":
            settings_screen(game)
        else:
            # "play" or "quit"
            return result
    return "quit"

def rules_screen(game):
    lines = [
        ("Goal: find the tools to disable every lock on the exit, then walk out.", WHITE, 22),
        ("Move: WASD or the arrow keys.     Pick up / swap an item: E.", GRAY, 22),
        ("Use a power-up: space.     Pause: escape.", GRAY, 22),
        ("Keys open doors of the same color (the key gets used up).", GRAY, 22),
        ("Tools are never used up. Touch the exit holding the right one.", GRAY, 22),
        ("You can only carry one key or tool, but also one power-up.", GRAY, 22),
        ("Purple tiles are loading zones: they lead to another room.", GRAY, 22),
        ("Mobs hunt you across rooms, and try to pinch you from both sides.", GRAY, 22),
        ("A hit costs a life and knocks you back. Zero lives and it's over.", GRAY, 22),
        ("The longer a level takes, the faster the mobs get.", GRAY, 22),
        ("Power-ups: stun (freezes the mobs), speed, and extra life.", GRAY, 22),
    ]
    Menu(game, "Rules", [Option("Back", "back")], lines=lines, escape="back").run()

def settings_screen(game):
    # each of these changes a setting on the game
    def change_music(direction):
        game.music_volume = round(min(1, max(0, game.music_volume + 0.1*direction)), 1)
        pg.mixer.music.set_volume(game.music_volume)

    def change_sfx(direction):
        game.sfx_volume = round(min(1, max(0, game.sfx_volume + 0.1*direction)), 1)
        # plays a sound so that the new volume can be heard
        game.play_sound(game.pickup_snd)

    def change_difficulty(direction):
        names = list(DIFFICULTIES)
        game.difficulty = names[(names.index(game.difficulty) + direction) % len(names)]

    def change_fps(direction):
        game.show_fps = not game.show_fps

    options = [
        Option("Music volume", adjust=change_music, show=lambda: f"{round(game.music_volume*100)}%"),
        Option("Sound effects", adjust=change_sfx, show=lambda: f"{round(game.sfx_volume*100)}%"),
        Option("Difficulty", adjust=change_difficulty, show=lambda: game.difficulty),
        Option("Show FPS", adjust=change_fps, show=lambda: "On" if game.show_fps else "Off"),
        Option("Back", "back"),
    ]
    lines = [("Left and right change a setting. The difficulty is used", GRAY, 20),
             ("when a new game starts: lives and how fast the mobs are.", GRAY, 20)]
    Menu(game, "Settings", options, lines=lines, escape="back").run()

def pause_screen(game):
    # "resume", "menu", or "quit"
    options = [
        Option("Resume", "resume"),
        Option("Settings", "settings"),
        Option("Main menu", "menu"),
        Option("Quit", "quit"),
    ]
    menu = Menu(game, "Paused", options, escape="resume", snapshot=True)
    while game.running:
        result = menu.run()
        if result == "settings":
            settings_screen(game)
        else:
            return result
    return "quit"

def death_screen(game, lines):
    # "retry", "menu", or "quit"
    options = [
        Option("Retry level", "retry"),
        Option("Main menu", "menu"),
        Option("Quit", "quit"),
    ]
    return Menu(game, "Caught!", options, lines=lines, subtitle="The mobs got you.", escape=None, snapshot=True).run()

def level_complete_screen(game, title, lines):
    # "next", "menu", or "quit"
    options = [
        Option("Next level", "next"),
        Option("Main menu", "menu"),
        Option("Quit", "quit"),
    ]
    return Menu(game, title, options, lines=lines, subtitle="Level complete!", escape=None).run()

def victory_screen(game, lines):
    # "again", "menu", or "quit"
    options = [
        Option("Play again", "again"),
        Option("Main menu", "menu"),
        Option("Quit", "quit"),
    ]
    return Menu(game, "You escaped!", options, lines=lines, subtitle="You beat every level. Nice work!", escape=None).run()