"""School weight room, with the front side open for the camera."""
from sets import Batch, mat, plane
from sets_school import text


def build(rng, look):
    floor = mat("gym_floor", "#88624d", 0.72)
    wall = mat("gym_back", "#344669", 0.76)
    stripe = mat("gym_stripe", "#e1a52f", 0.6)
    steel = mat("gym_steel", "#252b40", 0.54)
    red = mat("gym_pad", "#ad294d", 0.53)
    plane("gym floor", -36, -16, 36, 28, 0, floor)
    batch = Batch("Weight room")
    batch.box((0, -6.7, 5.4), (28, 0.6, 10.8), wall)
    batch.box((0, -6.35, 2.2), (28, 0.09, 0.29), stripe)
    for x in (-8, 8):
        for dx in (-1.12, 1.12):
            batch.box((x + dx, -4.4, 2.45), (0.23, 0.28, 4.9), steel)
        batch.box((x, -4.4, 4.82), (2.5, 0.31, 0.23), steel)
        batch.box((x, -3.78, 1.72), (2.65, 1.2, 0.28), red)
        for dx in (-0.8, 0.8):
            batch.box((x + dx, -3.78, 0.87), (0.3, 0.7, 1.75), steel)
    batch.build()
    text("WEIGHT ROOM", (0, -6.35, 6.2), 0.86, "#fff3d4", extrude=0.015)
