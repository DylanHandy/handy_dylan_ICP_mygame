# the screen is the map (WIDTH x HEIGHT, which is COLS x ROWS tiles) with a
# strip across the top for the HUD (lives, timer, etc.), so that no text has
# to be drawn on top of the map
import pygame as pg

WIDTH = 1024
HEIGHT = 768
HUD_HEIGHT = 84
SCREEN_HEIGHT = HEIGHT + HUD_HEIGHT
ROWS, COLS = 24, 32
TITLE = "Best game ever!!!"
# establishes how many pixels are there for each tile
TILESIZE = 32
FPS = 30

# colors
BGCOLOR = (255, 100, 100)
WHITE = (255, 255, 255)
GREEN = (46, 204, 113)
RED = (231, 76, 60)
BLACK = (0, 0, 0)
YELLOW = (241, 196, 15)
BLUE = (52, 152, 219)
BLACKISH = (30, 30, 30)
ORANGE = (230, 126, 34)
GRAY = (200, 200, 200)
PURPLE = (155, 89, 182)
TEAL = (26, 188, 156)
# the HUD and the menus
HUD_COLOR = (24, 22, 34)
HUD_LINE = (84, 78, 110)
PANEL_COLOR = (36, 32, 52)
DIM_GRAY = (130, 126, 150)

# the spritesheet (made by make_spritesheet.py). see sprite_layout.py for
# where every sprite is on it
SPRITESHEET = "spritesheet.png"
 
# audio (the settings menu changes these, 0 to 1)
MUSIC_VOLUME = 0.5
SFX_VOLUME = 0.7

# difficulty (picked in the settings menu).
# how many lives the player starts with and how much faster/slower the mobs are
DIFFICULTIES = {
    "Easy": {"lives": 5, "mob_speed": 0.85},
    "Normal": {"lives": 3, "mob_speed": 1.0},
    "Hard": {"lives": 2, "mob_speed": 1.2},
}
DEFAULT_DIFFICULTY = "Normal"

# player settings
# how fast the player moves, in pixels per second
PLAYER_SPEED = 250
# smaller than a tile so that the player doesn't get stuck on doorways and the
# exit (a doorway is exactly one tile wide). the player is still drawn 32 x 32
PLAYER_HIT_RECT = pg.Rect(0,0, TILESIZE-10, TILESIZE-10)
# if the player only clips the corner of a wall by this many pixels or less,
# they get slid around it instead of stopping (this also helps with doorways)
CORNER_FORGIVE = 10
PLAYER_JUMP = 50
# the most lives the player can have (the extra life power-up stops at this)
MAX_LIVES = 6
# how long (in milliseconds) the player can't be hurt after losing a life
PLAYER_INVINCIBLE_TIME = 2000
# knockback when a mob hits the player: they get pushed away from the mob
# at this speed (pixels per second) for this long (milliseconds)
KNOCKBACK_SPEED = 480
KNOCKBACK_TIME = 180
# the mob that hit the player is stunned for this long, to give the player a
# chance to get away
MOB_RECOIL_TIME = 900

# power-ups - they are picked up by walking over them; an extra life is used
# right away, and the others wait in the power-up slot until space is pressed
# (characters used in the map file)
POWERUP_TILES = {"h": "life", "f": "speed", "s": "stun"}
# the speed power-up: how long it lasts (ms) and how much faster the player is
SPEED_BOOST_TIME = 5000
SPEED_BOOST_MULT = 1.6
# the stun power-up: how long (ms) every mob in the room is frozen for
STUN_TIME = 4000

# mob settings
MOB_HIT_RECT = pg.Rect(0,0, TILESIZE-5, TILESIZE-5)
# the types of mobs - speed is in pixels per second, damage is how many lives
# a hit costs, and role is how the mob hunts when it's far from the player:
#   chaser = goes straight for the player
#   ambusher = goes for the spot a few tiles in front of the player
#   flanker = goes for the spot behind the player
# (together they pinch the player instead of all following the same path)
MOB_TYPES = {
    "walker": {"speed": 150, "damage": 1, "role": "chaser"},
    "sprinter": {"speed": 205, "damage": 1, "role": "ambusher"},
    "brute": {"speed": 112, "damage": 2, "role": "flanker"},
}
# characters used in the map file for the mobs
MOB_TILES = {"M": "walker", "Z": "sprinter", "H": "brute"}
ROLES = ["chaser", "ambusher", "flanker"]
# a mob this close (in tiles) to the player stops pinching and just chases
PINCH_RANGE = 5
# how many tiles ahead of/behind the player the ambusher and flanker aim
PINCH_AHEAD = 4
# the mobs get faster as the level timer runs out
# every time a boost time passes, the mobs' speed goes up by this much
MOB_BOOST_AMOUNT = 0.12

# key/door settings
# a key of a certain color opens the door of the same color
KEY_COLORS = {"blue": BLUE, "red": RED, "yellow": YELLOW, "green": GREEN}
# chars used in the map
KEY_TILES = {"b": "blue", "r": "red", "y": "yellow", "g": "green"}
DOOR_TILES = {"B": "blue", "R": "red", "Y": "yellow", "G": "green"}

# tools are items (they go in the inventory slot like a key), but a tool is
# never used up. characters used in the map file (lowercase = item):
TOOL_TILES = {"c": "crowbar", "t": "bolt cutters", "w": "wrench", "l": "lockpick", "p": "pliers"}
# the exit: the character used in the map file. it blocks the way until every
# one of its properties has been disabled. there can only be one exit per level.
# which properties it has (and the tool each one needs) is set per level in LEVELS.
# the properties that exist are: boards, chain, bolts, padlock, wires
EXIT_TILE = "X"
# a loading zone is a digit in a map file (usually on the border)
# digits only need to be unique within one map
ZONE_CHARS = "23456789"

# the levels - the player goes through them in order. each one has:
#   name: shown in the HUD and on the level screens
#   rooms: room name: map file (every map has to be COLS x ROWS tiles, 32 x 24)
#   start_room: the room the player starts in (the only "P" that is used is in this map)
#   links: each pair links two loading zones and works in both directions:
#          ((room, zone digit), (room, zone digit)). rooms don't have to be linked
#          to each other directly (e.g. in a house, not every room has a door to every
#          other room, but you can still get anywhere by going through other rooms)
#   exit_properties: property name: the tool that disables it
#   mob_speed: multiplies the speed of every mob in the level
#   boost_times: the mobs speed up (MOB_BOOST_AMOUNT) when the level timer passes each
#                of these times, in seconds
LEVELS = [
    {
        "name": "The House",
        "rooms": {
            "hall": "l1_hall.txt",
            "den": "l1_den.txt",
            "study": "l1_study.txt",
            "cellar": "l1_cellar.txt",
        },
        "start_room": "hall",
        # study <-> hall <-> den <-> cellar. getting from the study to the cellar
        # means passing through the hall and the den first
        "links": [
            (("hall", "2"), ("den", "2")),
            (("hall", "3"), ("study", "3")),
            (("den", "4"), ("cellar", "4")),
        ],
        "exit_properties": {"boards": "crowbar", "chain": "bolt cutters", "bolts": "wrench"},
        "mob_speed": 1.0,
        "boost_times": [90, 150, 210],
    },
    {
        "name": "The Warehouse",
        "rooms": {
            "dock": "l2_dock.txt",
            "storage": "l2_storage.txt",
            "office": "l2_office.txt",
        },
        "start_room": "dock",
        # dock <-> storage <-> office, and a second way between dock and office
        "links": [
            (("dock", "2"), ("storage", "2")),
            (("storage", "3"), ("office", "3")),
            (("dock", "4"), ("office", "4")),
        ],
        "exit_properties": {"boards": "crowbar", "padlock": "lockpick", "wires": "pliers"},
        "mob_speed": 1.1,
        "boost_times": [75, 135, 195],
    },
    {
        "name": "The Vault",
        "rooms": {
            "lobby": "l3_lobby.txt",
            "east": "l3_east.txt",
            "west": "l3_west.txt",
            "core": "l3_core.txt",
        },
        "start_room": "lobby",
        # east <-> lobby <-> west, and the core can only be reached from the west
        "links": [
            (("lobby", "2"), ("east", "2")),
            (("lobby", "3"), ("west", "3")),
            (("west", "4"), ("core", "4")),
        ],
        "exit_properties": {"chain": "bolt cutters", "bolts": "wrench", "padlock": "lockpick", "wires": "pliers"},
        "mob_speed": 1.15,
        "boost_times": [60, 110, 160],
    },
]