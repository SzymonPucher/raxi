"""How the people move: every clip is worked out pose by pose and written to Blender actions.

A pose is described with where the hands and feet go and how the trunk leans; elbows and knees follow
(two-bone inverse kinematics). Axes as in peoplekit.py: X to the person's left, Y up, Z forwards.
Turning is given as (forward lean, turn to the left, tilt) in degrees.
"""

import math

import bpy
from mathutils import Matrix, Vector

from carkit import lerp, to_blender
from peoplekit import ARM_OUT, BONES

FPS = 30
TAU = 2 * math.pi
SIDES = ((1, 'L'), (-1, 'R'))


def wave(phase, shift=0.0):
    return math.sin(TAU * (phase - shift))


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def keyed(t, keys):
    """Smooth value through [(time, value), ...]; values may be tuples."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            k = ease((t - t0) / (t1 - t0))
            return tuple(lerp(x, y, k) for x, y in zip(a, b)) if isinstance(a, tuple) else lerp(a, b, k)
    return keys[-1][1]


def turn(lean=0, yaw=0, tilt=0):
    """Tilt is to the person's left when negative, like leaning on one leg."""
    return (Matrix.Rotation(math.radians(yaw), 3, 'Y') @ Matrix.Rotation(math.radians(lean), 3, 'X')
            @ Matrix.Rotation(math.radians(tilt), 3, 'Z'))


def frame(direction, pole):
    """Orientation of a limb that runs along direction and bends towards pole."""
    d = direction.normalized()
    hinge = d.cross(pole).normalized()
    return Matrix((d, hinge, d.cross(hinge))).transposed()


class Pose:
    """One instant. Rotations are kept as turns away from the A-pose, in the world's axes."""

    def __init__(self, rig, hips=(0, 0, 0), pelvis=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0)):
        self.rig = rig
        self.offset = Vector(hips) * rig.scale
        self.rot = {}
        above = Matrix.Identity(3)
        for bone, angles in zip(('hips', 'spine', 'chest', 'neck', 'head'), (pelvis, spine, chest, neck, head)):
            above = above @ turn(*angles)
            self.rot[bone] = above
        self.at = {'hips': rig.joints['hips'] + self.offset}
        for bone in ('spine', 'chest', 'neck', 'head'):
            self.place(bone)
        for side, n in SIDES:
            self.shrug(side)
            self.arm(side)
            self.place(f'thigh.{n}')

    def place(self, bone):
        parent = BONES[bone]
        self.at[bone] = self.at[parent] + self.rot[parent] @ (self.rig.joints[bone] - self.rig.joints[parent])

    def look(self, *angles):
        """Points the head in a direction of the world instead of along with the chest."""
        self.rot['head'] = turn(*angles)
        self.rot['neck'] = mix(self.rot['chest'], self.rot['head'], 0.5)
        self.place('head')

    def shrug(self, side, up=0, forward=0):
        n = 'L' if side > 0 else 'R'
        self.place(f'shoulder.{n}')
        self.rot[f'shoulder.{n}'] = self.rot['chest'] @ turn(0, -side * forward, side * up)
        self.place(f'upperArm.{n}')

    def arm(self, side, swing=0, out=7, elbow=12, inward=0, level=0.75):
        """Hanging arm: swing forwards, held out from the body, elbow bent; inward turns the forearm to the belly.
        level: how far the hand hangs straight down whatever the arm does, so that bags stay upright."""
        n = 'L' if side > 0 else 'R'
        tilt = side * (math.radians(out) - ARM_OUT)
        upper = (self.rot['chest'] @ Matrix.Rotation(math.radians(-swing), 3, 'X') @ Matrix.Rotation(tilt, 3, 'Z')
                 @ Matrix.Rotation(-side * math.radians(inward), 3, self.rig.arm_dir(side) * -1))
        hinge = Vector((math.cos(ARM_OUT), side * math.sin(ARM_OUT), 0))
        fore = upper @ Matrix.Rotation(math.radians(-elbow), 3, hinge)
        upright = turn(-swing * 0.15, 0, 0) @ Matrix.Rotation(-side * ARM_OUT, 3, 'Z')
        self.set_arm(n, upper, fore, mix(fore, upright, level))

    def set_arm(self, n, upper, fore, hand):
        self.rot[f'upperArm.{n}'] = upper
        self.place(f'foreArm.{n}')
        self.rot[f'foreArm.{n}'] = fore
        self.place(f'hand.{n}')
        self.rot[f'hand.{n}'] = hand

    def reach(self, side, wrist, pole=(0, 0, -1), hand=None):
        """Puts the wrist at a point (metres on a full-size person). The elbow points towards pole.
        hand: ((direction of the fingers), (direction the thumb side faces)), else in line with the forearm."""
        n = 'L' if side > 0 else 'R'
        target = Vector(wrist) * self.rig.scale
        rest = self.rig.arm_dir(side)
        upper, fore = self.bend(self.at[f'upperArm.{n}'], target, self.rig.upper, self.rig.fore, Vector(pole), rest,
                                Vector((0, 0, -1)))
        turned = fore
        if hand:
            fingers, thumb = (Vector(v) for v in hand)
            turned = frame(fingers, thumb) @ frame(rest, Vector((0, 0, 1))).transposed()
        self.set_arm(n, upper, fore, turned)

    def leg(self, side, ankle, pitch=0, yaw=0, toe=0, knee=None):
        """Puts the ankle at a point (metres on a full-size person). pitch: toes down; toe: toes bent up."""
        n = 'L' if side > 0 else 'R'
        target = Vector(ankle) * self.rig.scale
        yaw *= side
        pole = Vector(knee) if knee else Vector((math.sin(math.radians(yaw)) * 0.8, 0, 1))
        self.rot[f'thigh.{n}'], self.rot[f'shin.{n}'] = self.bend(
            self.at[f'thigh.{n}'], target, self.rig.thigh, self.rig.shin, pole, Vector((0, -1, 0)), Vector((0, 0, 1)))
        self.place(f'shin.{n}')
        self.place(f'foot.{n}')
        self.rot[f'foot.{n}'] = turn(pitch, yaw)
        self.rot[f'toe.{n}'] = turn(pitch - toe, yaw)

    @staticmethod
    def bend(root, target, a, b, pole, rest, rest_pole):
        line = target - root
        dist = min(line.length, (a + b) * 0.998)
        line.normalize()
        along = (a * a - b * b + dist * dist) / (2 * dist)
        aside = math.sqrt(max(0, a * a - along * along))
        off = (pole - line * pole.dot(line)).normalized()
        joint = line * along + off * aside
        end = line * dist
        home = frame(rest, rest_pole).transposed()
        # The joint's direction is taken from the plane, not the pole, so both halves share one hinge
        return frame(joint, off) @ home, frame(end - joint, off) @ home

    def write(self, armature, at_frame, last):
        """Keys the pose. last keeps the previous quaternions so that signs do not flip between keys."""
        to_b = Matrix((to_blender((1, 0, 0)), to_blender((0, 1, 0)), to_blender((0, 0, 1)))).transposed()
        for bone, parent in BONES.items():
            local = (self.rot[parent].transposed() if parent else Matrix.Identity(3)) @ self.rot[bone]
            rest = armature.data.bones[bone].matrix_local.to_3x3()
            q = (rest.transposed() @ (to_b @ local @ to_b.transposed()) @ rest).to_quaternion()
            if bone in last and last[bone].dot(q) < 0:
                q.negate()
            last[bone] = q
            pb = armature.pose.bones[bone]
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = q
            pb.keyframe_insert('rotation_quaternion', frame=at_frame)
            if bone == 'hips':
                pb.location = rest.transposed() @ to_blender(self.offset)
                pb.keyframe_insert('location', frame=at_frame)


def mix(a, b, t):
    return a.to_quaternion().slerp(b.to_quaternion(), t).to_matrix()


# -- walking ---------------------------------------------------------------------------------------

STANCE = 0.62  # share of a step cycle in which a foot is on the ground


def foot_path(p, stride, lift, width, heel, push):
    """Ankle position, foot pitch and toe bend at phase p of a cycle that starts when the heel lands."""
    travel = stride * STANCE
    front = travel * 0.43
    ground = lambda q: front - stride * q  # where the flat foot would be, moving with the ground
    ankle_y, heel_z, ball_z = 0.085, -0.05, 0.125

    def rolled(z, pitch, pivot):
        a = math.radians(pitch)
        dz, dy = -pivot, ankle_y  # ankle seen from the pivot on the ground
        return z + pivot + dz * math.cos(a) + dy * math.sin(a), dy * math.cos(a) - dz * math.sin(a)

    if p < STANCE:
        if p < 0.11:
            pitch, toe = lerp(-heel, 0, ease(p / 0.11)), 0
            z, y = rolled(ground(p), pitch, heel_z)
        elif p < 0.36:
            pitch, toe, z, y = 0, 0, ground(p), ankle_y
        else:
            pitch = push * ((p - 0.36) / (STANCE - 0.36)) ** 1.6
            toe = pitch * 0.7
            z, y = rolled(ground(p), pitch, ball_z)
        return (width, y, z), pitch, toe
    # In the air: a smooth curve from pushing off to landing, starting and ending with the ground's speed
    t = (p - STANCE) / (1 - STANCE)
    z0, y0 = rolled(ground(STANCE), push, ball_z)
    z1, y1 = rolled(ground(0), -heel, heel_z)
    pull = -stride * (1 - STANCE)
    t2, t3 = t * t, t * t * t
    z = (2 * t3 - 3 * t2 + 1) * z0 + (t3 - 2 * t2 + t) * pull * 0.6 + (3 * t2 - 2 * t3) * z1 + (t3 - t2) * pull * 0.6
    y = lerp(y0, y1, ease(t)) + lift * math.sin(math.pi * min(1, t * 1.15)) ** 2 * (1 - t * 0.6)
    pitch = keyed(t, [(0, push), (0.45, push * 0.35), (0.8, -heel * 0.9), (1, -heel)])
    return (width, y, z), pitch, push * 0.7 * (1 - ease(t * 2.5))


def walk(rig, p, stride=1.32, width=0.075, lift=0.035, heel=18, push=42, bounce=0.021, sway=0.017, drop=2.5, swivel=5, lean=2,
         arms=24, elbow=14, out=8, crouch=0.028, arm=None, head=(0, 0, 0), stoop=0):
    """Ordinary walk. Phase 0 is the left heel landing. arm(pose, side, forward) replaces the swing of an arm."""
    lift_now = -crouch - bounce * math.cos(2 * TAU * (p - 0.06))
    left = math.cos(TAU * (p - 0.02))  # 1 when the left leg is in front
    over = math.sin(TAU * (p - 0.02))  # 1 when standing on the left leg
    pose = Pose(rig, hips=(sway * over, lift_now, 0.0), pelvis=(lean, -swivel * left, drop * over),
                spine=(stoop * 0.4, swivel * left, -drop * over * 0.8), chest=(stoop * 0.6, swivel * 0.9 * left, -drop * 0.3 * over))
    for side, shift in ((1, 0), (-1, 0.5)):
        (x, y, z), pitch, toe = foot_path((p + shift) % 1, stride, lift, width, heel, push)
        pose.leg(side, (x * side, y, z), pitch, 6, toe)
        forward = -left * side  # arms go against the legs
        pose.shrug(side, 0, 3 * forward)
        if not (arm and arm(pose, side, forward)):
            pose.arm(side, swing=arms * (forward + 0.12), out=out, elbow=elbow * (1 + 0.45 * forward), inward=14, level=0.3)
    pose.look(head[0] + math.cos(2 * TAU * p) * 0.8, head[1], head[2])
    return pose


def with_phone(side_with_phone):
    def arm(pose, side, forward):
        if side != side_with_phone:
            return False
        s = pose.rig.scale
        base = pose.at['chest'] / s
        pose.reach(side, base + Vector((side * 0.06, 0.03, 0.34)), (side * 0.5, -1, -0.3), ((-side * 0.35, 0.75, 0.5), (-side, 0, 0.2)))
        return True
    return arm


def still_arm(which, swing=2, elbow=6, out=9):
    """An arm that carries something hardly swings."""
    def arm(pose, side, forward):
        if side != which:
            return False
        pose.arm(side, swing=swing + 5 * forward, out=out, elbow=elbow, level=1)
        return True
    return arm


def in_pockets(pose, side, forward):
    s = pose.rig.scale
    hips = pose.at['hips'] / s
    pose.reach(side, hips + pose.rot['hips'] @ Vector((side * 0.185, 0.035, 0.07)), (side * 0.55, 0, -1),
               ((-side * 0.1, -1, 0.28), (0, 0.3, 1)))
    return True


# -- standing --------------------------------------------------------------------------------------

def stand(rig, p, weight=0.0, breath=1, lean=0, yaw=0, crouch=0.012, feet=0.1, spread=9, step=0.0, chest=(0, 0, 0)):
    """Weight on one leg (-1 right .. 1 left), breathing. p runs over the clip."""
    b = wave(p * breath)
    pose = Pose(rig, hips=(0.035 * weight, -crouch - 0.008 * abs(weight) + 0.002 * b, 0), pelvis=(lean, yaw, 3.5 * weight),
                spine=(-0.5 * b, 0, -2.5 * weight), chest=(-1.0 * b + chest[0], chest[1], -2 * weight + chest[2]))
    for side, n in SIDES:
        pose.leg(side, (side * feet, 0.085, step * side), 0, spread)
        pose.shrug(side, 1.2 * b, 0)
        pose.arm(side, swing=3 + b, out=8, elbow=14, inward=16, level=1)
    return pose


def idle(rig, p):
    weight = keyed(p, [(0, 0.8), (0.42, 0.8), (0.55, -0.8), (0.9, -0.8), (1, 0.8)])
    pose = stand(rig, p, weight, breath=2)
    pose.look(1, keyed(p, [(0, 0), (0.12, 0), (0.2, 32), (0.38, 28), (0.5, -5), (0.62, -34), (0.8, -30), (0.92, 0), (1, 0)]), 0)
    return pose


def idle_phone(rig, p, side=-1):
    pose = stand(rig, p, keyed(p, [(0, 0.7), (0.5, 0.7), (0.62, -0.6), (0.9, -0.6), (1, 0.7)]), breath=2)
    with_phone(side)(pose, side, 0)
    up = keyed(p, [(0, 0), (0.68, 0), (0.74, 1), (0.88, 1), (0.95, 0), (1, 0)])
    pose.look(lerp(26, 2, up), lerp(-side * -6, 30, up), 0)
    return pose


def idle_old(rig, p):
    pose = stand(rig, p, 0.35 * wave(p), breath=2, lean=4, crouch=0.035, chest=(14, 0, 0))
    pose.look(3, 22 * wave(p, 0.15), 0)
    return pose


def check_watch(rig, p):
    """Waits, looks at the watch, looks down the road again."""
    pose = stand(rig, p, keyed(p, [(0, 0.7), (0.35, 0.7), (0.5, -0.5), (0.92, -0.5), (1, 0.7)]), breath=2)
    up = keyed(p, [(0, 0), (0.4, 0), (0.5, 1), (0.72, 1), (0.82, 0), (1, 0)])
    if up > 0:
        hang = pose.at['hand.R'] / rig.scale
        chest = pose.at['chest'] / rig.scale
        pose.reach(-1, hang.lerp(chest + Vector((-0.02, 0.02, 0.3)), up), (-1, -0.7, -0.6 * (1 - up)))
    pose.look(keyed(p, [(0, 0), (0.42, 0), (0.52, 24), (0.7, 24), (0.8, 0), (1, 0)]),
              keyed(p, [(0, 8), (0.15, -28), (0.35, -20), (0.5, -6), (0.72, -6), (0.86, 26), (1, 8)]), 0)
    return pose


def shake_fist(rig, p):
    """Cross with the driver, after jumping out of the way."""
    k = keyed(p, [(0, 0), (0.12, 1), (0.85, 1), (1, 0)])
    pose = stand(rig, p, 0.5, breath=1, lean=6 * k, yaw=-8 * k, feet=0.13, step=0.05)
    beat = math.sin(TAU * p * 5)
    low = pose.at['hand.R'] / rig.scale
    pose.reach(-1, low.lerp(Vector((-0.3, 1.72 + 0.07 * beat, 0.3 + 0.05 * beat)), k), (-1, -0.5, -0.3))
    hip = pose.at['hips'] / rig.scale
    pose.reach(1, (pose.at['hand.L'] / rig.scale).lerp(hip + Vector((0.19, 0.06, 0.02)), k), (1, 0.1, -0.7))
    pose.look(2, 4 * beat * k, 0)
    return pose


def leap(rig, p):
    """Jumps out of the way of a car, stumbles and straightens up. Moves forwards in the game meanwhile."""
    up = keyed(p, [(0, -0.05), (0.1, -0.14), (0.3, 0.1), (0.48, -0.02), (0.6, -0.17), (0.8, -0.08), (1, -0.015)])
    lean = keyed(p, [(0, 5), (0.12, 22), (0.32, 30), (0.6, 36), (0.8, 18), (1, 2)])
    pose = Pose(rig, hips=(0, up, 0), pelvis=(lean * 0.6, 0, 0), spine=(lean * 0.2, 0, 0), chest=(lean * 0.3, 0, 0))
    air = max(0, up)
    pose.leg(-1, keyed(p, [(0, (-0.09, 0.085, 0.05)), (0.12, (-0.09, 0.12, 0.0)), (0.34, (-0.09, 0.36, 0.46)),
                           (0.52, (-0.1, 0.085, 0.42)), (0.75, (-0.1, 0.085, 0.16)), (1, (-0.09, 0.085, 0.0))]),
             keyed(p, [(0, 0), (0.34, 10), (0.46, -14), (0.56, 0), (1, 0)]), 6)
    pose.leg(1, keyed(p, [(0, (0.09, 0.085, -0.08)), (0.16, (0.09, 0.15, -0.3)), (0.34, (0.09, 0.4 + air, -0.46)),
                          (0.55, (0.09, 0.22, -0.4)), (0.72, (0.1, 0.16, -0.12)), (0.85, (0.1, 0.085, 0.02)), (1, (0.09, 0.085, 0.0))]),
             keyed(p, [(0, 0), (0.16, 45), (0.34, 62), (0.55, 45), (0.75, 10), (0.85, 0), (1, 0)]), 6)
    fling = keyed(p, [(0, 0), (0.1, -0.35), (0.3, 1), (0.55, 0.7), (0.8, 0.25), (1, 0)])
    for side, _ in SIDES:
        pose.arm(side, swing=125 * fling - (18 if side > 0 else 0) * abs(fling), out=lerp(8, 34, abs(fling)), elbow=lerp(14, 38, abs(fling)), level=0)
    pose.look(lean * 0.25, 0, 0)
    return pose


# -- hailing the taxi ------------------------------------------------------------------------------

def hail(rig, p):
    """One arm high, waving from the elbow, up on the toes now and then."""
    beat = math.sin(TAU * p * 3)
    rise = max(0, wave(p, 0.1)) ** 2
    pose = Pose(rig, hips=(0.02 + 0.01 * beat, -0.02 + 0.045 * rise, 0), pelvis=(0, 6, 2), spine=(-2, 0, 2), chest=(-3, 4, 4 + 1.5 * beat))
    for side, _ in SIDES:
        lifted = 40 * rise
        a = math.radians(lifted)
        pose.leg(side, (side * 0.1, 0.085 * math.cos(a) + 0.125 * math.sin(a), 0.125 - 0.125 * math.cos(a) + 0.085 * math.sin(a)), lifted, 9, lifted)
    pose.shrug(-1, 22, 0)
    pose.reach(-1, (-0.33 + 0.12 * beat, 1.87 + 0.045 * rise - 0.03 * abs(beat), 0.1), (-1, -0.2, 0.15),
               ((0.35 * beat, 1, 0.12), (1, 0, 0.2)))
    pose.arm(1, swing=6 + 3 * beat, out=13, elbow=22, inward=20, level=1)
    pose.look(-3, 3 * beat, 2)
    return pose


def hail_big(rig, p):
    """Jumps up and down with both arms in the air."""
    q = (p * 2) % 1
    up = keyed(q, [(0, -0.09), (0.16, -0.12), (0.45, 0.15), (0.78, -0.03), (1, -0.09)])
    beat = math.sin(TAU * p * 4)
    pose = Pose(rig, hips=(0, up, 0), pelvis=(5 - up * 25, 0, 0), spine=(0, 0, 2 * beat), chest=(-3, 0, 2 * beat))
    air = max(0, up)
    pitch = min(55, air * 420) + max(0, -keyed(q, [(0, 0), (0.78, 0), (1, 0)]))
    for side, _ in SIDES:
        pose.leg(side, (side * 0.12, 0.085 + air * 1.05 + 0.06 * (air > 0) * min(1, air / 0.05), -0.05 * min(1, air / 0.1)), pitch, 10, pitch * 0.5)
        pose.shrug(side, 24, 0)
        cross = beat * (1 if p < 0.5 else -1)
        pose.reach(side, (side * (0.3 + 0.17 * cross), 1.86 + up, 0.08), (side, -0.1, 0.1), ((side * 0.3 * cross, 1, 0), (-side, 0, 0.2)))
    pose.look(-6, 0, 3 * beat)
    return pose


def hail_gentle(rig, p):
    """An elderly lady's wave: hand by the shoulder, a little nod."""
    beat = math.sin(TAU * p * 3)
    pose = stand(rig, p, 0.25 * wave(p), breath=1, lean=3, crouch=0.03, chest=(10, 0, 0))
    chest = pose.at['chest'] / rig.scale
    pose.reach(-1, chest + Vector((-0.27 + 0.025 * beat, 0.27, 0.22)), (-0.7, -1, -0.2), ((0.32 * beat, 1, 0.1), (1, 0, 0.25)))
    pose.arm(1, swing=6, out=9, elbow=12, inward=10, level=1)
    pose.look(2 + 3 * wave(p, 0.2), 0, 3 * wave(p))
    return pose


def hail_star(rig, p):
    """Hand on the hip, two fingers up, as if taxis always stopped."""
    beat = math.sin(TAU * p * 2)
    pose = stand(rig, p, 0.95, breath=1, yaw=-14, feet=0.09, step=0.03)
    hip = pose.at['hips'] / rig.scale
    pose.reach(1, hip + pose.rot['hips'] @ Vector((0.17, 0.09, 0.02)), (1, 0.1, -0.5), ((-0.8, -0.5, 0.35), (0, 0.4, 1)))
    pose.shrug(-1, 12, 0)
    pose.reach(-1, (-0.33 + 0.04 * beat, 1.7 + 0.02 * beat, 0.2), (-0.6, -1, -0.1), ((0.25 * beat, 1, 0.1), (1, 0, 0.2)))
    pose.look(-4, -4 + 5 * wave(p), 4)
    return pose


# -- sitting on a bench (seat 0.47 m high, its middle 0.2 m in front of the origin) -----------------

def sit(rig, p, lean=-7, knees=0.12, ankles=0.12, feet=0.55, slouch=0.0):
    """The seat stays where it is for tall and short people, so heights here are in metres."""
    s = rig.scale
    b = wave(p * 2)
    hip = (0.47 + 0.085 * s) / s
    pose = Pose(rig, hips=(0, hip - rig.hip_y / s + 0.002 * b, (0.11 + slouch) / s), pelvis=(lean, 0, 0),
                spine=(4 - 0.5 * b, 0, 0), chest=(3 - b, 0, 0))
    for side, _ in SIDES:
        pose.leg(side, (side * ankles, 0.085, feet / s), 0, 8, 0, (side * (knees - 0.1) * 4, 1, 0.6))
    return pose


def lap(pose, side, x=0.1, along=0.27, up=0.095):
    """Hand resting on its own thigh."""
    s = pose.rig.scale
    n = 'L' if side > 0 else 'R'
    thigh = (pose.at[f'shin.{n}'] - pose.at[f'thigh.{n}']).normalized()
    at = pose.at[f'thigh.{n}'] / s + thigh * along + Vector((side * (x - 0.1), up, 0))
    pose.reach(side, at, (side * 0.8, -0.1, -1), ((-side * 0.3, -0.12, 1), (-side, 0.2, 0)))


def sit_calm(rig, p):
    pose = sit(rig, p)
    lap(pose, 1)
    lap(pose, -1)
    pose.look(2, keyed(p, [(0, 0), (0.15, 0), (0.27, 38), (0.45, 34), (0.58, -10), (0.7, -40), (0.86, -36), (1, 0)]), 0)
    return pose


def sit_phone(rig, p):
    pose = sit(rig, p, lean=2, slouch=0.0, feet=0.5)
    lap(pose, 1)
    chest = pose.at['chest'] / rig.scale
    pose.reach(-1, chest + Vector((-0.05, -0.06, 0.31)), (-0.6, -1, -0.2), ((0.3, 0.7, 0.55), (1, 0, 0.2)))
    pose.look(keyed(p, [(0, 28), (0.6, 28), (0.68, 4), (0.82, 4), (0.9, 28), (1, 28)]), keyed(p, [(0, 5), (0.6, 5), (0.68, -28), (0.82, -24), (0.9, 5), (1, 5)]), 0)
    return pose


def sit_talk(rig, p):
    """Turned to a neighbour, explaining something with one hand."""
    pose = sit(rig, p, lean=1, feet=0.6)
    lap(pose, -1)
    k = keyed(p, [(0, 0), (0.12, 1), (0.6, 1), (0.72, 0), (1, 0)])
    lap(pose, 1)
    low = pose.at['hand.L'] / rig.scale
    chest = pose.at['chest'] / rig.scale
    beat = math.sin(TAU * p * 6)
    pose.reach(1, low.lerp(chest + Vector((0.2 + 0.05 * beat, 0.0 + 0.05 * beat, 0.32)), k), (1, -1, -0.3))
    pose.look(2 + 2.5 * k * beat, 42 + 4 * wave(p, 0.3), -3)
    return pose


# -- riding a onewheel (sideways on the board, left foot in front) ----------------------------------

DECK = 0.225  # top of the foot pads above the ground


def ride(rig, p, squat=0.1, turned=58, arms=None, wobble=1.0, lean=6, look=(0, 0, 0)):
    """Knees soft, trunk half turned to the front, arms out for balance."""
    s = rig.scale
    b = wave(p)
    b2 = wave(p * 2, 0.1)
    pose = Pose(rig, hips=(-0.015 + 0.012 * b * wobble, DECK / s - squat - 0.012 * b2 * wobble, 0.0), pelvis=(lean, -turned, 0),
                spine=(2, turned * 0.22, 2.5 * b * wobble), chest=(2, turned * 0.28, 3 * b * wobble))
    for side, z in ((1, 0.27), (-1, -0.27)):
        pose.leg(side, (0.045 / s, 0.085 + DECK / s, z / s), 0, -72 if side > 0 else 80, 0,
                 (-0.9, 0, 0.55 * side + 0.15))
    if arms:
        arms(pose, b, b2)
    pose.look(*look)
    return pose


def balancing(spread, lift, amount):
    def arms(pose, b, b2):
        for side, _ in SIDES:
            pose.shrug(side, 6, 0)
            pose.arm(side, swing=(14 if side > 0 else -10) + 5 * b2 * amount, out=spread + side * lift * b * amount, elbow=24 + 6 * b2 * amount,
                     inward=10, level=0)
    return arms


def ride_heavy(rig, p):
    """Relaxed and sure of himself, one hand on his belly at times."""
    return ride(rig, p, squat=0.12, turned=55, arms=balancing(42, 7, 1.0), wobble=1.0, look=(1, 0, 2 * wave(p)))


def ride_mum(rig, p):
    """One hand holds the bump, the other keeps the balance."""
    def arms(pose, b, b2):
        balancing(50, 8, 1.0)(pose, b, b2)
        chest = pose.at['chest'] / rig.scale
        pose.reach(-1, chest + pose.rot['chest'] @ Vector((-0.02, -0.17, 0.285)), (-1, -0.3, -0.2), ((0.9, -0.1, 0.25), (0, 1, 0.3)))
    return ride(rig, p, squat=0.09, turned=52, arms=arms, wobble=0.8, look=(0, 3 * wave(p), 2 * wave(p, 0.2)))


def ride_wobbly(rig, p):
    """Only just staying on: arms circling, hips swinging."""
    def arms(pose, b, b2):
        for side, shift in ((1, 0.0), (-1, 0.45)):
            pose.shrug(side, 10, 0)
            pose.arm(side, swing=34 * wave(p * 2, shift), out=74 + 24 * wave(p * 2, shift + 0.25), elbow=20 + 12 * b2, level=0)
    return ride(rig, p, squat=0.15 + 0.02 * wave(p * 2), turned=60, arms=arms, wobble=2.4, lean=12, look=(4 + 3 * wave(p * 2), 4 * wave(p), 5 * wave(p, 0.1)))


# -- all clips -------------------------------------------------------------------------------------

# name: (seconds, pose, metres walked in one cycle on a full-size person)
CLIPS = {
    'walk': (1.0, lambda r, p: walk(r, p), 1.32),
    'walkBrisk': (0.9, lambda r, p: walk(r, p, stride=1.42, arms=28, elbow=30, bounce=0.026, lean=4, push=46, crouch=0.034), 1.42),
    'walkStroll': (1.2, lambda r, p: walk(r, p, stride=1.12, arms=11, arm=in_pockets, sway=0.022, push=40, lean=0, crouch=0.022, head=(2, 0, 0)), 1.12),
    'walkSway': (1.0, lambda r, p: walk(r, p, stride=1.24, width=0.045, sway=0.024, drop=5, swivel=8, arms=22, elbow=10, out=12, lean=1), 1.24),
    'walkPhone': (1.1, lambda r, p: walk(r, p, stride=1.12, arms=14, arm=with_phone(-1), push=40, lean=1, crouch=0.022, head=(24, 5, 0)), 1.12),
    'walkBag': (1.0, lambda r, p: walk(r, p, stride=1.2, width=0.055, sway=0.02, drop=3.5, arms=20, arm=still_arm(1), lean=1), 1.2),
    'walkOld': (1.1, lambda r, p: walk(r, p, stride=0.82, width=0.09, lift=0.02, heel=8, push=26, bounce=0.008, sway=0.028, arms=12, elbow=24, lean=5,
                                       crouch=0.03, stoop=16, arm=still_arm(1, swing=6, elbow=16), head=(5, 0, 0)), 0.82),
    'idle': (7.0, idle, 0),
    'idlePhone': (6.0, idle_phone, 0),
    'idleOld': (5.0, idle_old, 0),
    'idleWatch': (6.0, check_watch, 0),
    'fist': (1.8, shake_fist, 0),
    'leap': (0.9, leap, 0),
    'hail': (1.8, hail, 0),
    'hailBig': (1.3, hail_big, 0),
    'hailGentle': (2.2, hail_gentle, 0),
    'hailStar': (2.6, hail_star, 0),
    'sit': (8.0, sit_calm, 0),
    'sitPhone': (7.0, sit_phone, 0),
    'sitTalk': (6.0, sit_talk, 0),
    'rideHeavy': (2.6, ride_heavy, 0),
    'rideMum': (2.4, ride_mum, 0),
    'rideWobbly': (2.0, ride_wobbly, 0),
}


def animate(armature, rig):
    """Writes every clip as an action on its own NLA track, named after the clip."""
    data = armature.animation_data_create()
    for name, (seconds, pose, stride) in CLIPS.items():
        action = bpy.data.actions.new(f'{rig.name}.{name}')
        data.action = action
        frames = round(seconds * FPS)
        step = 1 if seconds < 3 else 3
        last = {}
        for f in [*range(0, frames, step), frames]:
            pose(rig, f / frames).write(armature, f, last)
        data.action = None
        track = data.nla_tracks.new()
        track.name = name
        track.strips.new(name, 0, action)
        track.mute = True
        if stride:
            armature[f'stride_{name}'] = stride * rig.scale
    for pb in armature.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
