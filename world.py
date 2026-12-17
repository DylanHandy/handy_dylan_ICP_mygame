import pygame as pg
from os import path
from collections import deque
from random import shuffle
from settings import *
from sprites import *
from utils import *

# a room is one map with its own sprites, pathfinding grid, etc.
# every room stays loaded so that collected coins and unlocked doors
# stay the same way when returned to
class Room:
    def __init__(self, game, name, filename, is_start):
        self.game = game
        self.name = name
        # only the start room has the player in it
        self.is_start = is_start
        self.map = Map(path.join(game.game_dir, filename))
        # ignores blank lines (e.g. at end of file)
        self.data = [line for line in self.map.data if line]
        # every map has to match the screen size, because
        # the pathfinding grid is ROWS x COLS
        if len(self.data) != ROWS or any(len(line) != COLS for line in self.data):
            raise ValueError(f"{filename} has to be {COLS} columns by {ROWS} rows")
        # each room has its own sprite groups
        # the game points its groups at the current room's groups
        self.all_sprites = pg.sprite.Group()
        self.all_walls = pg.sprite.Group()
        self.all_mobs = pg.sprite.Group()
        self.all_collectibles = pg.sprite.Group()
        self.all_particles = pg.sprite.Group()
        self.all_items = pg.sprite.Group()
        self.all_doors = pg.sprite.Group()
        self.all_zones = pg.sprite.Group()
        self.all_exits = pg.sprite.Group()
        self.all_powerups = pg.sprite.Group()
        self.grid = Node.create_grid()
        # row, col for checking if a tile is a loading zone
        self.zones = {}
        # zone digit -> Zone, for linking zones using the level's links
        self.zones_by_id = {}
         # the floor, drawn once (the sprites are drawn on top of it every frame)
        self.background = None

    def build(self):
        game = self.game
        # new sprites add themselves to game.all_sprites, etc.
        # so the game is pointed toward the new room while it's built
        game.set_room(self)
        # goes through all the rows and their tiles of the map
        for row, tiles in enumerate(self.data):
            for col, tile in enumerate(tiles):
                if tile == "1":
                    Wall(game, col, row)
                    self.grid[row][col].is_wall = True
                # the types of mobs (M = walker, Z = sprinter, H = brute)
                if tile in MOB_TILES:
                    Mob(game, col, row, MOB_TILES[tile])
                if tile == "C":
                    Collectible(game, col, row)
                # lowercase letters = keys
                if tile in KEY_TILES:
                    Key(game, col, row, KEY_TILES[tile])
                # uppercase letters = doors
                if tile in DOOR_TILES:
                    Door(game, col, row, DOOR_TILES[tile])
                    # pathfinding grid tracks doors as walls
                    self.grid[row][col].is_wall = True
                # lowercase letters from TOOL_TILES = tools
                if tile in TOOL_TILES:
                    Tool(game, col, row, TOOL_TILES[tile])
                # lowercase letters from POWERUP_TILES = power-ups
                if tile in POWERUP_TILES:
                    PowerUp(game, col, row, POWERUP_TILES[tile])
                # the exit (can only be one in any of the maps)
                if tile == EXIT_TILE:
                    if game.exit_door is not None:
                        raise ValueError(f"there's more than one exit ({EXIT_TILE}), one of them is in {self.name}")
                    game.exit_door = Exit(game, col, row)
                    # the pathfinding grid tracks the exit as a wall
                    self.grid[row][col].is_wall = True
                # digits = loading zones
                if tile in ZONE_CHARS:
                    if tile in self.zones_by_id:
                        raise ValueError(f"zone {tile} is used twice in {self.name}")
                    zone = Zone(game, col, row, tile)
                    self.zones[(row, col)] = zone
                    self.zones_by_id[tile] = zone
        # the player only spawns in the start room (a P in any other map is ignored)
        # separate loop so the player isn't underneath anything
        if self.is_start:            
            found = False
            for row, tiles in enumerate(self.data):
                for col, tile in enumerate(tiles):
                    if tile == "P":
                        game.player = Player(game, col, row)
                        found = True
            if not found:
                raise ValueError(f"there's no P (player) in the start room, {self.name}")
        # after  walls exist, find where people arrive at each zone
        for zone in self.zones.values():
            zone.arrival = self.find_arrival(zone.row, zone.col)
        # the floor - 2 floor pictures in a checkerboard
        self.background = pg.Surface((WIDTH, HEIGHT))
        floors = [game.sheet.get("floor_a"), game.sheet.get("floor_b")]
        for row in range(ROWS):
            for col in range(COLS):
                self.background.blit(floors[(row + col) % 2], (col*TILESIZE, row*TILESIZE))

    def find_arrival(self, row, col):
        # the tile next to a zone that whoever comes out of, it stands on
        # for a zone on the edge of the map, the first choice is the tile
        # toward the inside of the map
        preferred = []
        if col == 0:
            preferred.append((0,1))
        if col == COLS - 1:
            preferred.append((0,-1))
        if row == 0:
            preferred.append((1,0))
        if row == ROWS - 1:
            preferred.append((-1,0))
        # a zone in the middle of a map takes the first open neighbor
        for dr, dc in preferred + [(-1,0), (1,0), (0,-1), (0,1)]:
            r, c = row + dr, col + dc
            if 0 <= r < ROWS and 0 <= c < COLS:
                if not self.grid[r][c].is_wall and self.data[r][c] not in ZONE_CHARS:
                    return (r,c)
        raise ValueError(f"zone at row {row}, col {col} in {self.name} has no open tile next to it")

# the World holds every room of a level and the links between them, and does
# the pathfinding that works across rooms
class World:
    def __init__(self, game, level):
        self.game = game
        self.level = level
        if level["start_room"] not in level["rooms"]:
            raise ValueError(f"the start room {level['start_room']} isn't in the level's rooms")
        self.rooms = {name: Room(game, name, filename, name == level["start_room"])
                      for name, filename in level["rooms"].items()}
        # the exit is created while the rooms are built
        # clearing it first so that an exit from an earlier level isn't left over
        game.exit_door = None
        for room in self.rooms.values():
            room.build()
        if game.exit_door is None:
            raise ValueError(f"noen of the maps have an exit ({EXIT_TILE})")
        self.link_zones()
        # shows the start room (build above leaves last room active)
        game.set_room(self.rooms[level["start_room"]])

    def get_zone(self, room_name, zone_id):
        room = self.rooms.get(room_name)
        if room is None:
            raise ValueError(f"a link mentions room {room_name}, which isn't in the level's rooms")        
        zone = room.zones_by_id.get(zone_id)
        if zone is None:
            raise ValueError(f"a link mentions zone {zone_id} in {room_name}, but that map has no {zone_id}")
        return zone

    def link_zones(self):
        for end_a, end_b in self.level["links"]:
            zone_a = self.get_zone(*end_a)
            zone_b = self.get_zone(*end_b)
            # each zone points at the other, so the link goes both ways
            zone_a.dest = zone_b
            zone_b.dest = zone_a
        # a zone that isn't linked to anything would do nothing when stepped on
        for room in self.rooms.values():
            for zone in room.zones.values():
                if zone.dest is None:
                    raise ValueError(f"zone {zone.zone_id} in {room.name} isn't in the level's links")
    
    # moves the player (or mob) thru a zone to the room it's linked to
    def send_through(self, sprite, zone):
        dest = zone.dest
        row, col = dest.arrival
        self.move_to_room(sprite, dest.room, row, col)

    def move_to_room(self, sprite, room, row, col):
        # leaves every group in the old room (it stops being drawn updated there)
        sprite.kill()
        sprite.room = room
        # joins the new room's groups, mobs are also in all_mobs
        if isinstance(sprite, Mob):
            sprite.add(room.all_sprites, room.all_mobs)
        else:
            sprite.add(room.all_sprites)
        # +0.5 so the sprite is placed at the center of the tile
        sprite.pos = vec((col+0.5)*TILESIZE, (row+0.5)*TILESIZE)
        sprite.vel = vec(0,0)
        sprite.rect.center = sprite.pos
        sprite.hit_rect.center = sprite.pos
        sprite.row = row
        sprite.col = col
        if isinstance(sprite, Mob):
            # no glidings b/c it's already on its target
            sprite.target_pos = vec(sprite.pos)
        # the screen follows the player, so the game shows the player's room
        if sprite is self.game.player:
            self.game.set_room(room)

    def neighbors(self, tile, directions):
        room_name, row, col = tile
        room = self.rooms[room_name]
        result = []
        # steps w/in the room
        for node in room.grid[row][col].get_neighbors(room.grid, directions):
            result.append((room_name, node.row, node.col))
        # a zone leads to the arrival tile in the room it's linked to
        zone = room.zones.get((row, col))
        if zone and zone.dest:
            dest_row, dest_col = zone.dest.arrival
            result.append((zone.dest.room.name, dest_row, dest_col))
        return result

    # breadth first search across every room. start and goal are
    # (room name, row, col) tiles. returns the list of tiles from start to goal,
    # or None if the goal can't be reached. blocked is an optional set of tiles
    # that the path can't go through (the mobs use it to stay out of each
    # other's way)
    def find_path(self, start, goal, directions=None, blocked=None):
        if directions is None:
            # shuffle so BFS does't always prioritize one direction as opposed to another
            directions = [(-1,0), (1,0), (0,-1), (0,1)]
            shuffle(directions)
        queue = deque([start])
        # parent[tile] is the tile that tile was reached from
        # it also trakcs which tiles ahve been seen (so each room's grid
        # doesn't need its own visited flags)
        parent = {start: None}
        while queue:
            current = queue.popleft()
            # if reached the goal, construct the path backwards
            if current == goal:
                path = []
                while current is not None:
                    path.append(current)
                    current = parent[current]
                # reverses path so it goes from start to goal
                return path[::-1]
            for neighbor in self.neighbors(current, directions):
                if blocked and neighbor in blocked:
                    continue
                if neighbor not in parent:
                    parent[neighbor] = current
                    queue.append(neighbor)
        # returns no path if the goal is walled off
        return None