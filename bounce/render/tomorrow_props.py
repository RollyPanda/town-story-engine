"""Original props for Tomorrow Came to Collect."""
import math


def _label(kit, label, loc, size, color):
    from sets_school import text

    lettering = text(label, loc, size, color, extrude=0.002, optical_center=True)
    lettering.parent = kit.root


def _portal(kit, ring, core, sparks):
    kit.torus(1.38, 0.095, (0, 0, 1.55), ring, rot=(90, 0, 0), emit=4, seg=32, ring=6)
    kit.torus(1.18, 0.035, (0, 0.06, 1.55), sparks, rot=(90, 0, 0), emit=2, seg=28, ring=5)
    kit.cyl(1.33, 0.09, (0, -0.04, 1.55), core, rot=(90, 0, 0), emit=0.7, sides=32)
    for index in range(6):
        angle = index * math.tau / 6
        kit.box((0.13, 0.09, 0.13), (1.6 * math.cos(angle), 0, 1.55 + 1.6 * math.sin(angle)),
                sparks, rot=(0, 45, 0), emit=3)


def tomorrow_portal(kit):
    _portal(kit, "#147cff", "#142670", "#8aeaff")


def debt_portal(kit):
    _portal(kit, "#ff174c", "#621127", "#ff9c7a")


def _paper(kit, grade):
    kit.box((1.45, 0.045, 1.8), (0, 0, 0.9), "#fff7df", bevel=0.028)
    _label(kit, "EXAM", (0, 0.036, 1.52), 0.23, "#262b36")
    for i in range(5):
        kit.box((1.05 - (i % 3) * 0.19, 0.012, 0.031), (0, 0.03, 1.18 - i * 0.16),
                "#434357", bevel=0.0)
    if grade:
        kit.box((0.60, 0.014, 0.31), (0, 0.035, 0.20), "#ffe0d7", bevel=0.012)
        _label(kit, "A+", (0, 0.050, 0.20), 0.28, "#c30e38")


def graded_exam(kit):
    _paper(kit, True)


def blank_exam(kit):
    _paper(kit, False)


def _board(kit, ends):
    kit.box((0.85, 2.65 if len(ends) == 2 else 1.24, 0.12), (0, 0, 0.36), "#ffbc24",
            rough=0.28, emit=0.22, bevel=0.06)
    kit.box((0.67, 2.29 if len(ends) == 2 else 1.03, 0.02), (0, 0, 0.43), "#e19424", bevel=0.01)
    for y in ends:
        kit.box((0.66, 0.12, 0.13), (0, y, 0.25), "#afaab6", bevel=0.02)
        for x in (-0.36, 0.36):
            kit.cyl(0.14, 0.13, (x, y, 0.14), "#211730", rot=(0, 90, 0), sides=12)


def gold_board(kit):
    _board(kit, (-0.9, 0.9))


def skate_stairs(kit):
    """A long upper landing and six treads that descend along +X."""
    slab, nosing = "#adafac", "#e5e0d8"
    width = 5.2
    kit.box((7.8, width, 2.9), (-6.7, 0, 1.45), slab, rough=0.84, bevel=0.05)
    kit.box((0.10, width - 0.12, 0.026), (-3.03, 0, 2.912), "#e6bc63", rough=0.78, bevel=0.0)
    for i in range(6):
        height = 2.45 - i * 0.45
        x = -2.285 + i * 1.03
        kit.box((1.03, width, height), (x, 0, height / 2), slab, rough=0.84, bevel=0.04)
        kit.box((0.10, width - 0.12, 0.026), (x + 0.40, 0, height + 0.011),
                nosing, rough=0.78, bevel=0.0)
    for x in (-9.6, -6.55, -3.5):
        kit.box((0.13, 0.13, 1.55), (x, -2.43, 3.68), "#506074", bevel=0.025)
    kit.box((6.35, 0.16, 0.17), (-6.55, -2.43, 4.44), "#506074", bevel=0.025)


def broken_board(kit):
    _board(kit, (0.31,))


def reaper(kit):
    kit.cyl(1.38, 3.3, (0, 0, 1.77), "#211731", r2=0.69, sides=7, bevel=0.02)
    kit.box((2.29, 1.1, 0.57), (0, 0, 3.24), "#2a1e40", bevel=0.15)
    kit.box((1.62, 1.26, 1.62), (0, 0, 4.3), "#262035", bevel=0.28)
    kit.box((1.13, 0.07, 1.01), (0, 0.66, 4.25), "#f4e6ce", bevel=0.1)
    kit.box((0.53, 0.12, 0.32), (0, 0.72, 3.75), "#e0dacb", bevel=0.04)
    for x in (-0.26, 0.26):
        kit.box((0.26, 0.025, 0.32), (x, 0.708, 4.38), "#1f1528", bevel=0.025)
        kit.box((0.10, 0.031, 0.10), (x, 0.73, 4.38), "#f52d58", emit=1.2)
    for x in (-1.05, 1.05):
        kit.box((0.48, 0.55, 1.3), (x, 0.2, 2.87), "#322749", rot=(20, 0, x * 9), bevel=0.12)
        kit.box((0.31, 0.33, 0.35), (x, 0.54, 2.33), "#f4e6ce", bevel=0.07)


def time_bill(kit):
    kit.box((1.2, 0.045, 4.0), (0, 0, 2.0), "#f6dfb9", bevel=0.04)
    kit.box((1.02, 0.018, 0.34), (0, 0.032, 3.65), "#f5afaa", bevel=0.022)
    _label(kit, "PAST DUE", (0, 0.051, 3.65), 0.16, "#8f1941")
    for i in range(11):
        kit.box((0.76 + 0.14 * (i % 2), 0.012, 0.033), (0, 0.033, 3.25 - i * 0.26),
                "#6b4850", bevel=0.0)


def weights(kit):
    kit.cyl(0.08, 3.9, (0, 0, 0.62), "#acb8c8", rot=(0, 90, 0), sides=12)
    for x in (-1.6, 1.6):
        kit.cyl(0.6, 0.34, (x, 0, 0.62), "#1e2846", rot=(0, 90, 0), sides=10)
        kit.cyl(0.49, 0.14, (x * 1.15, 0, 0.62), "#951e53", rot=(0, 90, 0), sides=10)


def dough(kit):
    kit.sphere(0.65, (0, 0, 0.23), "#f7d699", scale=(1.4, 0.88, 0.38), rough=0.95)


def debt_strings(kit):
    for x in (-1.35, 1.35):
        kit.box((0.035, 0.035, 6), (x, 0.12, 5.5), "#ff174c",
                rot=(0, x * 6, 0), emit=4, bevel=0)
        kit.box((0.035, 0.035, 7.8), (x * 0.62, 0.10, 4.5), "#ff5a83",
                rot=(0, x * 4, 0), emit=3, bevel=0)


def shirt_scrap(kit):
    kit.box((0.26, 0.04, 0.37), (0, 0, 0.18), "#c72843", rot=(0, 18, 0), bevel=0.01)
    kit.box((0.20, 0.04, 0.21), (0.06, 0, 0.29), "#d63a53", rot=(0, -25, 0), bevel=0.01)


def town_hedge(kit):
    for x, y, z in ((-1.15, 0, 0.9), (0, -0.12, 1.13), (1.12, 0.05, 0.86)):
        kit.sphere(0.98, (x, y, z), "#284a35", scale=(1.15, 0.82, 0.95), rough=0.9)
        kit.sphere(0.51, (x + 0.26, y + 0.24, z + 0.51), "#407346",
                   scale=(1.1, 0.86, 0.83), rough=0.88)


BUILDERS = {
    fn.__name__: fn for fn in (
        tomorrow_portal, debt_portal, graded_exam, blank_exam, gold_board, broken_board,
        reaper, time_bill, weights, dough, debt_strings, town_hedge, shirt_scrap, skate_stairs,
    )
}
