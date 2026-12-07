import pygame as pg
from settings import *
from pygame.sprite import Sprite
from utils import *

from random import randint, shuffle
from collections import deque
import sys

# os = operating system, which on this device, is Windows
from os import path

# creates a vector
vec = pg.math.Vector2

def collide_hit_rect(one, two):
    return one.hit_rect.colliderect(two.rect)

def collide_with_walls(sprite, group, dir):
    # checks if the direction is x for x collisions
    if dir == "x":
        # checks to see if we hav ecollide with hitrects
        # False means don't delete the object after colliding
        # collide_hit_rect is the argument that determines that the 
        # sprites actually collided
        hits = pg.sprite.spritecollide(sprite, group, False, collide_hit_rect)
        if hits:
            # checks to see if we are to the left of the wall
            if hits[0].rect.centerx > sprite.hit_rect.centerx:
                # reposition the player (sprite) to the left side of wall
                sprite.pos.x = hits[0].rect.left - sprite.hit_rect.width / 2
            if hits[0].rect.centerx < sprite.hit_rect.centerx:
                sprite.pos.x = hits[0].rect.right + sprite.hit_rect.width / 2
            sprite.vel.x = 0
            sprite.hit_rect.centerx = sprite.pos.x
    # checks if the direction is y for y collisions
    if dir == "y":
        hits = pg.sprite.spritecollide(sprite, group, False, collide_hit_rect)
        if hits:
            # checks to see if we are above the wall
            if hits[0].rect.centery > sprite.hit_rect.centery:
                # reposition the player (sprite) to the top of wall
                sprite.pos.y = hits[0].rect.top - sprite.hit_rect.height / 2
            # checks to see if we are below the wall
            if hits[0].rect.centery < sprite.hit_rect.centery:
                # reposition the player (sprite) to the bottom of wall
                sprite.pos.y = hits[0].rect.bottom + sprite.hit_rect.height / 2
            # sets the y velocity to 0 to stop the player from continuing moving
            sprite.vel.y = 0
            sprite.hit_rect.centery = sprite.pos.y

class Player(Sprite):
    # game is a parameter so that we can pass things between files
    def __init__(self, game, x, y):
        self.groups = game.all_sprites
        # pass self.groups in Sprite so that game can leverage groups
        Sprite.__init__(self, self.groups)
        self.game = game
        # creates a spritesheet using sprite_sheet.png
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        # calls the load_images function through self
        self.load_images()
        # establishes the size of the image to have dimensions of TILESIZE
        self.image = pg.Surface((TILESIZE, TILESIZE))
        # gets the image from self.spritesheet to display it onscreen
        self.image = self.spritesheet.get_image(0,0,TILESIZE,TILESIZE)
        # self.image.set_colorkey(BLACK)
        # colors the rectangle with the designated color WHITE
        # self.image.fill(WHITE)
        self.rect = self.image.get_rect()
        self.hit_rect = PLAYER_HIT_RECT.copy()
        # establishes velocity as a vector (in pixels per second)
        # set straight from keys every frame, so no acceleration
        self.vel = vec(0,0)
        # establishes position as a vector with x and y
        self.pos = vec((x+0.5)*TILESIZE,(y+0.5)*TILESIZE)
        # self.vx, self.vy = 0,0
        # self.x = x*TILESIZE
        # self.y = y*TILESIZE
        self.last_update = 0
        self.current_frame = 0
        # print("player initialized...")
        # print(self.rect.x)
        # print(self.rect.y)
        self.collectibles = 0
        # self.jumping = False
        # inventory with one slot
        self.inventory = Inventory(game)
        # lives system
        self.lives = PLAYER_LIVES
        # the time when the player can be hurt again
        # 0 would hurt them immediately again and not give them a chance to recover
        self.invincible_until = 0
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
        # moving diagonally gives a vector of length ~1.41 instead of 1
        # which would make diagonal movement faster -> normalize() makes the
        # length 1 again 
        if move.length() > 0:
            move = move.normalize()
        # sets the velocity straight from the input every frame: full speed
        # while a key is held and stops right away when released
        self.vel = move * PLAYER_SPEED
        # if spacebar is pressed
        # if keys[pg.K_SPACE]:
        #     # run jump function
        #     self.jump()
        # detects if the player is moving in both x and y directions (diagonally)
        # if self.vel.x != 0 and self.vel.y != vec(0,0):
        #     self.vel *= 0.7071
            # self.vel.normalize()
        # if self.vx != 0 and self.vy != 0:
        #     # changes the speed in the x and y directions so that moving diagonally is not faster
        #     # than moving in one direction
        #     # 0.7071 ~= 1/sqrt(2)
        #     self.vx *= 0.7071
        #     self.vy *= 0.7071
        # print(keys[pg.K_LEFT])
    
    def pick_up(self):
        # picks up the closest item within reach when E is pressed
        reach = self.hit_rect.inflate(TILESIZE, TILESIZE)
        nearby = [item for item in self.game.all_items if reach.colliderect(item.rect)]
        if nearby:
            closest = min(nearby, key=lambda item: (vec(item.rect.center) - self.pos).length())
            # if the slot is full, the old item gets dropped where the new one was
            self.inventory.add(closest)
            self.game.pickup_snd.play()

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
            self.game.win()
    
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
    
    # def jump(self):
    #     # jump only if standing on a platform
    #     self.rect.y += 2
    #     # detects collision with blocks being jumped on
    #     hits = pg.sprite.spritecollide(self, self.game.all_walls, False)
    #     self.rect.y -= 2
    #     if hits and not self.jumping:
    #         # plays the jumping sound
    #         self.game.jump_sound.play()
    #         self.jumping = True
    #         # falling down from jump
    #         self.vel.y = -PLAYER_JUMP
    
    # def is_jumping(self):
    #     if self.vel.y > 0:
    #         hits = pg.sprite.spritecollide(self, self.game.all_walls, False)
    #         if hits:
    #             self.jumping = False

    def mob_collide(self):
        now = pg.time.get_ticks()
        # while invincible, touching a mob does nothing
        # without this, the mob would still overlap with the player on the 
        # next frame and take all the lives extremely quickly
        if now < self.invincible_until:
            return
        hits = pg.sprite.spritecollide(self, self.game.all_mobs, False)
        if hits:
            # one life is lost per hit, even if more than one mob is touching
            self.lives -= 1
            if self.lives <= 0:
                print("you lost all your lives")
                pg.quit()
                sys.exit()
            # starts the invincibility timer
            self.invincible_until = now + PLAYER_INVINCIBLE_TIME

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
        # checks if the direction the player has been changed from "none"
        if dir == "none":
            # checks whether 350ms have elapsed between the last update and now
            if now - self.last_update > 350:
                self.last_update = now
                self.current_frame = (self.current_frame + 1) % len(self.idle_frames)
                bottom = self.rect.bottom
                self.image = self.idle_frames[self.current_frame]
                # establishes BLACK as the color that will be filtered out of the sprite
                self.image.set_colorkey(BLACK)
                self.rect = self.image.get_rect()
                self.rect.bottom = bottom
        # checks if the direction the player is moving in is "left"
        elif dir == "left":
            # if it is, the sprite won't animate between frames and will remain still
            pass
    
    def load_images(self):
        self.idle_frames = [self.spritesheet.get_image(0,0,TILESIZE, TILESIZE),
                            self.spritesheet.get_image(TILESIZE,0,TILESIZE, TILESIZE)
                            ]
    
    def update(self):
        # calls the get_keys function
        self.animate()
        # self.is_jumping()
        self.get_keys()
        self.col = int(self.pos.x // TILESIZE)
        self.row = int(self.pos.y // TILESIZE)
        self.rect.center = self.pos
        # distance = speed * time since last frame, usind dt makes the 
        # speed the same at any frame rate
        self.pos += self.vel * self.game.dt
        # hits detects if the player has made contact with a collectible
        hits = pg.sprite.spritecollide(self, self.game.all_collectibles, True, collide_hit_rect)
        # if the player has hit a collectible
        if hits:
            # runs 10 times
            for i in range(10):
                # creates ten particles where the hit was detected
                # (spot of the coin)
                Particle(self.game, hits[0].rect.centerx, hits[0].rect.centery)
            self.collectibles += 1
            self.game.score += 1
            # plays the pickup_snd audio
            self.game.pickup_snd.play()
        # self.pos += self.vel * self.game.dt
        self.hit_rect.centerx = self.pos.x
        collide_with_walls(self, self.game.all_walls, "x")
        self.hit_rect.centery = self.pos.y
        collide_with_walls(self, self.game.all_walls, "y")
        self.rect.center = self.hit_rect.center
        self.check_doors()
        self.check_exit()
        # if collide_with_walls(self, self.game.all_walls, 'y'):
        #     self.jumping = False
        # last in update() because this can move player to another room
        self.check_zones()
        self.mob_collide()
        self.flash()


class Wall(Sprite):
    def __init__(self, game, x, y):
        self.groups = game.all_sprites, game.all_walls
        Sprite.__init__(self, self.groups)
        self.game = game
        # creates a spritesheet using sprite_sheet.png
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        # calls the load_images function through self
        self.load_images()
        self.image = pg.Surface((TILESIZE, TILESIZE))
        # gets the image from self.spritesheet to display it onscreen
        self.image = self.spritesheet.get_image(0,0,TILESIZE,TILESIZE)
        # colors the rectangle with the designated color GREEN
        # self.image.fill(GREEN)
        self.rect = self.image.get_rect()
        self.speed = 0
        self.vx, self.vy = 0,0
        self.x = x*TILESIZE
        self.y = y*TILESIZE
        self.rect.x = self.x
        self.rect.y = self.y
        # print("wall initialized")
        # print(self.rect.x)
        # print(self.rect.y)
        self.last_update = 0
        self.current_frame = 0
    
    # the same animate and load_images function are repeatedly used for all the classes
    # maybe a parent class that already has it???
    def animate(self):
        # use the time element to get now
        now = pg.time.get_ticks()
        # checks whether 350ms have elapsed between the last update and now
        if now - self.last_update > 350:
            self.last_update = now
            self.current_frame = (self.current_frame + 1) % len(self.idle_frames)
            bottom = self.rect.bottom
            self.image = self.idle_frames[self.current_frame]
            # establishes BLACK as the color that will be filtered out of the sprite
            self.image.set_colorkey(BLACK)
            self.rect = self.image.get_rect()
            self.rect.bottom = bottom

    def load_images(self):
        self.idle_frames = [self.spritesheet.get_image(4*TILESIZE,0,TILESIZE, TILESIZE)
                            ]

    def update(self):
        self.animate()
        self.x += self.vx * self.game.dt * self.speed
        self.rect.x = self.x
        self.y += self.vy * self.game.dt * self.speed
        self.rect.y = self.y

class Particle(Sprite):
    def __init__(self, game, x, y):
        self.groups = game.all_sprites, game.all_particles
        Sprite.__init__(self, self.groups)
        self.game = game
        # creates a spritesheet using sprite_sheet.png
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        # sets the size of the image as a surface an eighth of the tilesize
        self.image = pg.Surface((TILESIZE/8, TILESIZE/8))
        # colors the rectangle with the designated color GREEN
        self.image.fill(WHITE)
        self.rect = self.image.get_rect()
        self.vel = vec(randint(-180, 180), randint(-180,180))
        self.pos = vec(x,y)
        # establishes the speed as a random integer between 1 and 3
        self.speed = randint(1,3)
        # creates countdown variable as a Cooldown class
        self.countdown = Timer()
        self.countdown.event_time = floor(pg.time.get_ticks()/1000)
        # print(self.pos.x)
        # print(self.pos.y)

    def update(self):
        # print(self.countdown.get_delta())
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
        # creates a spritesheet using sprite_sheet.png
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        # calls the load_images function through self
        self.load_images()
        # self.image = pg.Surface((TILESIZE, TILESIZE))
        # gets the image from self.spritesheet to display it onscreen
        self.image = self.spritesheet.get_image(0,0,TILESIZE, TILESIZE)
        # colors the rectangle with the designated color GREEN
        # self.image.fill(GREEN)
        self.rect = self.image.get_rect()
        self.image.set_colorkey(BLACK)
        self.pos = vec(x*TILESIZE, y*TILESIZE)
        # self.x = x*TILESIZE
        # self.y = y*TILESIZE
        self.rect.x = self.pos.x
        self.rect.y = self.pos.y
        # print("collectible initialized")
        # print(self.rect.x)
        # print(self.rect.y)
        self.last_update = 0
        self.current_frame = 0

    def load_images(self):
        self.idle_frames = [self.spritesheet.get_image(5*TILESIZE,0,TILESIZE, TILESIZE),
                            ]

    def animate(self):
        now = pg.time.get_ticks()
        if now - self.last_update > 350:
            self.last_update = now
            self.current_frame = (self.current_frame + 1) % len(self.idle_frames)
            bottom = self.rect.bottom
            self.image = self.idle_frames[self.current_frame]
            # establishes BLACK as the color that will be filtered out of the sprite
            self.image.set_colorkey(BLACK)
            self.rect = self.image.get_rect()
            self.rect.bottom = bottom
    
    def update(self):
        self.animate()
        self.rect.x = self.pos.x
        self.rect.y = self.pos.y

# the tools are drawn with shapes
# each shape is drawn twice, with black outline first and then colored
# shape on top so the tools show up on any bg
def make_tool_image(tool_name):
    image = pg.Surface((TILESIZE, TILESIZE), pg.SRCALPHA)
    color = TOOL_COLORS[tool_name]
    if tool_name == "crowbar":
        # a long bar with a hooked end
        for c, width in ((BLACK, 8), (color, 4)):
            pg.draw.line(image, c, (6, 27), (23, 10), width)
            pg.draw.line(image, c, (23, 10), (28, 14), width)
    elif tool_name == "bolt cutters":
        # two jaws (top) and two handles (bottom) meeting at a pivot
        for c, width in ((BLACK, 8), (color, 4)):
            pg.draw.line(image, c, (16, 17), (8, 4), width)
            pg.draw.line(image, c, (16, 17), (24, 4), width)
            pg.draw.line(image, c, (16, 17), (7, 29), width)
            pg.draw.line(image, c, (16, 17), (25, 29), width)
    elif tool_name == "wrench":
        # a round head with a notch in it and a handle
        for c, width, radius in ((BLACK, 8, 9), (color, 4, 7)):
            pg.draw.line(image, c, (6, 27), (18, 15), width)
            pg.draw.circle(image, c, (22, 10), radius)
        pg.draw.circle(image, BLACK, (26, 6), 3)
    else:
        # a tool without a drawing is a colored square
        image.fill(color)
    return image    

# the exit's status panel drawns the same tool images over and over, so
# they are only made once
tool_images = {}
def get_tool_image(tool_name):
    if tool_name not in tool_images:
        tool_images[tool_name] = make_tool_image(tool_name)
    return tool_images[tool_name]

class Item(Sprite):
    # parent class for all items (things picked up and held in inventory)
    # the colors that the item names turn into
    # children can use a diff dictionary
    colors = KEY_COLORS

    def __init__(self, game, x, y, color_name):
        self.groups = game.all_sprites, game.all_items
        Sprite.__init__(self, self.groups)
        self.game = game
        self.color_name = color_name
        self.color = self.colors[color_name]
        # top left corner of the tile (like walls and collectibles)
        self.pos = vec(x*TILESIZE, y*TILESIZE)
        self.image = self.make_image()
        self.rect = self.image.get_rect()
        self.rect.topleft = self.pos

    def make_image(self):
        # children override this so that they can draw themselves
        image = pg.Surface((TILESIZE, TILESIZE))
        image.fill(self.color)
        return image

    def drop(self, pos):
        # puts the item back at pos
        # vec(pos) makes a copy so that the item doesn't share a vector
        # with the key that replaced it
        self.pos = vec(pos)
        self.rect.topleft = self.pos
        # adds back the item so that it can be drawn and picked up again
        self.add(self.game.all_sprites, self.game.all_items)

class Key(Item):
    def make_image(self):
        image = pg.Surface((TILESIZE, TILESIZE), pg.SRCALPHA)
        # black outline drawn first (so key shows up on any bg)
        pg.draw.circle(image, BLACK, (9, 16), 8)
        pg.draw.rect(image, BLACK, (13, 13, 18, 6))
        pg.draw.rect(image, BLACK, (21, 17, 5, 9))
        pg.draw.circle(image, self.color, (9,16), 6)
        pg.draw.rect(image, self.color, (14, 14, 16, 4))
        pg.draw.rect(image, self.color, (22, 17, 3, 7))
        # keyhole
        pg.draw.circle(image, BLACK, (9,16), 2)
        return image

class Tool(Item):
    # tools are items, so they are picked up and swapped like keys
    # unlike keys, a tool is never used up
    colors = TOOL_COLORS

    def __init__(self, game, x, y, tool_name):
        # the item's "color name" is just the tool's name
        Item.__init__(self, game, x, y, tool_name)
        self.tool_name = tool_name

    def make_image(self):
        return make_tool_image(self.color_name)

class Door(Sprite):
    def __init__(self, game, x, y, color_name):
        # doors are also in all_walls so they block player/mobs until unlocked
        self.groups = game.all_sprites, game.all_walls, game.all_doors
        Sprite.__init__(self, self.groups)
        self.game = game
        self.color_name = color_name
        self.color = KEY_COLORS[color_name]
        # the room the door is in (and its pathfinding grid)
        self.room = game.room
        self.col = x
        self.row = y
        self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image.fill(self.color)
        pg.draw.rect(self.image, BLACK, self.image.get_rect(), 3)
        # keyhole
        pg.draw.circle(self.image, BLACK, (TILESIZE//2, TILESIZE//2 - 3), 4)
        pg.draw.rect(self.image, BLACK, (TILESIZE//2 - 2, TILESIZE//2, 5, 8))
        self.rect = self.image.get_rect()
        self.rect.x = x*TILESIZE
        self.rect.y = y*TILESIZE

    def unlock(self):
        # lets mob's pathfinding grid know the tile is walkable now
        self.room.grid[self.row][self.col].is_wall = False
        # removes the door from every group so it disappears and stops
        # blocking movement
        self.kill()

# what each property of the exit looks like, these are drawn on top
# of the exit's door while the property is still active, so the exit gets
# less covered up as the properties are disabled
def draw_bolts(image):
    # four rusty bolts, one in each corner
    for x, y in ((6,6), (26,6), (6,26), (26, 26)):
        pg.draw.circle(image, BLACK, (x,y), 5)
        pg.draw.circle(image, (150, 90, 60), (x,y), 3)

def draw_chain(image):
    # a chain of links across the middle
    for x in range(2, 30, 9):
        link = pg.Rect(x, 12, 11, 8)
        pg.draw.ellipse(image, BLACK, link)
        pg.draw.ellipse(image, (190, 190, 190), link, 2)

def draw_boards(image):
    # two planks nailed across the door in an X
    for c, width in ((BLACK, 8), ((205, 170, 125), 5)):
        pg.draw.line(image, c, (2, 5), (30, 27), width)
        pg.draw.line(image, c, (2, 27), (30, 5), width)

PROPERTY_DRAWERS = {"bolts": draw_bolts, "chain": draw_chain, "boards": draw_boards}

class Exit(Sprite):
    # the way out of the level, it has properties (boards, a chain, bolts) and
    # each one is diabled by touching the exit while holding the right tool
    # when all of them are disabled the exit opens and walking into it wins
    def __init__(self, game, x, y):
        # also in all_walls so that it blocks the player/mobs until it's open
        self.groups = game.all_sprites, game.all_walls, game.all_exits
        Sprite.__init__(self, self.groups)
        self.game = game
        self.room = game.room
        self.col = x
        self.row = y
        # property name: True once it has been disabled
        self.properties = {name: False for name in EXIT_PROPERTIES}
        for name, tool in EXIT_PROPERTIES.items():
            if name not in PROPERTY_DRAWERS:
                raise ValueError(f"EXIT_PROPERTIES has {name}, but the exit only know {list(PROPERTY_DRAWERS)}")
            if tool not in TOOL_COLORS:
                raise ValueError(f"EXIT_PROPERTIES needs the tool {tool}, which isn't in TOOL_COLORS")
        self.is_open = False
        self.image = self.make_image()
        self.rect = self.image.get_rect()
        self.rect.x = x*TILESIZE
        self.rect.y = y*TILESIZE
        # a see-through dark square, drawn over the tools in the status panel
        # once their property is disabled
        self.dim = pg.Surface((TILESIZE, TILESIZE), pg.SRCALPHA)
        self.dim.fill((30, 30, 30, 170))

    def make_image(self):
        image = pg.Surface((TILESIZE, TILESIZE))
        if self.is_open:
            # open, so a bright green doorway
            image.fill(GREEN)
            pg.draw.rect(image, WHITE, image.get_rect(), 2)
            label = pg.font.Font(None, 16).render("EXIT", True, WHITE)
            image.blit(label, label.get_rect(center=(TILESIZE//2, TILESIZE//2)))
            return image
        # closed, a wooden door
        image.fill((110, 70, 35))
        pg.draw.rect(image, BLACK, image.get_rect(), 3)
        pg.draw.line(image, (80, 50, 25), (TILESIZE//2, 4), (TILESIZE//2, TILESIZE-5), 2)
        # draws the properties that are still active
        for name, draw in PROPERTY_DRAWERS.items():
            if name in self.properties and not self.properties[name]:
                draw(image)
        return image

    def use_tool(self, tool_name):
        changed = False
        for name, required_tool in EXIT_PROPERTIES.items():
            # disables the properties that the tool works on (if still active)
            # the tool isn't used up, so inventory not affected
            if required_tool == tool_name and not self.properties[name]:
                self.properties[name] = True
                changed = True
        if changed:
            self.game.pickup_snd.play()
            if all(self.properties.values()):
                self.is_open = True
                # an open exit no longer blocks movement, but the pathfinding
                # grid still treats as wall so mobs don't wander into it
                self.remove(self.room.all_walls)
            # redraws the exit so diabled properties are gone
            self.image = self.make_image()

    # a panel in the bottom left corner that always shows the properties
    # of the exit and the tool that each one needs
    def draw_status(self, surface):
        slot = TILESIZE + 8
        gap = 8
        count = len(self.properties)
        width = count*(slot + gap) + gap
        panel = pg.Rect(WIDTH - width - 6, HEIGHT - 94, width, 88)
        pg.draw.rect(surface, BLACKISH, panel)
        pg.draw.rect(surface, WHITE, panel, 2)
        self.game.draw_text("Exit locks", 18, WHITE, panel.centerx, panel.y + 4)
        for i, (name, disabled) in enumerate(self.properties.items()):
            box = pg.Rect(panel.x + gap + i*(slot + gap), panel.y + 28, slot, slot)
            # each slot shows the tool that disables the property
            image = get_tool_image(EXIT_PROPERTIES[name])
            surface.blit(image, (box.x + 4, box.y + 4))
            if disabled:
                # dimmed with a green border and check mark = done
                surface.blit(self.dim, (box.x + 4, box.y + 4))
                pg.draw.rect(surface, GREEN, box, 2)
                pg.draw.line(surface, GREEN, (box.x + 9, box.y + 21), (box.x + 17, box.y + 30), 4)
                pg.draw.line(surface, GREEN, (box.x + 17, box.y + 30), (box.x + 32, box.y + 10), 4)
            else:
                pg.draw.rect(surface, GRAY, box, 2)
            # the name of the property under its slot
            self.game.draw_text(name, 14, WHITE, box.centerx, box.bottom + 2)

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
        self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image.fill(ZONE_COLOR)
        pg.draw.rect(self.image, WHITE, self.image.get_rect(), 2)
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

    def draw(self, surface):
        # label above the slot and the box for the slot
        self.game.draw_text("Item", 18, WHITE, 36, 4)
        slot = pg.Rect(10, 28, TILESIZE + 12, TILESIZE + 12)
        pg.draw.rect(surface, BLACKISH, slot)
        pg.draw.rect(surface, WHITE, slot, 2)
        # draws the held item inside the slot with a 6px margin on each side
        if self.item:
            surface.blit(self.item.image, (slot.x + 6, slot.y + 6))
        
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
    def __init__(self, game, x, y):
        self.groups = game.all_sprites, game.all_mobs
        Sprite.__init__(self, self.groups)
        self.game = game
        # the room the mob is currently in, mobs can leave their room 
        # thru loading zones, so each mob tracks its own room
        self.room = game.room
        # creates a spritesheet using sprite_sheet.png
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        # calls the load_images function through self
        self.load_images()
        # establishes the size of the image to have dimensions of TILESIZE
        self.image = pg.Surface((TILESIZE, TILESIZE))
        # gets the image from self.spritesheet to display it onscreen
        self.image = self.spritesheet.get_image(0,0,TILESIZE,TILESIZE)
        self.rect = self.image.get_rect()
        self.speed = 150
        self.hit_rect = MOB_HIT_RECT.copy()
        # establishes velocity as a vector with no magnitude or direction
        self.vel = vec(0,0)
        # establishes position as a vector with x and y
        self.pos = vec((x+0.5)*TILESIZE,(y+0.5)*TILESIZE)
        self.target_pos = vec(self.pos)
        self.col = x
        self.row = y
        # print("mob initialized")
        # print(self.rect.x)
        # print(self.rect.y)
        self.last_update = 0
        self.current_frame = 0
        self.last_move = 0
        self.move_delay = 200

    def load_images(self):
        self.idle_frames = [self.spritesheet.get_image(2*TILESIZE,0,TILESIZE, TILESIZE),
                            self.spritesheet.get_image(3*TILESIZE,0,TILESIZE, TILESIZE)
                            ]

    def animate(self):
        # use the time element to get now
        now = pg.time.get_ticks()
        # checks whether 350ms have elapsed between the last update and now
        if now - self.last_update > 350:
            self.last_update = now
            self.current_frame = (self.current_frame + 1) % len(self.idle_frames)
            bottom = self.rect.bottom
            self.image = self.idle_frames[self.current_frame]
            # establishes BLACK as the color that will be filtered out of the sprite
            self.image.set_colorkey(BLACK)
            self.rect = self.image.get_rect()
            self.rect.bottom = bottom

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

    # used autocomplete by creating a chase method using pos vectors
    # and obj as a parameter
    def update_position_towards_player(self, player):
        world = self.game.world
        # a tile needs the room name because the same row and col
        # exist in every room
        start = (self.room.name, self.row, self.col)
        goal = (player.room.name, player.row, player.col)
        # detects if mob is already on player's tile
        if start == goal:
            return
        # only search for a new step if reached target pos
        if self.pos == self.target_pos:
            # the path can go thru loading zones into other rooms
            path = world.find_path(start, goal, self.get_directions(player))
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

    def update(self):
        self.animate()
        # originally: got time and ticks and established delay
        # call the function to update row and col towards player
        # continuously check for the next step
        if hasattr(self.game, 'world') and hasattr(self.game, 'player'):
            self.update_position_towards_player(self.game.player)
        # # sync pixel position with updated grid row and col
        # self.pos.x = self.col * TILESIZE
        # self.pos.y = self.row * TILESIZE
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
        # if self.pos != old_pos and self.pos != self.target_pos:
        #     self.target_pos = vec(self.pos)
        #     self.col = int(round(self.pos.x / TILESIZE))
        #     self.row = int(round(self.pos.y / TILESIZE))
        if self.pos.x != old_pos.x or self.pos.y != old_pos.y:
            self.col = int((self.pos.x / TILESIZE))
            self.row = int((self.pos.y / TILESIZE))
            if self.pos != self.target_pos:
                self.target_pos = vec(self.pos)
        else:
            if self.pos == self.target_pos:
                self.col = int((self.pos.x / TILESIZE))
                self.row = int((self.pos.y / TILESIZE))