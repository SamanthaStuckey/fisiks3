import math

GRAVITY = 980.0
RESTITUTION = 0.5
REST_SPEED = 60.0
SOLVER_ITERATIONS = 4
MAX_CCD_HITS = 4

DT_SLOW = 1 / 60
FAST_SUBSTEPS = 4
DT_FAST = DT_SLOW / FAST_SUBSTEPS

DISCRETE = "discrete 60 Hz"
CCD = "CCD 60 Hz"
MULTIRATE = "multi-rate 60/240 Hz"
MODES = [DISCRETE, CCD, MULTIRATE]


class Body:
    def __init__(self, x, y, w, h, vx=0.0, vy=0.0, static=False, fast=False):
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.vx = vx
        self.vy = vy
        self.static = static
        self.fast = fast
        self.inv_mass = 0.0 if static else 1.0 / (w * h)

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h

    @property
    def center_x(self):
        return self.x + self.w / 2

    @property
    def center_y(self):
        return self.y + self.h / 2


def sign(value):
    return 1 if value > 0 else -1


def axis_times(pos, size, speed, other_pos, other_size):
    if speed > 0:
        return (other_pos - (pos + size)) / speed, (other_pos + other_size - pos) / speed
    if speed < 0:
        return (other_pos + other_size - pos) / speed, (other_pos - (pos + size)) / speed
    if pos + size > other_pos and pos < other_pos + other_size:
        return -math.inf, math.inf
    return math.inf, -math.inf


def sweep(a, b, time_left):
    tx_entry, tx_exit = axis_times(a.x, a.w, a.vx, b.x, b.w)
    ty_entry, ty_exit = axis_times(a.y, a.h, a.vy, b.y, b.h)
    entry = max(tx_entry, ty_entry)
    exit_time = min(tx_exit, ty_exit)
    if entry >= exit_time or entry < 0 or entry > time_left:
        return None
    if tx_entry > ty_entry:
        return entry, -sign(a.vx), 0
    return entry, 0, -sign(a.vy)


class World:
    def __init__(self):
        self.static = []
        self.slow = []
        self.fast = []
        self.fast_hits = 0

    def all_bodies(self):
        return self.static + self.slow + self.fast

    def tick(self, mode):
        if mode == MULTIRATE:
            for _ in range(FAST_SUBSTEPS):
                self.step(self.fast, DT_FAST, False)
            fast_steps = FAST_SUBSTEPS
        else:
            self.step(self.fast, DT_SLOW, mode == CCD)
            fast_steps = 1
        self.step(self.slow, DT_SLOW, False)
        return fast_steps

    def step(self, moving, dt, use_ccd):
        for body in moving:
            body.vy += GRAVITY * dt
            if use_ccd:
                self.move_with_ccd(body, dt)
            else:
                body.x += body.vx * dt
                body.y += body.vy * dt
        others = self.all_bodies()
        for _ in range(SOLVER_ITERATIONS):
            for a in moving:
                for b in others:
                    if a is not b:
                        self.resolve(a, b)

    def move_with_ccd(self, body, dt):
        time_left = dt
        for _ in range(MAX_CCD_HITS):
            hit = self.first_hit(body, time_left)
            if hit is None:
                break
            hit_time, nx, ny, other = hit
            body.x += body.vx * hit_time
            body.y += body.vy * hit_time
            self.bounce(body, other, nx, ny)
            time_left -= hit_time
        body.x += body.vx * time_left
        body.y += body.vy * time_left

    def first_hit(self, body, time_left):
        best = None
        for other in self.all_bodies():
            if other is body:
                continue
            hit = sweep(body, other, time_left)
            if hit is not None and (best is None or hit[0] < best[0]):
                best = (hit[0], hit[1], hit[2], other)
        return best

    def resolve(self, a, b):
        overlap_x = min(a.right, b.right) - max(a.x, b.x)
        overlap_y = min(a.bottom, b.bottom) - max(a.y, b.y)
        if overlap_x <= 0 or overlap_y <= 0:
            return
        if overlap_x < overlap_y:
            nx = 1 if a.center_x > b.center_x else -1
            ny = 0
            depth = overlap_x
        else:
            nx = 0
            ny = 1 if a.center_y > b.center_y else -1
            depth = overlap_y
        total_inv_mass = a.inv_mass + b.inv_mass
        a.x += nx * depth * a.inv_mass / total_inv_mass
        a.y += ny * depth * a.inv_mass / total_inv_mass
        b.x -= nx * depth * b.inv_mass / total_inv_mass
        b.y -= ny * depth * b.inv_mass / total_inv_mass
        self.bounce(a, b, nx, ny)

    def bounce(self, a, b, nx, ny):
        normal_speed = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny
        if normal_speed >= 0:
            return
        restitution = RESTITUTION if -normal_speed > REST_SPEED else 0.0
        impulse = -(1 + restitution) * normal_speed / (a.inv_mass + b.inv_mass)
        a.vx += impulse * nx * a.inv_mass
        a.vy += impulse * ny * a.inv_mass
        b.vx -= impulse * nx * b.inv_mass
        b.vy -= impulse * ny * b.inv_mass
        if (a.fast or b.fast) and -normal_speed > REST_SPEED:
            self.fast_hits += 1
