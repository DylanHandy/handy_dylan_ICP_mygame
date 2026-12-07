# This file was created by Dylan Handy.
# Code inspired by game developer Chris Bradfield, who was inspired by Notch
# Game can be found at: https://github.com/DylanHandy/handy_dylan_ICP_mygame

import pygame as pg
from os import path
from sprites import *
from settings import *
from utils import *
from world import *

"""
Why are we making game a class?
Why is it capitalized?
What is init?
What is pass?

Data Types: boolean, JSON, string, integer, float, etc.

Input (events): keyboard, mouse (e.g. right click), voice, power button, 
eye tracking, camera, gyroscoping (VR), electrostatic, location, volume, microphone, etc.

Process: cursor position, player position, score, enemy position, velocity, aim, etc.

Output: graphics (things that are drawn), sound, haptics, etc.
"""

"""
Goals: The primary goal is to escape the current level to move onto the next until you escape the last one and beat the game. 
You do this by unlocking new areas in the level to collect items until you escape.

Rules: The player can only move in 2 dimensions, so there is no jumping. 
The monster in each level acts almost the same, tracking and chasing the player, but some will have different restrictions, boosts, and/or tracking patterns than others. 
The player accesses new rooms by unlocking them through items and going offscreen. 
Power-ups can be collected to either temporarily nerf the monster (e.g. temporary stun) or temporarily buff the player (e.g. speed boost). Power-ups can't be used more than once. 
If the monster catches up to and touches the player, the player dies (or loses a life depending on power-ups or difficulty balancing). 
The players can't pass through walls, and the monster can't be "killed." A timer will be added per level if necessary. 

Feedback: An animation will play when items are collected or when the player is caught by the monster. 
The monster and player will have walking animations. Particles may be used. I'm not to sure about the feedback.

Freedom: As the player in the game, you can move however you please as long as it is within the confines of the level. 
You are limited by the rooms you haven't gained access to yet. The inventory (where you store items) contains only one item slot, so you can only hold and use one item at a time.

Mechanics: WASD or arrow keys to move in the x and y axes. 
Space bar to pick up item once in range and to use it once item slot is filled. Monster chases player by tracking and following them using an algorithm or the chase function.
"""

"""
Sources: 
https://skilled.dev/course/breadth-first-search/python
https://gameidea.org/short-posts/breadth-first-search-bfs/
https://medium.com/@shantanuparab99/breadth-first-search-785dce0ad0a9
Google Gemini Auto used for initial research and debugging of BFS
"""

class Game:
    def __init__(self):
        pg.init()
        pg.mixer.init()
        self.screen = pg.display.set_mode((WIDTH, HEIGHT))
        # print("game initialized...")
        pg.display.set_caption(TITLE)
        self.running = True
        self.playing = True
        # establishes the Clock class as self.clock
        self.clock = pg.time.Clock()
        self.high_score = 0
        self.score = 0

    def set_room(self, room):
        # points the game's grops and grid at the room
        # so the rest of the code always refers to the room
        # that is on screen, while the other rooms stay loaded in the world
        self.room = room
        self.all_sprites = room.all_sprites
        self.all_walls = room.all_walls
        self.all_mobs = room.all_mobs
        self.all_collectibles = room.all_collectibles
        self.all_particles = room.all_particles
        self.all_items = room.all_items
        self.all_doors = room.all_doors
        self.all_zones = room.all_zones
        self.all_exits = room.all_exits
        self.grid = room.grid

    def load_data(self):
        self.game_dir = path.dirname(__file__)
        self.game_save_file = path.join(self.game_dir, "highscore.txt")
        # image directory
        self.img_dir = path.join(self.game_dir, "images")
        # sound handling
        # sound (audio) directory
        self.snd_dir = path.join(self.game_dir, "audio")
        self.pickup_snd = pg.mixer.Sound(path.join(self.snd_dir, "odd_coin.mp3"))
        self.jump_sound = pg.mixer.Sound(path.join(self.snd_dir, 'Jump33.wav'))
        try:
            # "x" creates a file but won't override an existing file
            with open(self.game_save_file, "x", encoding="utf-8") as file:
                file.write("hello world!")
            print("file created successfully!")
        # detects if the file already exists and distributes an error
        except FileExistsError:
            print("file already exists")
        
        with open(self.game_save_file, "r") as file:
            try:
                # sets high score as what the file reads
                # must be integer
                self.high_score = int(file.read())
            except:
                # if file can't be opened, sets high score to 0
                # self.high_score = 0
                print("high score not read")
            
    def new(self):
        self.load_data()
        # builds every room in ROOMS, creates the player in the
        # start room, and links rooms together thru loading zones
        self.world = World(self)
        # plays the bg music theme
        pg.mixer.music.load(path.join(self.snd_dir, "dungeon_theme.mp3"))
        pg.mixer.music.play(loops=-1)

    def save_high_score(self):
        # only change the high score if the new score has increased it
        if self.score > self.high_score:
            try:
                with open(path.join(self.game_dir, self.game_save_file), "w") as file:
                    file.write(str(self.score))
            except TypeError:
                print("incorrect type")

    def win(self):
        # called when the player walks into the exit after disabling
        # all its properties -> beats the level
        self.save_high_score()
        # winning screen
        self.screen.fill(BGCOLOR)
        self.draw_text("You escaped!", 64, WHITE, WIDTH/2, HEIGHT/3)
        self.draw_text(f"Score: {self.score}", 32, WHITE, WIDTH/2, HEIGHT/2)
        self.draw_text(f"Lives left: {self.player.lives}", 32, WHITE, WIDTH/2, HEIGHT/2 + 50)
        pg.display.flip()
        # clears key presses from during the game so they don't skip the screen
        pg.event.clear()
        # stays up for 4 seconds or until a key is pressed or window is closed
        end = pg.time.get_ticks()
        while pg.time.get_ticks() < end:
            self.clock.tick(FPS)
            for event in pg.event.get():
                if event.type == pg.QUIT or event.type == pg.KEYDOWN:
                    end = 0
        # stops both game loops so program ends
        self.playing = False
        self.running = False

    def run(self):
        self.playing = True
        # detects when self.playing is True and runs the code it it is
        while self.playing:
            # dt = delta t = change in time
            self.dt = self.clock.tick(FPS) / 1000
            self.events()
            self.update()
            self.draw()

    # input
    def events(self):
        for event in pg.event.get():
            # E picks up a nearby item (KEYDOWN so that one press = one pickup)
            if event.type == pg.KEYDOWN and event.key == pg.K_e:
                self.player.pick_up()
            if event.type == pg.QUIT:
                # try and except allows to write specifc messages
                # for specifc errors (error handling)
                try:
                    # only change the high score if the new score has increased it
                    if self.score > self.high_score:
                        # with open allows for file handling, including
                        # "w" creates or writes a new file (can override old)
                        with open(path.join(self.game_dir, self.game_save_file), "w") as file:
                            # tells the file to write hello world inside
                            # must be string in order to be writable
                            file.write(str(self.score))
                # detects if there is a type error
                except TypeError:
                    # alerts the user using custom error message
                    print("incorrect type")
                
                if self.playing:
                    self.playing = False
                self.running = False

    def draw_text(self, text, size, color, x, y):
        # establishes the font as arial
        font_name = pg.font.match_font("arial")
        # Font is a class that takes the font name and the size
        font = pg.font.Font(font_name, size)
        # render method establishes the given text with a given color
        # and the already created font
        # True is for antialiasing
        text_surface = font.render(text, True, color)
        # gets the value of a rectangle of the text_surface
        text_rect = text_surface.get_rect()
        # establishes where the text will be drawn using x and y coordinates
        text_rect.midtop = (x,y)
        self.screen.blit(text_surface, text_rect)

    # process
    def update(self):
        # updates everything in the room on screen
        current = self.room
        current.all_sprites.update()
        # the mob in another room keeps chasing the player by
        # walking onto a loading zone and following
        # only mobs are updated since the rest of the rooms can't be seen
        for room in self.world.rooms.values():
            if room is not current:
                room.all_mobs.update()

    # output (drawing everything)
    def draw(self):
        # the order matters: the first things are on the bottom because
        # they are the first to be drawn - last things are drawn on top or last
        self.screen.fill(BGCOLOR)
        self.all_sprites.draw(self.screen)
        # calls draw_text funciton to display frames per second as text on screen
        self.draw_text("Frames per second: " + str(floor(1/self.dt)), 24, WHITE, WIDTH/2, HEIGHT/4)
        self.draw_text(f"Coins: {self.player.collectibles}", 24, WHITE, WIDTH/2, HEIGHT/3)
        self.draw_text(f"Score: {self.score}", 24, WHITE, WIDTH/2, HEIGHT/2.5)
        self.draw_text(f"High Score: {self.high_score}", 24, WHITE, WIDTH/2, HEIGHT/10)
        self.draw_text(f"Room: {self.room.name}", 24, WHITE, WIDTH/2, HEIGHT/6)
        # draws the inventory slot in top left corner
        self.player.inventory.draw(self.screen)
        # the exit's properties and the tools they need
        self.exit_door.draw_status(self.screen)
        # shows how many lives are left in the top right corner
        self.draw_text(f"Lives: {self.player.lives}", 24, WHITE, WIDTH - 70, 4)
        pg.display.flip()

if __name__ == "__main__":
    # g instantiates Game so that we can instantiate it???
    g = Game()

while g.running:
    g.new()
    g.run()