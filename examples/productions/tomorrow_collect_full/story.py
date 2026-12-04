"""Shot-specific acting for Tomorrow Came to Collect."""
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import plan_story
from plan_story import A, C

# CPU preview cadence. The staged actions remain in seconds and can render at 24 fps.
plan_story.FPS = int(os.environ.get("TOWN_STORY_FPS", "12"))
FPS, SEGMENTS, frames_of, build_plan = plan_story.load(str(Path(__file__).parent))


def puppet(actor, kind):
    @actor.layer
    def motion(_, t):
        beat = math.sin(t * math.tau * (3.2 if kind == "workout" else 4.2))
        if kind == "workout":
            swing = 112 + 62 * math.cos(t * math.tau / 0.26)
            return {"larm.swing": swing, "rarm.swing": swing, "torso.pitch": 7 * beat}
        return {"larm.swing": 58 + 15 * beat, "rarm.swing": 58 - 19 * beat,
                "torso.pitch": 17 + 6 * beat, "head.nod": 19}


def ride(actor, board, crash):
    # Both shots use the same board and rider trajectory through the jump.
    actor.nospring(("root.x", "root.z"), 0, 6)
    for t, x, y, yaw, z, board_pitch in board["path"]:
        actor.key(t, {"root.x": x, "root.z": z + 0.43}, ease="linear")
    if crash:
        actor.key(3.12, {"root.x": 6.25, "root.z": 0.31}, ease="linear")
        actor.key(3.52, {"root.x": 7.0, "root.z": 0.16}, ease="linear")
    A.pose(actor, 0, {"rarm.raise": 36, "larm.raise": 36, "torso.pitch": -6, "lleg.swing": 9})


def build(index=None):
    i = int(os.environ.get("SEG", "0")) if index is None else index
    scene = build_plan(i)
    actors = {actor.name: actor for actor in scene.actors}
    if i == 3:
        leo = actors["leo"]
        A.pose(leo, 0.30, "flex_r")
        A.pose(leo, 1.48, "flex_l")
        bake = scene.bake

        def bulk(fps):
            data = bake(fps)
            for j, frame in enumerate(data["frames"]):
                scale = 1 + 0.82 * min(1, max(0, (j / fps - 0.65) / 0.9))
                frame["actors"]["leo"]["arm_bulk"] = scale
            return data

        scene.bake = bulk
    elif i in (4, 13):
        leo = actors["leo"]
        crash = i == 13
        board = next(p for p in scene.props if p.get("prop") == "gold_board")
        ride(leo, board, crash)
        scene.cuts = []
        edge = dict(pos=(-2.8, 0, 2.74), size=(0.28, 3.4, 1.05), yaw=0)
        C.shot(scene, 0, [leo, edge], size="wide", az=-31, el=12, world_az=True,
               move="hold", width=0.82)
        camera = C.shot(scene, 1.46, leo, size="wide", az=-30, el=9, world_az=True,
                        move="hold", follow=0.42, lead=0.04)
        if crash:
            C.kick(camera, 2.66, back=0.025, down=0.0, roll=0.0)
            C.shot(scene, 3.25, leo, size="wide", az=-48, el=19, world_az=True, move="hold", follow=0.36)

    elif i == 9:
        puppet(actors["jax"], "knead")
        for j in range(11):
            t = 1.1 + j * 0.23
            scene.effect(t, "dust", pos=(0, 1.35, 2.25), n=5, size=0.21, dur=0.52,
                         spread=1.1, color="#fff1de")
    elif i in (10, 11):
        puppet(actors["leo"], "workout" if i == 11 else "write")
    elif i in (15, 16):
        puppet(actors["leo"], "write")
    return scene
