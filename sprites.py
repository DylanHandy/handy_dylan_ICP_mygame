import pygame as pg
from settings import *
from pygame.sprite import Sprite
from utils import *

from random import randint, shuffle
from collections import deque
from math import sin
import sys

# os = operating system, which on this device, is Windows
from os import path

# creates a vector
vec = pg.math.Vector2

def collide_hit_rect(one, two):
    return one.hit_rect.colliderect(two.rect)

def collide_hit_rects(one, two):
    # both sprites use their hit rects (their rects are the whole 32 x 32 tile,
    # which would make touching a mob way too easy)
    return one.hit_rect.colliderect(two.hit_rect)

def collide_with_walls(sprite, group, dir):
    # checks if the direction is x for x collisions
    if dir == "x":
        # checks to see if we hav ecollide with hitrects
        # False means don't delete the object after colliding
        # collide_hit_rect is the argument that determines that the 
        # sprites actually collided
        hits = pg.sprite.spritecollide(sprite, group, False, collide_hit_rect)
        # checks to see if we are to the left or right of the wall
        for wall in hits:
            if wall.rect.centerx > sprite.hit_rect.centerx:
                sprite.pos.x = wall.rect.left - sprite.hit_rect.width / 2
            elif wall.rect.centerx < sprite.hit_rect.centerx:
                sprite.pos.x = wall.rect.right + sprite.hit_rect.width / 2
            sprite.hit_rect.centerx = sprite.pos.x
    # checks if the direction is y for y collisions
    if dir == "y":
        hits = pg.sprite.spritecollide(sprite, group, False, collide_hit_rect)
        # checks to see if we are above or below the wall
        for wall in hits:
            if wall.rect.centery > sprite.hit_rect.centery:
                sprite.pos.y = wall.rect.top - sprite.hit_rect.height / 2
            elif wall.rect.centery < sprite.hit_rect.centery:
                sprite.pos.y = wall.rect.bottom + sprite.hit_rect.height / 2
            sprite.hit_rect.centery = sprite.pos.y

def slide_axis(sprite, axis):
    # makes doorways (and the exit) easier to walk into. if a sprite moving
    # straight sideways only clips the corner of a wall (overlaps it by
    # CORNER_FORGIVE pixels or less), it is slid along the wall, past the corner,
    # instead of stopping dead - same thing for moving straight up or down
    # (head-on hits overlap by a lot, so they still stop like normal)
    hits = pg.sprite.spritecollide(sprite, sprite.room.all_walls, False, collide_hit_rect)
    for wall in hits:
        # how many pixels the hit rect overlaps this wall by, in each direction
        overlap_x = min(sprite.hit_rect.right, wall.rect.right) - max(sprite.hit_rect.left, wall.rect.left)
        overlap_y = min(sprite.hit_rect.bottom, wall.rect.bottom) - max(sprite.hit_rect.top, wall.rect.top)
        if overlap_x <= 0 or overlap_y <= 0:
            continue
        # moving sideways, clipping the top or bottom corner
        if axis == "x" and 0 < overlap_y <= CORNER_FORGIVE:
            if sprite.hit_rect.centery < wall.rect.centery:
                sprite.pos.y -= overlap_y
            else:
                sprite.pos.y += overlap_y
            sprite.hit_rect.centery = sprite.pos.y
        # moving up or down, clipping the left or right corner
        elif axis == "y" and 0 < overlap_x <= CORNER_FORGIVE:
            if sprite.hit_rect.centerx < wall.rect.centerx:
                sprite.pos.x -= overlap_x
            else:
                sprite.pos.x += overlap_x
            sprite.hit_rect.centerx = sprite.pos.x

class Player(Sprite):
    # game is a parameter so that we can pass things between files
    def __init__(self, game, x, y):
        self.groups = game.all_sprites
        # pass self.groups in Sprite so that game can leverage groups
        Sprite.__init__(self, self.groups)
        self.game = game
        # the walking pictures for each direction (2 frames each), from the spritesheet
        self.frames = {}
        for direction in ("down", "up", "left", "right"):
            self.frames[direction] = [game.sheet.get(f"player_{direction}_0"),
                                      game.sheet.get(f"player_{direction}_1")]
        # the direction the player is facing, as a name (to pick the picture)
        # and as (row change, col change) (the mobs use this to pinch the player)
        self.facing_name = "down"
        self.facing = (1, 0)
        self.image = self.frames[self.facing_name][0]
        self.rect = self.image.get_rect()
        self.hit_rect = PLAYER_HIT_RECT.copy()
        # establishes velocity as a vector (in pixels per second)
        # set straight from keys every frame, so no acceleration
        self.vel = vec(0,0)
        # establishes position as a vector with x and y
        self.pos = vec((x+0.5)*TILESIZE,(y+0.5)*TILESIZE)
        self.last_update = 0
        self.current_frame = 0
        # inventory with one slot (keys and tools)
        self.inventory = Inventory(game)
        # the power-up waiting in the power-up slot: "speed", "stun", or None
        self.powerup = None
        # the time (pg.time.get_ticks()) when the speed power-up runs out
        self.speed_until = 0
        # lives system: a mob collision costs lives instead of ending the game.
        # the Game keeps track of how many lives the player starts each level with
        self.lives = game.lives
        # the time when the player can be hurt again
        # 0 would hurt them immediately again and not give them a chance to recover
        self.invincible_until = 0
        # knockback: for a moment after being hit, the player is pushed
        # (knock_vel) instead of moving how the keys say
        self.knock_until = 0
        self.knock_vel = vec(0,0)
        # the room the player is currently in
        self.room = game.room
        self.col = x
        self.row = y

    # creating player controls by key presses
    def get_keys(self):
        self.dir = "none"
        # listen for events; detects if the key is pressed
        keys = pg.key.get_pressed()
        # the direction the player wants to move in: -1, 0, or 1 on each
        # axis (pressing opposite keys at the same time cancels out to 0)
        move = vec(0,0)
        # move to the left if left arrow or a is pressed
        if keys[pg.K_LEFT] or keys[pg.K_a]:
            self.dir = "left"
            move.x -= 1
        # move to the right if right arrow or d is pressed
        if keys[pg.K_RIGHT] or keys[pg.K_d]:
            move.x += 1
        # move down (positive y) if down arrow or s is pressed
        if keys[pg.K_DOWN] or keys[pg.K_s]:
            move.y += 1
        # move up (negative y) if up arrow or w is presed
        if keys[pg.K_UP] or keys[pg.K_w]:
            move.y -=1
        # remembers which way the player is facing (moving diagonally keeps the
        # direction they were already facing)
        if move.x != 0 and move.y == 0:
            self.facing_name = "right" if move.x > 0 else "left"
            self.facing = (0, 1 if move.x > 0 else -1)
        elif move.y != 0 and move.x == 0:
            self.facing_name = "down" if move.y > 0 else "up"
            self.facing = (1 if move.y > 0 else -1, 0)
        # moving diagonally gives a vector of length ~1.41 instead of 1
        # which would make diagonal movement faster -> normalize() makes the
        # length 1 again 
        if move.length() > 0:
            move = move.normalize()
        # the speed power-up makes the player faster for a few seconds
        speed = PLAYER_SPEED
        if pg.time.get_ticks() < self.speed_until:
            speed *= SPEED_BOOST_MULT
        # sets the velocity straight from the input every frame: full speed
        # while a key is held and stops right away when released
        self.vel = move * speed
    
    def pick_up(self):
        # picks up the closest item within reach when E is pressed
        reach = self.hit_rect.inflate(TILESIZE, TILESIZE)
        nearby = [item for item in self.game.all_items if reach.colliderect(item.rect)]
        if nearby:
            closest = min(nearby, key=lambda item: (vec(item.rect.center) - self.pos).length())
            # if the slot is full, the old item gets dropped where the new one was
            self.inventory.add(closest)
            self.game.play_sound(self.game.pickup_snd)

    def use_powerup(self):
        # uses the power-up in the power-up slot (called when space is pressed).
        # power-ups can't be used more than once
        now = pg.time.get_ticks()
        if self.powerup == "speed":
            self.speed_until = now + SPEED_BOOST_TIME
        elif self.powerup == "stun":
            # freezes every mob in this room for a few seconds
            for mob in self.game.all_mobs:
                mob.stun_until = now + STUN_TIME
        else:
            return
        self.powerup = None
        self.game.play_sound(self.game.pickup_snd)

    def collect_powerups(self):
        # power-ups are picked up by walking over them. collect() says if it
        # was picked up (it isn't if the slot is full, or if lives are maxed out)
        hits = pg.sprite.spritecollide(self, self.game.all_powerups, False, collide_hit_rect)
        for powerup in hits:
            if powerup.collect(self):
                self.game.play_sound(self.game.pickup_snd)

    def check_doors(self):
        held = self.inventory.item
        # only keys open doors (tools are items too, but they work on the exit)
        if not isinstance(held, Key):
            return
        # slightly larger than hit_Rect b/c walls/doors push the player
        # back so they only touch edges and don't overlap
        reach = self.hit_rect.inflate(4, 4)
        for door in self.game.all_doors:
            if door.color_name == held.color_name and reach.colliderect(door.rect):
                door.unlock()
                # the key is used up
                self.inventory.clear()
                break

    def check_exit(self):
        exit_door = self.game.exit_door
        # the exit is in one room, so this only matters in that room
        if exit_door is None or exit_door.room is not self.room:
            return
        held = self.inventory.item
        # same reach as the doors (a bit bigger than hit_rect because
        # the exit pushes the player back like a wall so they only touch edges)
        reach = self.hit_rect.inflate(4, 4)
        # holding a tool next to the exit diables the property it works on
        if isinstance(held, Tool) and reach.colliderect(exit_door.rect):
            exit_door.use_tool(held.tool_name)
        # once the exit is open walking into it (center of player inside exit)
        # beats the level
        if exit_door.is_open and exit_door.rect.collidepoint(self.pos.x, self.pos.y):
            self.game.level_complete()
    
    def check_zones(self):
        # the tile that the player's center is on
        col = int(self.pos.x // TILESIZE)
        row = int(self.pos.y // TILESIZE)
        # zones is a dictionary with (row, col) as the key
        # quick lookup of whether a loading zone is on this tile
        zone = self.room.zones.get((row,col))
        if zone:
            # takes the player to the linked zone
            self.game.world.send_through(self, zone)

    def mob_collide(self):
        now = pg.time.get_ticks()
        # while invincible, touching a mob does nothing
        # without this, the mob would still overlap with the player on the 
        # next frame and take all the lives extremely quickly
        if now < self.invincible_until:
            return
        # a stunned mob can't hurt the player
        hits = [mob for mob in self.game.all_mobs
                if not mob.is_stunned() and collide_hit_rects(self, mob)]
        if not hits:
            return
        # the hit costs as many lives as the worst mob that is touching the player
        self.lives -= max(mob.damage for mob in hits)
        for i in range(12):
            Particle(self.game, self.pos.x, self.pos.y, RED)
        if self.lives <= 0:
            self.lives = 0
            self.game.player_died()
        # starts the invincibility timer
        self.invincible_until = now + PLAYER_INVINCIBLE_TIME
        # knockback: pushes the player directly away from the mob
        away = self.pos - hits[0].pos
        if away.length() == 0:
            # exactly on top of it: push the way opposite to the way they're facing
            away = vec(-self.facing[1], -self.facing[0])
        self.knock_vel = away.normalize() * KNOCKBACK_SPEED
        self.knock_until = now + KNOCKBACK_TIME
        # the mobs that hit the player stagger back for a moment, so that the
        # player has time to get away
        for mob in hits:
            mob.stun_until = now + MOB_RECOIL_TIME

    def flash(self):
        # feedback for losing a life -> when invincible, player blinks
        # by switching between see-through and solid
        now = pg.time.get_ticks()
        if now < self.invincible_until and (now // 100) % 2 == 0:
            # 0 = invisible, 255 = solid
            self.image.set_alpha(80)
        else:
            self.image.set_alpha(255)

    def animate(self):
        # use the time element to get now
        now = pg.time.get_ticks()
        if self.vel.length() > 0:
            # walking: switches between the 2 frames every 140 ms
            if now - self.last_update > 140:
                self.last_update = now
                self.current_frame = (self.current_frame + 1) % 2
        else:
            # standing still is the first frame
            self.current_frame = 0
        # the picture for the direction the player is facing
        self.image = self.frames[self.facing_name][self.current_frame]
    
    def update(self):
        now = pg.time.get_ticks()
        self.animate()
        if now < self.knock_until:
            # being knocked back: the keys don't matter for a moment
            self.vel = vec(self.knock_vel)
        else:
            # calls the get_keys function
            self.get_keys()
        self.col = int(self.pos.x // TILESIZE)
        self.row = int(self.pos.y // TILESIZE)
        self.rect.center = self.pos
        # distance = speed * time since last frame, usind dt makes the 
        # speed the same at any frame rate
        # x axis
        self.pos.x += self.vel.x * self.game.dt
        self.hit_rect.centerx = self.pos.x
        slide_axis(self, "x")
        collide_with_walls(self, self.game.all_walls, "x")
        # y axis
        self.pos.y += self.vel.y * self.game.dt
        self.hit_rect.centery = self.pos.y
        slide_axis(self, "y")
        collide_with_walls(self, self.game.all_walls, "y")
        self.rect.center = self.hit_rect.center
        # hits detects if the player has made contact with a collectible
        hits = pg.sprite.spritecollide(self, self.game.all_collectibles, True, collide_hit_rect)
        # if the player has hit a collectible
        if hits:
            # runs 10 times
            for i in range(10):
                # creates ten particles where the hit was detected
                # (spot of the coin)
                Particle(self.game, hits[0].rect.centerx, hits[0].rect.centery)
            self.game.coins += 1
            self.game.score += 1
            # plays the pickup_snd audio
            self.game.play_sound(self.game.pickup_snd)
        self.collect_powerups()
        # slides around wall corners first (for doorways), then does the
        # normal collisions with the walls
        # slide_around_corners(self)
        self.hit_rect.centerx = self.pos.x
        collide_with_walls(self, self.game.all_walls, "x")
        self.hit_rect.centery = self.pos.y
        collide_with_walls(self, self.game.all_walls, "y")
        self.rect.center = self.hit_rect.center
        self.check_doors()
        self.check_exit()
        # last in update() because this can move player to another room
        self.check_zones()
        self.mob_collide()
        self.flash()

class Wall(Sprite):
    def __init__(self, game, x, y):
        self.groups = game.all_sprites, game.all_walls
        Sprite.__init__(self, self.groups)
        self.game = game
        # the wall picture from the spritesheet (every wall shares this one image)
        self.image = game.sheet.get("wall")
        self.rect = self.image.get_rect()
        self.x = x*TILESIZE
        self.y = y*TILESIZE
        self.rect.x = self.x
        self.rect.y = self.y

class Particle(Sprite):
    def __init__(self, game, x, y, color=WHITE):
        self.groups = game.all_sprites, game.all_particles
        Sprite.__init__(self, self.groups)
        self.game = game
        # sets the size of the image as a surface an eighth of the tilesize
        self.image = pg.Surface((TILESIZE/8, TILESIZE/8))
        # colors the rectangle (white unless a color is given)
        self.image.fill(color)
        self.rect = self.image.get_rect()
        self.vel = vec(randint(-180, 180), randint(-180,180))
        self.pos = vec(x,y)
        # establishes the speed as a random integer between 1 and 3
        self.speed = randint(1,3)
        # creates countdown variable as a Cooldown class
        self.countdown = Timer()
        self.countdown.event_time = floor(pg.time.get_ticks()/1000)

    def update(self):
        # updates the position based on the speed and velocity
        self.pos += self.vel * self.speed * self.game.dt
        # if the countdown exceeds 1 second, executes the kill function
        if self.countdown.get_delta() > 1:
            # kills the particle
            self.kill()
        self.rect.x = self.pos.x
        self.rect.y = self.pos.y

class Collectible(Sprite):
    def __init__(self, game, x, y):
        self.groups = game.all_sprites, game.all_collectibles
        Sprite.__init__(self, self.groups)
        self.game = game
        # the coin's 2 frames (it spins) from the spritesheet
        self.idle_frames = [game.sheet.get("coin_0"), game.sheet.get("coin_1")]
        self.image = self.idle_frames[0]
        self.rect = self.image.get_rect()
        self.pos = vec(x*TILESIZE, y*TILESIZE)
        self.rect.x = self.pos.x
        self.rect.y = self.pos.y
        self.last_update = 0
        # starts the coins on different frames so that they don't all spin in sync
        self.current_frame = (x + y) % 2

    def animate(self):
        now = pg.time.get_ticks()
        if now - self.last_update > 350:
            self.last_update = now
            self.current_frame = (self.current_frame + 1) % len(self.idle_frames)
            self.image = self.idle_frames[self.current_frame]
    
    def update(self):
        self.animate()
        self.rect.x = self.pos.x
        self.rect.y = self.pos.y

class PowerUp(Sprite):
    # a power-up on the floor. walking over it picks it up:
    #   life: an extra life, used immediately
    #   speed: waits in the power-up slot, makes the player faster when used
    #   stun: waits in the power-up slot, freezes the mobs in the room when used
    def __init__(self, game, x, y, kind):
        self.groups = game.all_sprites, game.all_powerups
        Sprite.__init__(self, self.groups)
        self.game = game
        self.kind = kind
        self.image = game.sheet.get(f"pu_{kind}")
        self.rect = self.image.get_rect()
        self.base_y = y*TILESIZE
        self.rect.x = x*TILESIZE
        self.rect.y = self.base_y

    def collect(self, player):
        # returns True if the player picked it up
        if self.kind == "life":
            # can't have more than MAX_LIVES
            if player.lives >= MAX_LIVES:
                return False
            player.lives += 1
        else:
            # the power-up slot only holds one power-up
            if player.powerup is not None:
                return False
            player.powerup = self.kind
        self.kill()
        return True

    def update(self):
        # floats up and down a little so that it's easy to spot
        self.rect.y = self.base_y + round(sin(pg.time.get_ticks() / 250) * 3)
    
class Item(Sprite):
    # parent class for all items (things picked up and held in inventory)
    def __init__(self, game, x, y, color_name):
        self.groups = game.all_sprites, game.all_items
        Sprite.__init__(self, self.groups)
        self.game = game
        # the name of the item (for keys, the color of the key)
        self.color_name = color_name
        # top left corner of the tile (like walls and collectibles)
        self.pos = vec(x*TILESIZE, y*TILESIZE)
        self.image = self.make_image()
        self.rect = self.image.get_rect()
        self.rect.topleft = self.pos

    def sprite_name(self):
        # children say which sprite on the spritesheet is theirs
        return "coin_0"

    def make_image(self):
        return self.game.sheet.get(self.sprite_name())

    def drop(self, pos):
        # puts the item back at pos
        # vec(pos) makes a copy so that the item doesn't share a vector
        # with the key that replaced it
        self.pos = vec(pos)
        self.rect.topleft = self.pos
        # adds back the item so that it can be drawn and picked up again
        self.add(self.game.all_sprites, self.game.all_items)

class Key(Item):
    def sprite_name(self):
        return f"key_{self.color_name}"
    
class Tool(Item):
    # tools are items, so they are picked up and swapped like keys
    # unlike keys, a tool is never used up
    def __init__(self, game, x, y, tool_name):
        # the item's "color name" is just the tool's name
        Item.__init__(self, game, x, y, tool_name)
        self.tool_name = tool_name

    def sprite_name(self):
        return tool_sprite_name(self.color_name)

def tool_sprite_name(tool_name):
    # "bolt cutters" -> "tool_bolt_cutters"
    return "tool_" + tool_name.replace(" ", "_")

class Door(Sprite):
    def __init__(self, game, x, y, color_name):
        # doors are also in all_walls so they block player/mobs until unlocked
        self.groups = game.all_sprites, game.all_walls, game.all_doors
        Sprite.__init__(self, self.groups)
        self.game = game
        self.color_name = color_name
        # the room the door is in (and its pathfinding grid)
        self.room = game.room
        self.col = x
        self.row = y
        self.image = game.sheet.get(f"door_{color_name}")
        self.rect = self.image.get_rect()
        self.rect.x = x*TILESIZE
        self.rect.y = y*TILESIZE

    def unlock(self):
        # lets mob's pathfinding grid know the tile is walkable now
        self.room.grid[self.row][self.col].is_wall = False
        # removes the door from every group so it disappears and stops
        # blocking movement
        self.kill()

class Exit(Sprite):
    # the way out of the level, it has properties (boards, a chain, bolts...) and
    # each one is diabled by touching the exit while holding the right tool
    # when all of them are disabled the exit opens and walking into it beats the level.
    # which properties it has depends on the level (see LEVELS in settings.py)
    def __init__(self, game, x, y):
        # also in all_walls so that it blocks the player/mobs until it's open
        self.groups = game.all_sprites, game.all_walls, game.all_exits
        Sprite.__init__(self, self.groups)
        self.game = game
        self.room = game.room
        self.col = x
        self.row = y
        # property name: the tool that disables it (for this level)
        self.requirements = dict(game.level["exit_properties"])
        for name, tool in self.requirements.items():
            if f"exit_{name}" not in SPRITE_POSITIONS:
                raise ValueError(f"the exit doesn't have a property called {name}")
            if tool not in TOOL_TILES.values():
                raise ValueError(f"the exit needs the tool {tool}, which isn't in TOOL_TILES")
        # property name: True once it has been disabled
        self.properties = {name: False for name in self.requirements}
        self.is_open = False
        self.image = self.make_image()
        self.rect = self.image.get_rect()
        self.rect.x = x*TILESIZE
        self.rect.y = y*TILESIZE

    def make_image(self):
        sheet = self.game.sheet
        if self.is_open:
            # open: a glowing doorway
            return sheet.get("exit_open")
        # closed: the door, with a picture on top of it for every property that is
        # still active (so the exit gets less covered up as they get disabled).
        # copy() so that drawing on it doesn't change the shared picture
        image = sheet.get("exit_base").copy()
        for name, disabled in self.properties.items():
            if not disabled:
                image.blit(sheet.get(f"exit_{name}"), (0, 0))
        return image

    def use_tool(self, tool_name):
        changed = False
        for name, required_tool in self.requirements.items():
            # disables the properties that the tool works on (if still active)
            # the tool isn't used up, so inventory not affected
            if required_tool == tool_name and not self.properties[name]:
                self.properties[name] = True
                changed = True
        if changed:
            self.game.play_sound(self.game.pickup_snd)
            if all(self.properties.values()):
                self.is_open = True
                # an open exit no longer blocks movement, but the pathfinding
                # grid still treats as wall so mobs don't wander into it
                self.remove(self.room.all_walls)
            # redraws the exit so diabled properties are gone
            self.image = self.make_image()

    # draws the properties of the exit and the tool that each one needs in a
    # row, starting at x, y (the HUD calls this). returns the width it used
    def draw_status(self, surface, x, y):
        sheet = self.game.sheet
        slot = TILESIZE + 8
        gap = 8
        for i, (name, disabled) in enumerate(self.properties.items()):
            box = pg.Rect(x + i*(slot + gap), y, slot, slot)
            pg.draw.rect(surface, PANEL_COLOR, box)
            # each slot shows the tool that disables the property
            surface.blit(sheet.get(tool_sprite_name(self.requirements[name])), (box.x + 4, box.y + 4))
            if disabled:
                # dimmed with a green border and check mark = done
                dim = pg.Surface((slot, slot), pg.SRCALPHA)
                dim.fill((24, 22, 34, 170))
                surface.blit(dim, box.topleft)                
                pg.draw.rect(surface, GREEN, box, 2)
                surface.blit(sheet.get("check"), (box.x + 4, box.y + 4))
            else:
                pg.draw.rect(surface, DIM_GRAY, box, 2)            
            # the name of the property under its slot
            self.game.draw_text(name, 14, WHITE, box.centerx, box.bottom + 2, surface=surface)
        return len(self.properties)*(slot + gap) - gap

class Zone(Sprite):
    # stepping on a loading zone takes the player (or mob) to
    # the linked zone in another room
    def __init__(self, game, x, y, zone_id):
        self.groups = game.all_sprites, game.all_zones
        Sprite.__init__(self, self.groups)
        self.game = game
        # the room the zone is in (set_room points game.room
        # at the room that is being built)
        self.room = game.room
        # the digit used for the zone in the map file
        self.zone_id = zone_id
        self.col = x
        self.row = y
        # the zone on the other end - the World fills this in
        # once every room exists b/c the other room might not be built yet
        self.dest = None
        # (row,col) of the open tile next to the zone is where
        # whoever comes through the linked zone shows up
        # it's not the zone tile so that you don't instantly get sent back
        self.arrival = None
        # copy() so that writing the digit on it doesn't change the shared picture
        self.image = game.sheet.get("zone").copy()
        # the digit is drawn on the zone so that you can tell zones apart
        label = pg.font.Font(None, 22).render(zone_id, True, WHITE)
        self.image.blit(label, label.get_rect(center=(TILESIZE//2, TILESIZE//2)))
        self.rect = self.image.get_rect()
        self.rect.x = x*TILESIZE
        self.rect.y = y*TILESIZE

class Inventory:
    # holds a single item at a time
    def __init__(self, game):
        self.game = game
        self.item = None

    def is_empty(self):
        return self.item is None

    def add(self, new_item):
        # the old item (if any) is dropped where the new item originally was
        drop_pos = vec(new_item.pos)
        if self.item:
            self.item.drop(drop_pos)
        # removes the new item so it disappears, but it still exists
        # and is stored in the slot
        new_item.kill()
        self.item = new_item

    def clear(self):
        self.item = None

    def draw(self, surface, slot):
        # the box for the slot (the HUD says where it goes)
        pg.draw.rect(surface, PANEL_COLOR, slot)
        pg.draw.rect(surface, WHITE, slot, 2)
        # draws the held item inside the slot, centered        
        if self.item:
            surface.blit(self.item.image, (slot.centerx - TILESIZE//2, slot.centery - TILESIZE//2))        

class Node(Sprite):
    def __init__(self, row, col):
        self.row = row
        self.col = col
        self.is_wall = False
        self.is_start = False
        self.is_end = False
        self.visited = False
        self.in_queue = False
        # when a new node is discovered, its parent becomes the
        # node it came from
        self.parent = None

    # draws the nodes on the grid
    def draw(self, surface):
        # converts the map to gridlike rows and columns
        rect = (self.col*TILESIZE, self.row*TILESIZE, TILESIZE, TILESIZE)
        # if a node has the given attribute, sets its color to be drawn
        # categorizes the nodes visually
        if self.is_wall:
            color = BLACKISH
        elif self.is_start:
            color = GREEN
        elif self.is_end:
            color = RED
        elif self.visited:
            color = YELLOW
        elif self.in_queue:
            color = BLUE
        # detects if the node is in the path, hasn't been visited, and
        # isn't the end, so it must be the current tracing node
        elif self.parent and not self.visited and not self.is_end:
            color = ORANGE
        else:
            color = WHITE
        # draws the nodes and their outlines using their color and gray
        pg.draw.rect(surface, color, rect)
        pg.draw.rect(surface, GRAY, rect, 1)

    # gets the node's neighbors in the orthogonal directions
    def get_neighbors(self, grid, directions=None):
        neighbors = []
        # orthogonal directions
        # shuffle so BFS doesn't always prioritize one direction as opposed to another
        if directions is None:
            directions = [(-1,0), (1,0), (0,-1), (0,1)]
            shuffle(directions)
        # selects directions to find neighbors
        for dr, dc in directions:
            # adds the current node's position to the directions to get
            # the neighbor node's position
            r, c = self.row + dr, self.col + dc
            if 0 <= r < ROWS and 0 <= c < COLS:
                neighbor = grid[r][c]
                # detects if the node is an actually accessible tile and 
                # not just a wall
                if not neighbor.is_wall:
                    # adds neighbor to the neighbors list to compile all the neighbors
                    neighbors.append(neighbor)
        return neighbors

    def create_grid():
        # nested list comprehension
        # provides a compact way to create a 2D grid
        return [[Node(r, c) for c in range(COLS)] for r in range(ROWS)]

    def draw_all(surface, grid):
        # clears screen before each new frame is drawn
        surface.fill(WHITE)
        # draws all nodes in all rows
        for row in grid:
            for node in row:
                node.draw(surface)
        # updates the display surface to the screen so that the drawings
        # appear on screen
        pg.display.flip()

    # runs the breadth first search pathfinding algorithm
    def run_bfs(surface, grid, start_node, end_node):
        # deque = double ended queue - manages fast constant-time additions
        queue = deque([start_node])
        start_node.in_queue = True
        # creates a clock using pygame's built-in clock class
        clock = pg.time.Clock()
        while queue:
            # pygame event loop that keeps the algorithm constantly updating
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    pg.quit()
                    sys.exit()
            # removes and returns the first (leftmost) item from the deque
            current = queue.popleft()
            current.visited = True
            # detects if the deque has reached the end node
            if current == end_node:
                # reconstruct the shortest path using the parent pointers
                # declares temp as the current's parent
                temp = current.parent
                # if temp exists and is not the start node, we establish the path of the node
                while temp and temp != start_node:
                    # clears visited path to show an orange path
                    temp.visited = False
                    Node.draw_all(surface, grid)
                    clock.tick(30)
                    # continues the parent chain
                    temp = temp.parent
                return True
            for neighbor in current.get_neighbors(grid):
                if not neighbor.in_queue and not neighbor.visited and neighbor != start_node():
                    neighbor.in_queue = True
                    neighbor.parent = current
                    queue.append(neighbor)
            # redraws grid
            Node.draw_all(surface, grid)
            # limits the visualization speed to 60 fps
            clock.tick(60)
        # no path found
        return False

    # reminder to add comments here
    def main():
        pg.init()
        surface = pg.display.set_mode((WIDTH, HEIGHT))
        clock = pg.time.Clock()
        grid = Node.create_grid()
        # set default start and end nodes
        start_node = grid[5][5]
        end_node = grid[20][30]
        start_node.is_start = True
        end_node.is_end = True
        running = True
        path_found = False
        while running:
            surface.fill(WHITE)
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    pg.quit()
                    sys.exit()
            #     # keyboard triggers
            #     if event.type == pg.KEYDOWN:
            #         if event.key == pg.K_SPACE and not path_found:
            #             path_found = Node.run_bfs(surface, grid, start_node, end_node)
            #         elif event.key == pg.K_r:  # Reset grid
            #             grid = Node.create_grid()
            #             start_node = grid[5][5]
            #             end_node = grid[25][25]
            #             start_node.is_start = True
            #             end_node.is_end = True
            #             path_found = False
            # Node.draw_all(surface, grid)
            # clock.tick(60)
        Mob.update_position_towards_player(grid, Player)
        Node.draw_all(surface, grid)
        pg.display.flip()
        clock.tick(60)


class Mob(Sprite):
    def __init__(self, game, x, y, kind="walker"):
        self.groups = game.all_sprites, game.all_mobs
        Sprite.__init__(self, self.groups)
        self.game = game
        # the room the mob is currently in, mobs can leave their room 
        # thru loading zones, so each mob tracks its own room
        self.room = game.room
        # the type of mob (see MOB_TYPES in settings.py): how fast it is, how
        # much damage it does, and how it hunts
        self.kind = kind
        stats = MOB_TYPES[kind]
        self.base_speed = stats["speed"]
        self.speed = self.base_speed
        self.damage = stats["damage"]
        self.default_role = stats["role"]
        # the walking pictures for this type of mob from the spritesheet
        self.idle_frames = [game.sheet.get(f"mob_{kind}_0"), game.sheet.get(f"mob_{kind}_1")]
        self.image = self.idle_frames[0]
        self.rect = self.image.get_rect()
        self.hit_rect = MOB_HIT_RECT.copy()
        # establishes velocity as a vector with no magnitude or direction
        self.vel = vec(0,0)
        # establishes position as a vector with x and y
        self.pos = vec((x+0.5)*TILESIZE,(y+0.5)*TILESIZE)
        self.target_pos = vec(self.pos)
        self.hit_rect.center = self.pos
        self.col = x
        self.row = y
        self.last_update = 0
        self.current_frame = 0
        # the time (pg.time.get_ticks()) when the mob can move again
        # (stun power-up, or after it hits the player)
        self.stun_until = 0

    def is_stunned(self):
        return pg.time.get_ticks() < self.stun_until

    def animate(self):
        # use the time element to get now
        now = pg.time.get_ticks()
        # checks whether 250ms have elapsed between the last update and now
        if now - self.last_update > 250:
            self.last_update = now
            self.current_frame = (self.current_frame + 1) % len(self.idle_frames)
            self.image = self.idle_frames[self.current_frame]
    
    def get_role(self):
        # shares out the roles so that mobs of the same type don't all do the
        # same thing: every mob in the room with the same default role that is
        # ahead of this one in the group moves this one to the next role
        mates = [mob for mob in self.room.all_mobs.sprites() if mob.default_role == self.default_role]
        k = mates.index(self) if self in mates else 0
        return ROLES[(ROLES.index(self.default_role) + k) % len(ROLES)]

    def get_goal(self, player):
        # the tile that the mob is trying to get to, as (room name, row, col).
        # the mobs don't all go for the player's tile, which would make them
        # all take the same path and bunch up into one mob. instead they pinch
        # the player: one goes straight for them, one goes for the spot in
        # front of them, and one goes for the spot behind them
        player_tile = (player.room.name, player.row, player.col)
        # in another room: the path goes through the loading zones, and
        # it's the same for everyone
        if player.room is not self.room:
            return player_tile
        # close enough: stop pinching and go in for the hit
        if abs(self.row - player.row) + abs(self.col - player.col) <= PINCH_RANGE:
            return player_tile
        role = self.get_role()
        if role == "chaser":
            return player_tile
        # the direction the player is facing as (row change, col change).
        # the flanker goes for the opposite side
        dr, dc = player.facing
        if role == "flanker":
            dr, dc = -dr, -dc
        # walks up to PINCH_AHEAD tiles from the player in that direction,
        # stopping before a wall (or a loading zone)
        row, col = player.row, player.col
        for i in range(PINCH_AHEAD):
            r, c = row + dr, col + dc
            if not (0 <= r < ROWS and 0 <= c < COLS):
                break
            if self.room.grid[r][c].is_wall or (r, c) in self.room.zones:
                break
            row, col = r, c
        return (self.room.name, row, col)

    # used autocomplete by creating a chase method using pos vectors
    # and obj as a parameter
    def update_position_towards_player(self, player):
        world = self.game.world
        # a tile needs the room name because the same row and col
        # exist in every room
        start = (self.room.name, self.row, self.col)
        goal = self.get_goal(player)
        # detects if mob is already on its goal tile
        if start == goal:
            return
        # only search for a new step if reached target pos
        if self.pos == self.target_pos:
            # the tiles that other mobs are on (or heading to). the path avoids
            # them, so that the mobs spread out instead of following each other
            # in a line (but the goal itself is never blocked)
            blocked = {(self.room.name, mob.row, mob.col) for mob in self.room.all_mobs if mob is not self}
            blocked.discard(goal)
            # the path can go thru loading zones into other rooms
            path = world.find_path(start, goal, self.get_directions(player), blocked)
            if path is None:
                # the other mobs are in the way (e.g. in a hallway), so go
                # through them. the goal might also not be reachable
                path = world.find_path(start, goal, self.get_directions(player))
            if path is None and goal[1:] != (player.row, player.col):
                # couldn't get to the spot ahead of/behind the player, so
                # just chase the player instead
                path = world.find_path(start, (player.room.name, player.row, player.col), self.get_directions(player))
            if path and len(path) > 1:
                # path[0] is the start tile and path[1] is the next step
                next_room, next_row, next_col = path[1]
                if next_room != self.room.name:
                    # the next step is on the other side of a
                    # loading zone, so the mob goes thru it
                    world.move_to_room(self, world.rooms[next_room], next_row, next_col)
                else:
                    self.row = next_row
                    self.col = next_col
                    # set the target for mob to glide toward
                    # +0.5 so it glides to the center of the tile
                    self.target_pos = vec((self.col+0.5)*TILESIZE, (self.row+0.5)*TILESIZE)

    def get_directions(self, player):
        # when the player is in another room, "the axis that is"
        # farther away means nothing, so returning None makes the
        # pathfinding shuffle all four directions
        if player.room is not self.room:
            return None
        # prioritize the axis where the mob is farther from the player
        # listing the directions in a certain order makes the mob prioritize
        # one of them 
        dr = abs(player.row - self.row)
        dc = abs(player.col - self.col)
        vertical = [(-1,0), (1,0)]
        horizontal = [(0,-1), (0,1)]
        # shuffling inside each axis removes any x/y axis bias
        shuffle(vertical)
        shuffle(horizontal)
        if dc > dr:
            return horizontal + vertical
        elif dr > dc:
            return vertical + horizontal
        else:
            # equal distance on both axes
            directions = [vertical, horizontal]
            shuffle(directions)
            return directions[0] + directions[1]

    def update(self):
        self.animate()
        # the speed depends on the level, the difficulty, and how much the
        # timer has sped the mobs up
        self.speed = self.base_speed * self.game.mob_speed_mult
        if self.is_stunned():
            # frozen: doesn't think or move until the stun is over
            self.rect.center = self.pos
            self.hit_rect.center = self.pos
            return
        # call the function to update row and col towards player
        # continuously check for the next step
        if hasattr(self.game, 'world') and hasattr(self.game, 'player'):
            self.update_position_towards_player(self.game.player)
        # if mob isn't at target_pos, glide toward it
        # (rather than clunky tile movement)
        if self.pos != self.target_pos:
            # vector which is the difference in position between
            # target_pos and pos to find the direction
            dir = self.target_pos - self.pos
            if dir.length() > 0:
                # converts dir to a unit vector
                dir = dir.normalize()
                # position equation based on speed and time
                self.pos += dir * self.speed * self.game.dt
                # snap to target if extremely close to prevent jittering
                if (self.target_pos - self.pos).length() < (self.speed * self.game.dt):
                    self.pos = vec(self.target_pos)
        old_pos = vec(self.pos)
        self.rect.center = self.pos
        self.hit_rect.centerx = self.pos.x
        # stops mob when it collides with a wall in the x direction 
        collide_with_walls(self, self.room.all_walls, "x")
        self.hit_rect.centery = self.pos.y
        # stops mob when it collides with a wall in the y direction
        collide_with_walls(self, self.room.all_walls, "y")
        self.rect.center = self.hit_rect.center
        # if a wall blocks the mob's movement, resets target so
        # mob doesn't freeze
        if self.pos.x != old_pos.x or self.pos.y != old_pos.y:
            self.col = int((self.pos.x / TILESIZE))
            self.row = int((self.pos.y / TILESIZE))
            if self.pos != self.target_pos:
                self.target_pos = vec(self.pos)
        else:
            if self.pos == self.target_pos:
                self.col = int((self.pos.x / TILESIZE))
                self.row = int((self.pos.y / TILESIZE))