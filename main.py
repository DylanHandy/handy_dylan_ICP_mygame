# This file was created by Dylan Handy.
# Code inspired by game developer Chris Bradfield, who was inspired by Notch
# Game can be found at: https://github.com/DylanHandy/handy_dylan_ICP_mygame

import pygame as pg
from os import path
import sys
from sprites import *
from settings import *
from utils import *
from world import *
from screens import *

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
E to pick up item once in range. Monster chases player by tracking and following them using an algorithm (BFS).
"""

"""
Sources: 
https://skilled.dev/course/breadth-first-search/python
https://gameidea.org/short-posts/breadth-first-search-bfs/
https://medium.com/@shantanuparab99/breadth-first-search-785dce0ad0a9
Google Gemini Auto used for research, debugging, and spritesheet sprites design concepts
"""

def format_time(seconds):
    # 83 seconds -> "01:23"
    seconds = int(seconds)
    return f"{seconds // 60:02d}:{seconds % 60:02d}"

class Game:
    def __init__(self):
        pg.init()
        pg.mixer.init()
        # the screen is the map with the HUD strip above it
        self.screen = pg.display.set_mode((WIDTH, SCREEN_HEIGHT))
        # print("game initialized...")
        pg.display.set_caption(TITLE)
        # the map is drawn onto its own surface, which is then put under the HUD
        self.map_surface = pg.Surface((WIDTH, HEIGHT))
        self.running = True
        self.playing = False
        # establishes the Clock class as self.clock
        self.clock = pg.time.Clock()
        self.dt = 1 / FPS
        self.high_score = 0
        self.score = 0
        # coins collected, and the lives the player starts the level with
        # (the Player copies this when it is created)
        self.coins = 0
        self.lives = DIFFICULTIES[DEFAULT_DIFFICULTY]["lives"]
        # which level the player is on (an index into LEVELS)
        self.level_index = 0
        # the settings (the settings menu changes these)
        self.music_volume = MUSIC_VOLUME
        self.sfx_volume = SFX_VOLUME
        self.difficulty = DEFAULT_DIFFICULTY
        self.show_fps = False
        # fonts are made once and reused (making a font every frame is slow)
        self.fonts = {}
        # how a level ended: "level_complete", "dead", "menu", or "quit"
        self.outcome = None
        self.player = None
        self.exit_door = None
        self.mob_speed_mult = 1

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
        self.all_powerups = room.all_powerups
        self.grid = room.grid

    def load_data(self):
        self.game_dir = path.dirname(__file__)
        self.game_save_file = path.join(self.game_dir, "highscore.txt")
        # image directory
        self.img_dir = path.join(self.game_dir, "images")
        # the spritesheet with all of the pictures (loaded once, then shared)
        self.sheet = Spritesheet(path.join(self.img_dir, SPRITESHEET))
        # small versions of two pictures for the HUD
        self.small_icons = {name: pg.transform.smoothscale(self.sheet.get(name), (24, 24))
                            for name in ("icon_clock", "icon_coin")}
        # sound handling
        # sound (audio) directory
        self.snd_dir = path.join(self.game_dir, "audio")
        self.pickup_snd = pg.mixer.Sound(path.join(self.snd_dir, "key-176034.mp3"))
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
            
    def play_sound(self, sound):
        # plays a sound at the volume that the settings menu says
        sound.set_volume(self.sfx_volume)
        sound.play()

    def save_high_score(self):
        # only change the high score if the new score has increased it
        if self.score > self.high_score:
            self.high_score = self.score
            try:
                with open(path.join(self.game_dir, self.game_save_file), "w") as file:
                    file.write(str(self.score))
            except TypeError:
                print("incorrect type")


    # the game is a loop of screens: the title screen, then levels with a screen
    # after each one (level complete, caught, or the ending), then back to the title
    def main(self):
        self.load_data()
        # the music plays the whole time, including in the menus
        pg.mixer.music.load(path.join(self.snd_dir, "dungeon_theme.mp3"))
        pg.mixer.music.set_volume(self.music_volume)
        pg.mixer.music.play(loops=-1)
        state = "title"
        while self.running:
            if state == "title":
                result = title_screen(self)
                state = "new game" if result == "play" else "quit"
            elif state == "new game":
                # starts from the first level, with the starting lives for the difficulty
                self.level_index = 0
                self.score = 0
                self.coins = 0
                self.lives = DIFFICULTIES[self.difficulty]["lives"]
                state = "level"
            elif state == "level":
                # remembers how things are at the start of the level, so that
                # retrying after getting caught goes back to this
                self.level_start = (self.lives, self.score, self.coins)
                self.new_level()
                state = self.run()
            elif state == "level_complete":
                state = self.level_complete_flow()
            elif state == "dead":
                state = self.death_flow()
            elif state == "menu":
                state = "title"
            else:
                # quit
                self.running = False
                pg.quit()
                sys.exit()

    def level_complete_flow(self):
        # points for finishing, and more for finishing before the mobs speed up
        bonus = 100 + 2 * max(0, int(self.level["boost_times"][-1] - self.level_time))
        self.score += bonus
        self.lives = self.player.lives
        self.save_high_score()
        lines = [(f"Time: {format_time(self.level_time)}", WHITE, 26),
                (f"Lives left: {self.lives}", WHITE, 26),
                (f"Coins so far: {self.coins}", WHITE, 26),
                (f"Bonus: +{bonus}", YELLOW, 26),
                (f"Score: {self.score}", YELLOW, 30)]
        if self.level_index == len(LEVELS) - 1:
            # that was the last level
            result = victory_screen(self, lines)
            return {"again": "new game", "menu": "menu"}.get(result, "quit")
        else:
            result = level_complete_screen(self, f"Level {self.level_index + 1}: {self.level['name']}", lines)
        if result == "next":
            self.level_index += 1
            return "level"
        return "menu" if result == "menu" else "quit"

    def death_flow(self):
        self.save_high_score()
        lines = [(f"You reached level {self.level_index + 1}: {self.level['name']}", WHITE, 26),
                (f"Time: {format_time(self.level_time)}", WHITE, 26),
                (f"Score: {self.score}", YELLOW, 30)]
        result = death_screen(self, lines)
        if result == "retry":
            # goes back to how things were at the start of the level (but never
            # with fewer lives than a new game starts with)
            lives, self.score, self.coins = self.level_start
            self.lives = max(lives, DIFFICULTIES[self.difficulty]["lives"])
            return "level"
        return "menu" if result == "menu" else "quit"

    def new_level(self):
        self.level = LEVELS[self.level_index]
        # the level timer, and how many times the mobs have been sped up by it
        self.level_time = 0
        self.boost_stage = 0
        self.boost_notice_until = 0
        self.mob_speed_mult = self.level["mob_speed"] * DIFFICULTIES[self.difficulty]["mob_speed"]
        # builds every room in the level (the maps), creates the player in the
        # start room, and links the rooms together through their loading zones
        self.world = World(self, self.level)

    def run(self):
        self.playing = True
        self.outcome = None
        # clears out anything left over from the menu so it doesn't affect the first frame
        pg.event.clear()
        self.clock.tick()
        # detects when self.playing is True and runs the code it it is
        while self.playing:
            # dt = delta t = change in time, so the most it can be is 0.1 seconds
            # so that a hiccup doesn't make the player teleport through a wall
            self.dt = min(self.clock.tick(FPS) / 1000, 0.1)
            self.events()
            self.update()
            self.draw()
        self.save_high_score()
        return self.outcome or "menu"

    def player_died(self):
        # called by the player when they run out of lives
        self.outcome = "dead"
        self.playing = False
 
    def level_complete(self):
        # called by the player when they walk into the open exit
        self.outcome = "level_complete"
        self.playing = False

    def pause(self):
        result = pause_screen(self)
        # takes the time spent in the menu out of the clock
        self.clock.tick()
        if result == "menu":
            self.outcome = "menu"
            self.playing = False
        elif result == "quit":
            self.outcome = "quit"
            self.playing = False
            self.running = False

    # input
    def events(self):
        for event in pg.event.get():
            if event.type == pg.KEYDOWN:
                # E picks up a nearby item (KEYDOWN so that one press = one pickup)
                if event.key == pg.K_e:
                    self.player.pick_up()
                # space uses the power-up in the power-up slot
                if event.key == pg.K_SPACE:
                    self.player.use_powerup()
                # escape pauses
                if event.key == pg.K_ESCAPE:
                    self.pause()
            if event.type == pg.QUIT:
                self.outcome = "quit"
                if self.playing:
                    self.playing = False
                self.running = False

    def draw_text(self, text, size, color, x, y, align="midtop", surface=None):
        # font_name is arial, and Font is a class that takes the font name and the size
        if size not in self.fonts:
            self.fonts[size] = pg.font.Font(pg.font.match_font("arial"), size)
        # render method establishes the given text with a given color
        # and the already created font
        # True is for antialiasing
        text_surface = self.fonts[size].render(text, True, color)
        # gets the value of a rectangle of the text_surface
        text_rect = text_surface.get_rect()
        # establishes where the text will be drawn using x and y coordinates.
        # align says which point of the text (midtop, topleft, topright, ...) is at x, y
        setattr(text_rect, align, (x, y))
        (surface or self.screen).blit(text_surface, text_rect)

    # process
    def update(self):
        # the level timer, and the mobs speeding up when it passes a boost time
        self.level_time += self.dt
        times = self.level["boost_times"]
        while self.boost_stage < len(times) and self.level_time >= times[self.boost_stage]:
            self.boost_stage += 1
            # the HUD says "mobs faster!" for 4 seconds
            self.boost_notice_until = pg.time.get_ticks() + 4000
        self.mob_speed_mult = (self.level["mob_speed"] * DIFFICULTIES[self.difficulty]["mob_speed"]
                                * (1 + MOB_BOOST_AMOUNT) ** self.boost_stage)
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
        self.map_surface.blit(self.room.background, (0, 0))
        self.all_sprites.draw(self.map_surface)
        # a star over every mob that is stunned
        star = self.sheet.get("stun_star")
        for mob in self.all_mobs:
            if mob.is_stunned():
                self.map_surface.blit(star, (mob.rect.centerx - TILESIZE//2, mob.rect.top - 20))
        # the map goes under the HUD strip, and the HUD is drawn on top of its strip
        self.screen.fill(HUD_COLOR)
        self.screen.blit(self.map_surface, (0, HUD_HEIGHT))
        self.draw_hud()
        pg.display.flip()
    
    def draw_hud(self):
        # everything that used to be written over the middle of the map is here
        # in the strip above it: items, lives, the level, the timer, the score,
        # and the exit's locks
        screen = self.screen
        player = self.player
        now = pg.time.get_ticks()
        pg.draw.line(screen, HUD_LINE, (0, HUD_HEIGHT - 1), (WIDTH, HUD_HEIGHT - 1), 2)
        # the item slot (keys and tools) and the power-up slot
        self.draw_text("ITEM", 14, GRAY, 38, 4)
        player.inventory.draw(screen, pg.Rect(12, 24, 52, 52))
        self.draw_text("POWER", 14, GRAY, 102, 4)
        power_slot = pg.Rect(76, 24, 52, 52)
        pg.draw.rect(screen, PANEL_COLOR, power_slot)
        pg.draw.rect(screen, WHITE, power_slot, 2)
        if player.powerup:
            screen.blit(self.sheet.get(f"pu_{player.powerup}"), (power_slot.centerx - TILESIZE//2, power_slot.centery - TILESIZE//2))
        # a bar under the power-up slot that shrinks while the speed boost lasts
        if now < player.speed_until:
            fraction = (player.speed_until - now) / SPEED_BOOST_TIME
            pg.draw.rect(screen, GREEN, pg.Rect(76, 78, int(52 * fraction), 4))
        # lives: a heart for every life, and an empty heart for every one that can still be gained
        self.draw_text("LIVES", 14, GRAY, 146, 4, align="topleft")
        for i in range(MAX_LIVES):
            heart = self.sheet.get("heart_full" if i < player.lives else "heart_empty")
            screen.blit(heart, (142 + i*30, 28))
        # the level, the room, and the timer
        self.draw_text(f"Level {self.level_index + 1}: {self.level['name']}", 20, WHITE, 340, 6, align="topleft")
        self.draw_text(f"Room: {self.room.name}", 16, GRAY, 340, 30, align="topleft")
        # the timer turns orange, then red, as the mobs get faster
        timer_color = WHITE if self.boost_stage == 0 else (ORANGE if self.boost_stage == 1 else RED)
        screen.blit(self.small_icons["icon_clock"], (340, 52))
        self.draw_text(format_time(self.level_time), 26, timer_color, 370, 50, align="topleft")
        if now < self.boost_notice_until:
            self.draw_text("MOBS FASTER!", 18, RED, 452, 55, align="topleft")
        # the score
        self.draw_text(f"Score: {self.score}", 20, WHITE, 590, 6, align="topleft")
        self.draw_text(f"High score: {self.high_score}", 16, GRAY, 590, 30, align="topleft")
        screen.blit(self.small_icons["icon_coin"], (590, 52))
        self.draw_text(f"x {self.coins}", 20, YELLOW, 620, 52, align="topleft")
        # the exit's locks: the tool that each one needs
        if self.exit_door:
            self.draw_text("EXIT LOCKS", 14, GRAY, 790, 4, align="topleft")
            self.exit_door.draw_status(screen, 790, 22)
        # the frames per second, if it's turned on in the settings
        if self.show_fps:
            self.draw_text(f"{round(self.clock.get_fps())} fps", 12, DIM_GRAY, WIDTH - 6, 2, align="topright")

if __name__ == "__main__":
    # g instantiates Game so that we can instantiate it???
    g = Game()
    g.main()