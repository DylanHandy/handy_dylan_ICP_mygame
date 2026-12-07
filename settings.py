import pygame as pg

WIDTH = 1024
HEIGHT = 768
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

# player settings
# how fast the player moves, in pixels per second
PLAYER_SPEED = 250
# TILESIZE - 5 so that if it grazes the edge, it doesn't take effect
PLAYER_HIT_RECT = pg.Rect(0,0, TILESIZE-5, TILESIZE-5)
PLAYER_JUMP = 50
# how many lives player starts with
PLAYER_LIVES = 3
# how long (in milliseconds) the player can't be hurt after losing a life
PLAYER_INVINCIBLE_TIME = 2000

# mob settings
MOB_HIT_RECT = pg.Rect(0,0, TILESIZE-5, TILESIZE-5)

# key/door settings
# a key of a certain color opens the door of the same color
KEY_COLORS = {"blue": BLUE, "red": RED, "yellow": YELLOW, "green": GREEN}
# chars used in the map
KEY_TILES = {"b": "blue", "r": "red", "y": "yellow", "g": "green"}
DOOR_TILES = {"B": "blue", "R": "red", "Y": "yellow", "G": "green"}

# rooms (maps) and loading zones
# room name: map file - every map has to be COLS x ROWS tiles
# the size of the screen
ROOMS = {
    "level1": "level1.txt",
    "level2": "level2.txt",
    "level3": "level3.txt",
    "level4": "level4.txt"
} 
# the room the player starts in
START_ROOM = "level1"
# a loading zone is a digit in a map file (usually on the border)
# digits only need to be unique within one map
ZONE_CHARS = "23456789"
ZONE_COLOR = PURPLE
# each pair links two zones and the link works in both directions
# ((room, zone digit), (room, zone digit))
# rooms don't have to be linked directly - you can go from
# one room to another by passing through other rooms 
# with linked loading zones first
ZONE_LINKS = [
    (("level1", "2"), ("level2", "2")),
    (("level1", "3"), ("level3", "3")),
    (("level2", "4"), ("level4", "4")),
]

# tools and the exit
# each tool is an item but it is never used up
# tool name: color
TOOL_COLORS = {"crowbar": GRAY, "bolt cutters": ORANGE, "wrench": TEAL}
# chars used in the map file for the tools (lowercase = item)
TOOL_TILES = {"c": "crowbar", "t": "bolt cutters", "w": "wrench"}
# there can only be one exit, the character used in the map file
# it blocks the way until all its properties are disabled
EXIT_TILE = "X"
# properties of the exit and the tool that disables each one
# propety name: tool name -> the names have tob e boars, chain, or bolts
# (those are the ones that have a drawing)
EXIT_PROPERTIES = {"boards": "crowbar", "chain": "bolt cutters", "bolts": "wrench"}