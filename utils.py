import pygame as pg
from os import path
from settings import *
# only the names it needs (a star-import would overwrite settings.ROWS with the sheet's ROWS)
from sprite_layout import CELL, SPRITE_POSITIONS
from math import floor

# establish Map class to import a map to display on the screen
class Map:
    def __init__(self, filename):
        self.data = []
        # opens a filename
        with open(filename, "rt") as f:
            for line in f:
                self.data.append(line.strip())
        self.tilewidth = len(self.data[0])
        self.tileheight = len(self.data)
        self.width = self.tilewidth * TILESIZE
        self.height = self.tileheight * TILESIZE
        # print("map instantiated")

# establishes Spritesheet class to import a sheet with all sprites in it
class Spritesheet:
    def __init__(self, filename):
        if not path.exists(filename):
            raise FileNotFoundError(f"{filename} is missing. run make_spritesheet.py to make it")
        # loads an image (sprite) and converts it to a format pygame can use.
        # convert_alpha() keeps the see-through parts of the sprites
        self.spritesheet = pg.image.load(filename).convert_alpha()
        # sprites that were already cut out of the sheet (name: image), so that
        # every wall, coin, etc. shares one image instead of cutting its own
        self.cache = {}

    def get_image(self, x, y, width, height):
        image = pg.Surface((width, height), pg.SRCALPHA)
        image.blit(self.spritesheet, (0,0), (x, y, width, height))
        return image

    def get(self, name):
        # gets a sprite by its name (see sprite_layout.py for the names)
        if name not in self.cache:
            if name not in SPRITE_POSITIONS:
                raise KeyError(f"there's no sprite called {name} in sprite_layout.py")
            col, row = SPRITE_POSITIONS[name]
            self.cache[name] = self.get_image(col*CELL, row*CELL, CELL, CELL)
        return self.cache[name]

# establishes Cooldown class to count down time until an event
class Timer:
    def __init__(self):
        # preset for event_time, current_time, and delta as 0
        self.event_time = floor((pg.time.get_ticks())/1000)

    def get_delta(self):
        # returns difference in time in seconds from time
        # of instantiation to now
        return floor((pg.time.get_ticks())/1000) - self.event_time