# this file says where every sprite is on the spritesheet. both the game
# (utils.py) and the spritesheet maker (make_spritesheet.py) use it, so if you
# add a sprite, add its name here and draw it in make_spritesheet.py
# (this file doesn't import pygame so that the maker doesn't need it)

# every sprite is a 32 x 32 square, and the sheet is COLUMNS squares wide
CELL = 32
COLUMNS = 12

# the order of the names is the order on the sheet (left to right, top to bottom)
SPRITE_NAMES = [
    # level tiles
    "floor_a", "floor_b", "wall", "zone",
    # the player: 4 directions, 2 walking frames each
    "player_down_0", "player_down_1", "player_up_0", "player_up_1",
    "player_left_0", "player_left_1", "player_right_0", "player_right_1",
    # the mobs: 3 types, 2 frames each
    "mob_walker_0", "mob_walker_1", "mob_sprinter_0", "mob_sprinter_1",
    "mob_brute_0", "mob_brute_1",
    # coin (2 frames, so that it spins)
    "coin_0", "coin_1",
    # keys and the doors they open
    "key_blue", "key_red", "key_yellow", "key_green",
    "door_blue", "door_red", "door_yellow", "door_green",
    # tools
    "tool_crowbar", "tool_bolt_cutters", "tool_wrench", "tool_lockpick", "tool_pliers",
    # the exit: the closed door, the open doorway, and one picture for each
    # property (these are drawn on top of the closed door while the property is on)
    "exit_base", "exit_open", "exit_boards", "exit_chain", "exit_bolts",
    "exit_padlock", "exit_wires",
    # power-ups
    "pu_stun", "pu_speed", "pu_life",
    # pictures for the HUD and effects
    "heart_full", "heart_empty", "icon_clock", "icon_coin", "check", "stun_star",
]

# name -> (column, row) on the sheet
SPRITE_POSITIONS = {name: (i % COLUMNS, i // COLUMNS) for i, name in enumerate(SPRITE_NAMES)}
ROWS = (len(SPRITE_NAMES) + COLUMNS - 1) // COLUMNS