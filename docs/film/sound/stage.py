import four
import gone
import ice
import jobs
import rails
import ships
import station
import swarm
import title
import total
import wheel
import whole
from clock import LENGTH
from desk import Desk
from players import Hands, Players

SCENES = (station, swarm, rails, gone, jobs, total, ice, ships, four, wheel, whole, title)
MUSIC = {
    'near': (0, {'ROOM': -8}),
    'hall': (0, {'HALL': -8}),
    'clear': (0, {'ROOM': -8, 'HALL': -14}),
    'far': (-8, {'HALL': 0}),
    'glow': (-3, {'HALL': -3}),
    'light': (0, {'PLATE': -8, 'HALL': -10}),
    'deep': (0, {'HALL': -16}),
    'void': (-2, {'VOID': -2}),
    'cave': (0, {'VOID': -9}),
    'swarm': (0, {'HALL': -8}),
    'dry': (0, {}),
}
EFFECTS = {
    'touch': (0, {'ROOM': -6}),
    'distant': (-9, {'HALL': -3}),
    'abyss': (-2, {'VOID': -2}),
    'dry': (0, {}),
}
WHEELS = {
    'rail': (0, {'HALL': -10}),
    'yard': (0, {'HALL': -6, 'VOID': -14}),
}
DULL = {'yard': 4000, 'rail': 2600}


def performed(scene):
    music, effects = Desk(LENGTH), Desk(LENGTH)
    scene.play(Players(music, scene.__name__), Hands(effects))
    return music.poured(MUSIC, DULL), effects.poured(EFFECTS, DULL), effects.poured(WHEELS, DULL)
