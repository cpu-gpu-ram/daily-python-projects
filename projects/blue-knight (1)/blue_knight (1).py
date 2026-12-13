#!/usr/bin/env python3
"""
BLUE KNIGHT vs. RED LEGION: SANDEVISTAN EDITION
A 2D medieval cyber-action platformer. Pure pygame, all art is procedural.

Run:   python3 blue_knight.py
Needs: pip install pygame

Controls
  Move ........ Arrow keys / A D
  Jump ........ Up / W / Space / Z   (press again in the air = double jump,
                                      press against a wall = wall slide + wall jump)
  Dash ........ Shift / C            (invincibility frames)
  Slash ....... J / X / K            (chain 3 hits for a heavy finisher)
  Sound ....... procedural effects (auto-disabled if no audio device)
  Pause ....... P or Esc (Esc on title quits)       Mute ........ M
  Restart ..... R        Fullscreen ... F11        Quit ... Esc (from title)
  Title screen: Enter to start, 1-9 / 0 to jump to a level (0 = level 10)
"""
import math
import random

import pygame
from pygame import Rect

# --------------------------------------------------------------------------
# constants
# --------------------------------------------------------------------------
W, H = 480, 270            # logical resolution (pixel-art canvas)
FPS = 60
GY = 208                   # ground height

GRAV = 0.45
MAXFALL = 9.0
RUN = 2.2
JUMP_V = 8.4
JUMP2_V = 7.6
WALL_JUMP_V = 7.4
DASH_V = 6.5
DASH_T = 10
DASH_CD = 42
DASH_IFRAMES = 16
HURT_IFRAMES = 55
PLAYER_HP = 6

TIME_SLOW = 0.25           # world speed while a Sandevistan is active (-75%)
PLAYER_SLOW = 0.5          # the knight's neural-link resist: he moves at 50% instead of 25%

LEVEL_NAMES = [
    "The Castle Courtyard", "The Outer Ramparts", "The High Battlements",
    "Dungeon Gate", "The Catacombs", "The Bone Tunnels", "The Abyssal Vault",
    "The Marble Gallery", "The Crimson Hall", "The Royal Throne Room",
]
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]

BIOMES = [
    dict(base=(128, 126, 140), dark=(92, 90, 106), light=(172, 170, 186), top=(84, 170, 80)),
    dict(base=(60, 58, 74), dark=(36, 34, 48), light=(92, 90, 108), top=(84, 104, 82)),
    dict(base=(208, 202, 216), dark=(160, 150, 174), light=(242, 238, 248), top=(214, 170, 60)),
]

# sky gradients for the three courtyard levels (morning, afternoon, sunset)
SKIES = [((86, 156, 236), (196, 228, 252)), ((236, 160, 100), (255, 226, 170)),
         ((110, 56, 112), (250, 146, 92))]

CYAN = (0, 235, 255)
GOLD = (255, 214, 64)


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_col(a, b, t):
    return tuple(int(lerp(a[i], b[i], t)) for i in range(3))


def shade(c, f):
    return tuple(int(clamp(v * f, 0, 255)) for v in c)


# --------------------------------------------------------------------------
# procedural sound effects (no asset files; silently disabled if audio is unavailable)
# --------------------------------------------------------------------------
def _synth(freq0, freq1, dur, vol=0.4, noise=0.0, wave="sine", decay=3.0):
    import array
    rate = 22050
    n = int(rate * dur)
    buf = array.array("h")
    ph = 0.0
    for i in range(n):
        t = i / n
        f = freq0 + (freq1 - freq0) * t
        ph += 2 * math.pi * f / rate
        v = math.sin(ph) if wave == "sine" else (1.0 if math.sin(ph) > 0 else -1.0)
        if noise:
            v = v * (1 - noise) + random.uniform(-1, 1) * noise
        env = (1 - t) ** decay * min(1.0, i / 80)
        buf.append(int(clamp(v * env * vol, -1, 1) * 32000))
    return pygame.mixer.Sound(buffer=buf.tobytes())


def build_sounds():
    S = {}
    S["slash"] = _synth(900, 300, 0.12, 0.3, 0.6)
    S["heavy"] = _synth(500, 120, 0.22, 0.4, 0.5)
    S["hit"] = _synth(220, 70, 0.12, 0.45, 0.5, "square")
    S["hurt"] = _synth(300, 90, 0.28, 0.5, 0.3, "square")
    S["jump"] = _synth(300, 640, 0.12, 0.25)
    S["jump2"] = _synth(450, 900, 0.14, 0.25)
    S["dash"] = _synth(1200, 200, 0.16, 0.25, 0.7)
    S["pickup"] = _synth(660, 1320, 0.2, 0.3, 0.0, "square", 1.5)
    S["warn"] = _synth(420, 420, 0.5, 0.3, 0.0, "square", 0.6)
    S["sande"] = _synth(1600, 80, 0.6, 0.4, 0.2, "sine", 1.2)
    S["boom"] = _synth(140, 30, 0.7, 0.6, 0.7, "sine", 1.5)
    S["portal"] = _synth(300, 1200, 0.8, 0.3, 0.0, "sine", 0.8)
    S["die"] = _synth(400, 40, 0.8, 0.5, 0.2, "square", 1.2)
    return S


# --------------------------------------------------------------------------
# input
# --------------------------------------------------------------------------
KEYMAP = {
    "left": (pygame.K_LEFT, pygame.K_a),
    "right": (pygame.K_RIGHT, pygame.K_d),
    "jump": (pygame.K_UP, pygame.K_w, pygame.K_SPACE, pygame.K_z),
    "dash": (pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_c),
    "attack": (pygame.K_j, pygame.K_x, pygame.K_k),
}


class Inp:
    def __init__(self):
        self.held = set()
        self.pressed = set()

    def h(self, a):
        return a in self.held

    def p(self, a):
        return a in self.pressed


# --------------------------------------------------------------------------
# particles
# --------------------------------------------------------------------------
class Particles:
    def __init__(self):
        self.items = []     # [x, y, vx, vy, life, max, color, size, grav, glow]

    def add(self, x, y, vx, vy, life, color, size=1, grav=0.12, glow=False):
        if len(self.items) < 900:
            self.items.append([x, y, vx, vy, life, life, color, size, grav, glow])

    def blood(self, x, y, d, n=10):
        for _ in range(n):
            a = random.uniform(-1.2, 1.2)
            sp = random.uniform(0.8, 3.2)
            c = random.choice([(190, 20, 30), (150, 10, 20), (220, 40, 40), (110, 5, 15)])
            self.add(x, y, d * math.cos(a) * sp, -abs(math.sin(a)) * sp - 0.6,
                     random.randint(25, 55), c, random.choice((1, 1, 2)), 0.16)

    def neon(self, x, y, n=10, spread=3.0, colors=None):
        colors = colors or [CYAN, (255, 60, 220), GOLD, (140, 255, 255)]
        for _ in range(n):
            a = random.uniform(0, math.tau)
            sp = random.uniform(0.5, spread)
            self.add(x, y, math.cos(a) * sp, math.sin(a) * sp - 0.8,
                     random.randint(18, 42), random.choice(colors), random.choice((1, 2)), 0.08, True)

    def update(self, dt):
        out = []
        for p in self.items:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += p[8] * dt
            p[4] -= dt
            if p[4] > 0:
                out.append(p)
        self.items = out

    def draw(self, surf, cx, cy):
        for p in self.items:
            x, y = int(p[0] - cx), int(p[1] - cy)
            if -4 <= x < W + 4 and -4 <= y < H + 4:
                s = p[7]
                col = p[6]
                if p[4] < p[5] * 0.3:
                    col = shade(col, 0.6)
                pygame.draw.rect(surf, col, (x, y, s, s))
                if p[9]:
                    surf.fill(shade(col, 0.45), (x - 1, y, s + 2, s), special_flags=pygame.BLEND_RGB_ADD)
                    surf.fill(shade(col, 0.45), (x, y - 1, s, s + 2), special_flags=pygame.BLEND_RGB_ADD)


# --------------------------------------------------------------------------
# physics base
# --------------------------------------------------------------------------
class Actor:
    def __init__(self, x, y, w, h):
        self.x, self.y = float(x), float(y)
        self.w, self.h = w, h
        self.vx = self.vy = 0.0
        self.on_ground = False
        self.hit_x = 0
        self.facing = 1
        self.alive = True

    @property
    def rect(self):
        return Rect(math.floor(self.x), math.floor(self.y), self.w, self.h)

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    def physics(self, solids, dt, gravity=GRAV):
        self.vy = min(self.vy + gravity * dt, MAXFALL)
        self.hit_x = 0
        dx = self.vx * dt
        if dx:
            self.x += dx
            r = self.rect
            for s in solids:
                if r.colliderect(s):
                    if dx > 0:
                        self.x = s.left - self.w
                        self.hit_x = 1
                    else:
                        self.x = s.right
                        self.hit_x = -1
                    self.vx = 0.0
                    r = self.rect
        dy = self.vy * dt
        if dy:
            self.y += dy
            r = self.rect
            for s in solids:
                if r.colliderect(s):
                    if dy > 0:
                        self.y = s.top - self.h
                    else:
                        self.y = s.bottom
                    self.vy = 0.0
                    r = self.rect
        r = self.rect
        probe = Rect(r.x, r.bottom, r.w, 1)
        self.on_ground = self.vy >= 0 and any(probe.colliderect(s) for s in solids)
        if self.on_ground:
            self.vy = 0.0

    def wall_side(self, solids):
        r = self.rect
        for side in (-1, 1):
            pr = Rect(r.x + (r.w if side > 0 else -1), r.y + 2, 1, r.h - 4)
            if any(pr.colliderect(s) for s in solids):
                return side
        return 0


# --------------------------------------------------------------------------
# sprites (procedural pixel art)
# --------------------------------------------------------------------------
KNIGHT_PAL = dict(armor=(52, 112, 232), hi=(120, 176, 255), lo=(30, 66, 160), helm=(150, 176, 226),
                  visor=(255, 214, 60), leg=(36, 78, 176), boot=(24, 36, 84), belt=(232, 190, 52),
                  plume=(210, 232, 255), blade=(226, 234, 244))
SOLDIER_PAL = dict(armor=(176, 30, 36), hi=(228, 84, 72), lo=(110, 14, 22), helm=(120, 24, 30),
                   visor=(20, 8, 10), leg=(100, 20, 26), boot=(44, 12, 16), belt=(60, 40, 30),
                   plume=(40, 10, 14), blade=(196, 200, 208))


def draw_humanoid(s, ox, oy, pal, phase, air, sword, soldier=False):
    """Draws a 12x20 knight/soldier facing right with top-left at (ox, oy)."""
    D = pygame.draw.rect
    if air:
        lh = (4, 5)
    else:
        lh = [(6, 6), (5, 6), (6, 6), (6, 5)][int(phase) % 4]
    for i, lx in enumerate((2, 7)):
        D(s, pal["leg"], (ox + lx, oy + 20 - lh[i], 3, lh[i]))
        D(s, pal["boot"], (ox + lx, oy + 18, 4, 2))
    D(s, pal["armor"], (ox + 1, oy + 7, 10, 8))                       # torso
    D(s, pal["hi"], (ox + 2, oy + 8, 2, 5))
    D(s, pal["lo"], (ox + 9, oy + 8, 2, 6))
    D(s, pal["belt"], (ox + 1, oy + 13, 10, 2))
    D(s, pal["hi"], (ox + 0, oy + 6, 4, 3))                           # pauldron
    D(s, pal["helm"], (ox + 2, oy + 0, 8, 8))                         # helmet
    D(s, shade(pal["helm"], 0.7), (ox + 2, oy + 6, 8, 2))
    D(s, pal["visor"], (ox + 5, oy + 3, 5, 2))                        # visor slit
    D(s, pal["plume"], (ox + 1, oy - 2, 6, 2))                        # plume
    D(s, pal["plume"], (ox - 1, oy - 1, 3, 2))
    if soldier:
        D(s, pal["lo"], (ox + 3, oy - 3, 2, 2))
    D(s, pal["armor"], (ox + 8, oy + 8, 4, 3))                        # arm
    bl = pal["blade"]
    if sword == "rest":
        D(s, bl, (ox + 11, oy + 1, 2, 11))
        D(s, pal["belt"], (ox + 10, oy + 11, 4, 1))
    elif sword == "raise":
        D(s, bl, (ox + 9, oy - 8, 2, 14))
        D(s, pal["belt"], (ox + 8, oy + 5, 4, 1))
    elif sword == "swing":
        D(s, bl, (ox + 10, oy + 7, 17, 2))
        D(s, pal["belt"], (ox + 9, oy + 6, 1, 4))
    elif sword == "swing2":      # backhand slash, higher
        D(s, bl, (ox + 10, oy + 3, 17, 2))
        D(s, pal["belt"], (ox + 9, oy + 2, 1, 4))
    elif sword == "heavy":       # finisher: overhead
        D(s, bl, (ox + 12, oy - 6, 2, 16))
        D(s, bl, (ox + 12, oy + 6, 14, 2))
        D(s, pal["belt"], (ox + 11, oy + 5, 4, 1))


def draw_berserker(s, ox, oy, t, glow, pose, phase, air):
    """18x26 body box. Demon-horned helm, glowing spine implants, big blade."""
    D = pygame.draw.rect
    dark, mid, hi = (60, 8, 16), (130, 16, 28), (214, 52, 48)
    lh = (6, 8) if air else [(9, 9), (8, 9), (9, 9), (9, 8)][int(phase) % 4]
    for i, lx in enumerate((3, 10)):
        D(s, dark, (ox + lx, oy + 26 - lh[i], 5, lh[i]))
        D(s, (24, 4, 8), (ox + lx - 1, oy + 23, 7, 3))
    D(s, mid, (ox + 1, oy + 9, 16, 12))                                # torso
    D(s, hi, (ox + 3, oy + 10, 3, 8))
    D(s, dark, (ox + 12, oy + 10, 5, 10))
    D(s, (230, 190, 60), (ox + 1, oy + 18, 16, 2))                     # belt
    D(s, hi, (ox + 11, oy + 7, 7, 4))                                  # big pauldron
    D(s, dark, (ox + 15, oy + 4, 2, 4))                                # shoulder spike
    # spine implants on the back (left side while facing right)
    ic = (190, 255, 255) if glow else (0, 170, 200)
    for k in range(4):
        D(s, ic, (ox - 2, oy + 7 + k * 4, 3, 2))
        D(s, shade(ic, 0.5), (ox - 1, oy + 9 + k * 4, 2, 2))
    D(s, ic, (ox - 3, oy + 5, 2, 1))
    # helmet + horns
    D(s, dark, (ox + 4, oy + 0, 11, 10))
    D(s, mid, (ox + 5, oy + 1, 9, 3))
    D(s, (255, 255, 255) if glow else CYAN, (ox + 9, oy + 4, 5, 2))   # eye slit
    bone = (232, 220, 196)
    pygame.draw.polygon(s, bone, [(ox + 5, oy + 1), (ox + 1, oy - 7), (ox + 8, oy + 0)])
    pygame.draw.polygon(s, bone, [(ox + 14, oy + 1), (ox + 19, oy - 7), (ox + 11, oy + 0)])
    D(s, (160, 8, 20), (ox + 4, oy + 8, 11, 2))
    # greatsword
    bl = (240, 150, 150) if not glow else (200, 255, 255)
    if pose == "windup":
        D(s, bl, (ox + 14, oy - 12, 3, 22))
    elif pose == "slash":
        D(s, bl, (ox + 14, oy + 8, 26, 3))
        D(s, (230, 190, 60), (ox + 13, oy + 6, 2, 8))
    else:
        D(s, bl, (ox + 16, oy + 0, 3, 18))
        D(s, (230, 190, 60), (ox + 14, oy + 16, 7, 2))


def sprite_surface(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def outlined(surf, col=(8, 8, 20, 255)):
    """Adds a 1px dark outline so pixel-art characters pop off any background."""
    ring = tinted(surf, col)
    out = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    for off in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        out.blit(ring, off)
    out.blit(surf, (0, 0))
    return out


def tinted(surf, color):
    m = pygame.mask.from_surface(surf)
    return m.to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0))


# --------------------------------------------------------------------------
# player
# --------------------------------------------------------------------------
class Player(Actor):
    def __init__(self, x, y, g):
        super().__init__(x, y, 12, 20)
        self.g = g
        self.maxhp = self.hp = PLAYER_HP
        self.dead = False
        self.dead_t = 0
        self.hurt_inv = 0.0
        self.dash_inv = 0.0
        self.dash_t = 0.0
        self.dash_cd = 0.0
        self.dash_dir = 1
        self.atk_t = 0.0
        self.atk_cd = 0.0
        self.combo = 0
        self.combo_t = 0.0
        self.hit_set = set()
        self.coyote = 0.0
        self.jbuf = 0.0
        self.air_jumps = 1
        self.wall_lock = 0.0
        self.sliding = 0
        self.anim = 0.0
        self.cape = [[self.x, self.y + 6] for _ in range(6)]
        self.trail = []        # dash afterimages (real-time)

    ATK_TOTAL = 14.0

    @property
    def dashing(self):
        return self.dash_t > 0

    def slash_rect(self):
        """Active slash hitbox, or None."""
        if self.atk_t <= 0:
            return None
        if not (3 <= self.atk_t <= 11):
            return None
        r = self.rect
        reach = 38 if self.combo == 2 else 30
        if self.facing > 0:
            return Rect(r.right - 2, r.y - 5, reach, 28)
        return Rect(r.left - reach + 2, r.y - 5, reach, 28)

    def hurt(self, dmg, srcx, kb=3.0, up=-3.0):
        if self.dead or self.hurt_inv > 0 or self.dash_inv > 0 or self.g.state == "clear":
            return False
        self.hp -= dmg
        self.hurt_inv = HURT_IFRAMES
        d = 1 if self.cx >= srcx else -1
        self.vx = d * kb
        self.vy = up
        self.dash_t = 0
        self.atk_t = 0
        g = self.g
        g.fx.blood(self.cx, self.cy, d, 14)
        g.shake = max(g.shake, 5)
        g.hitstop = max(g.hitstop, 4)
        g.play("hurt")
        if self.hp <= 0:
            g.play("die")
            self.hp = 0
            self.dead = True
            g.fx.blood(self.cx, self.cy, d, 40)
            g.fx.neon(self.cx, self.cy, 24, 4)
            self.vy = -5
        return True

    def heal(self, n):
        self.hp = min(self.maxhp, self.hp + n)

    def update(self, dt, inp, solids):
        g = self.g
        self.anim += dt
        if self.dead:
            self.dead_t += 1
            self.vx *= 0.9
            self.physics(solids, dt)
            self.update_cape(dt)
            return
        for name in ("hurt_inv", "dash_inv", "dash_cd", "atk_cd", "combo_t", "coyote", "jbuf", "wall_lock"):
            setattr(self, name, max(0.0, getattr(self, name) - dt))
        if self.atk_t > 0:
            self.atk_t = max(0.0, self.atk_t - dt)
        d = (1 if inp.h("right") else 0) - (1 if inp.h("left") else 0)
        if inp.p("jump"):
            self.jbuf = 7
        if self.on_ground:
            self.coyote = 6
            self.air_jumps = 1

        # ---- dash ----
        if inp.p("dash") and self.dash_cd <= 0 and self.dash_t <= 0:
            self.dash_dir = d if d else self.facing
            self.facing = self.dash_dir
            self.dash_t = DASH_T
            self.dash_cd = DASH_CD
            self.dash_inv = DASH_IFRAMES
            g.play("dash")
            self.atk_t = 0
            g.fx.neon(self.cx, self.cy, 8, 2, [CYAN, (160, 240, 255)])
        if self.dash_t > 0:
            self.dash_t -= dt
            self.vx = self.dash_dir * DASH_V
            self.vy = 0
            self.trail.append([self.x, self.y, self.facing, 14])
            self.physics(solids, dt, gravity=0)
            if self.hit_x:
                self.dash_t = 0
            self.update_cape(dt)
            self.tick_trail(dt)
            return

        # ---- horizontal ----
        if self.wall_lock <= 0:
            target = d * RUN
            acc = 0.55 if self.on_ground else 0.32
            self.vx += clamp(target - self.vx, -acc * dt, acc * dt)
            if d and self.atk_t <= 0:
                self.facing = d
        # ---- wall slide ----
        ws = self.wall_side(solids)
        self.sliding = 0
        if not self.on_ground and ws and d == ws and self.vy > 0:
            self.sliding = ws
            self.vy = min(self.vy, 1.1)
        # ---- jump ----
        if self.jbuf > 0:
            if self.coyote > 0:
                g.play("jump")
                self.vy = -JUMP_V
                self.coyote = 0
                self.jbuf = 0
                self.air_jumps = 1
                g.fx.neon(self.cx, self.y + self.h, 4, 1.2, [(200, 200, 220)])
            elif not self.on_ground and ws:
                g.play("jump")
                self.vy = -WALL_JUMP_V
                self.vx = -ws * 3.4
                self.facing = -ws
                self.wall_lock = 9
                self.air_jumps = 1
                self.jbuf = 0
                g.fx.neon(self.cx + ws * 6, self.cy, 6, 1.5, [(220, 220, 255)])
            elif self.air_jumps > 0:
                g.play("jump2")
                self.vy = -JUMP2_V
                self.air_jumps -= 1
                self.jbuf = 0
                g.fx.neon(self.cx, self.y + self.h, 8, 2, [CYAN, (255, 255, 255)])
        if self.vy < -3 and not inp.h("jump"):
            self.vy += 0.5 * dt          # short hop when released early
        # ---- attack ----
        if inp.p("attack") and self.atk_cd <= 0:
            self.combo = (self.combo + 1) % 3 if self.combo_t > 0 else 0
            self.atk_t = self.ATK_TOTAL
            g.play("heavy" if self.combo == 2 else "slash")
            self.atk_cd = 15 if self.combo < 2 else 22
            self.combo_t = 36
            self.hit_set = set()
            self.vx += self.facing * (1.6 if self.combo < 2 else 2.4)
        self.physics(solids, dt)
        if self.on_ground:
            self.sliding = 0
        self.update_cape(dt)
        self.tick_trail(dt)

    def tick_trail(self, dt):
        for t in self.trail:
            t[3] -= dt
        self.trail = [t for t in self.trail if t[3] > 0]

    def update_cape(self, dt):
        fx = self.facing
        anchor = (self.cx - fx * 4, self.y + 7)
        self.cape[0] = list(anchor)
        for i in range(1, len(self.cape)):
            prev, cur = self.cape[i - 1], self.cape[i]
            cur[0] += -self.vx * 0.55 * dt - fx * 0.35
            cur[1] += 0.45 - self.vy * 0.18 * dt
            dx, dy = cur[0] - prev[0], cur[1] - prev[1]
            l = math.hypot(dx, dy) or 1.0
            seg = 3.6
            cur[0] = prev[0] + dx / l * seg
            cur[1] = prev[1] + dy / l * seg

    # ---- drawing ----
    def draw(self, surf, cx, cy):
        # dash after-images
        for t in self.trail:
            sp = self.sprite(0, True)
            ghost = tinted(sp, (60, 200, 255, int(30 + 130 * t[3] / 14)))
            if t[2] < 0:
                ghost = pygame.transform.flip(ghost, True, False)
            surf.blit(ghost, (int(t[0] - cx) - 14, int(t[1] - cy) - 6))
        # cape (behind body)
        pts = [(p[0] - cx, p[1] - cy) for p in self.cape]
        top, bot = [], []
        n = len(pts)
        for i, (px, py) in enumerate(pts):
            wdt = lerp(6.0, 2.0, i / (n - 1)) / 2
            top.append((px, py - wdt))
            bot.append((px, py + wdt))
        poly = top + bot[::-1]
        pygame.draw.polygon(surf, (196, 28, 40), poly)
        pygame.draw.lines(surf, (120, 12, 26), False, bot, 1)
        pygame.draw.lines(surf, (240, 70, 70), False, top, 1)
        if self.hurt_inv > 0 and not self.dead and int(self.hurt_inv) // 3 % 2 == 0:
            return
        sp = self.sprite(self.anim * 0.18, not self.on_ground)
        if self.facing < 0:
            sp = pygame.transform.flip(sp, True, False)
        sp = outlined(sp)
        if self.dash_inv > 0:
            sp.fill((60, 120, 160, 0), special_flags=pygame.BLEND_RGBA_ADD)
        surf.blit(sp, (int(self.x - cx) - 14, int(self.y - cy) - 6))

    def sprite(self, phase, air):
        s = sprite_surface(40, 32)
        sword = "rest"
        if self.atk_t > 0:
            sword = ("swing", "swing2", "heavy")[self.combo]
        draw_humanoid(s, 14, 6, KNIGHT_PAL, phase if abs(self.vx) > 0.3 else 0, air, sword)
        return s

    def draw_slash(self, surf, cx, cy):
        if self.atk_t <= 0:
            return
        p = 1.0 - self.atk_t / self.ATK_TOTAL
        if p > 0.85:
            return
        fx = self.facing
        ox = self.cx + fx * 4 - cx
        oy = self.cy - 1 - cy
        radius = 22 + self.combo * 5
        sweep = clamp(p * 1.8, 0, 1)
        if self.combo == 1:
            a_start, a_end = 80, -80          # upward backhand
        else:
            a_start, a_end = -80, 80
        a_now = lerp(a_start, a_end, sweep)
        fade = 1.0 - p * 0.8
        cols = [((60, 170, 255), 0), ((190, 235, 255), 2), ((255, 255, 255), 4)]
        if self.combo == 2:
            cols = [((255, 170, 30), 0), ((255, 226, 110), 2), ((255, 255, 230), 4)]
        for col, off in cols:
            r = radius - off
            pts = []
            steps = 10
            for i in range(steps + 1):
                a = math.radians(lerp(a_start, a_now, i / steps))
                pts.append((ox + fx * math.cos(a) * r, oy + math.sin(a) * r))
            if len(pts) > 1:
                pygame.draw.lines(surf, shade(col, fade), False, pts, 2 if off < 4 else 1)
        # glowing tip spark
        a = math.radians(a_now)
        tx, ty = ox + fx * math.cos(a) * radius, oy + math.sin(a) * radius
        surf.fill((255, 255, 255), (int(tx) - 1, int(ty) - 1, 3, 3))


# --------------------------------------------------------------------------
# enemies
# --------------------------------------------------------------------------
class Soldier(Actor):
    def __init__(self, x, b0, b1, n, g):
        super().__init__(x, GY - 20, 12, 20)
        self.g = g
        self.b0, self.b1 = b0, b1
        self.hp = 3 + (1 if n >= 6 else 0) + (1 if n >= 9 else 0)
        self.speed = random.uniform(0.85, 1.15) * (1.0 + 0.03 * n)
        self.state = "patrol"
        self.dir = random.choice((-1, 1))
        self.facing = self.dir
        self.timer = 0.0
        self.hurt_t = 0.0
        self.lose_t = 0.0
        self.hit_done = False
        self.anim = random.random() * 10

    def hurt(self, dmg, d, kb):
        self.hp -= dmg
        self.hurt_t = 14
        self.g.play("hit")
        self.vx = d * kb
        self.vy = -2.2
        self.state = "recover"
        self.timer = 18
        g = self.g
        g.fx.blood(self.cx, self.cy, d, 10)
        g.fx.neon(self.cx, self.cy - 2, 4, 2.5, [GOLD, (255, 255, 255)])
        if self.hp <= 0:
            self.alive = False
            g.kills += 1
            g.fx.blood(self.cx, self.cy, d, 30)
            g.fx.neon(self.cx, self.cy, 14, 3.2)
            g.shake = max(g.shake, 3)

    def attack_rect(self):
        r = self.rect
        if self.facing > 0:
            return Rect(r.right, r.y + 1, 20, 14)
        return Rect(r.left - 20, r.y + 1, 20, 14)

    def update(self, dt, solids, others):
        g = self.g
        p = g.player
        self.anim += dt * 0.2
        self.timer -= dt
        self.hurt_t = max(0.0, self.hurt_t - dt)
        dx = p.cx - self.cx
        dy = abs(p.cy - self.cy)
        sees = abs(dx) < 150 and dy < 40 and not p.dead
        if self.hurt_t > 0:
            self.vx *= 0.86
        elif self.state == "patrol":
            self.vx = self.dir * 0.5
            self.facing = self.dir
            if self.x <= self.b0:
                self.dir = 1
            elif self.x + self.w >= self.b1:
                self.dir = -1
            if sees:
                self.state = "chase"
                self.lose_t = 0
        elif self.state == "chase":
            want = 1 if dx > 0 else -1
            self.facing = want
            blocked = any(o is not self and o.alive and abs(o.cx - self.cx) < 14 and
                          (o.cx - self.cx) * want > 0 for o in others)
            if abs(dx) > 24 and not blocked:
                self.vx = want * self.speed
            else:
                self.vx *= 0.5
            if not sees:
                self.lose_t += dt
                if self.lose_t > 90:
                    self.state = "patrol"
            else:
                self.lose_t = 0
            if abs(dx) < 28 and dy < 30 and not p.dead:
                self.state = "windup"
                self.timer = 22
                self.vx = 0
        elif self.state == "windup":
            self.vx = 0
            self.facing = 1 if dx > 0 else -1
            if self.timer <= 0:
                self.state = "attack"
                self.timer = 6
                self.hit_done = False
        elif self.state == "attack":
            self.vx = 0
            if not self.hit_done and self.attack_rect().colliderect(p.rect):
                self.hit_done = True
                p.hurt(1, self.cx)
            if self.timer <= 0:
                self.state = "recover"
                self.timer = 26
        elif self.state == "recover":
            self.vx *= 0.8
            if self.timer <= 0:
                self.state = "chase"
        self.physics(solids, dt)
        self.x = clamp(self.x, self.b0, self.b1 - self.w)

    def draw(self, surf, cx, cy):
        s = sprite_surface(40, 32)
        sword = {"windup": "raise", "attack": "swing"}.get(self.state, "rest")
        draw_humanoid(s, 14, 6, SOLDIER_PAL, self.anim if abs(self.vx) > 0.2 else 0,
                      not self.on_ground, sword, soldier=True)
        if self.facing < 0:
            s = pygame.transform.flip(s, True, False)
        s = outlined(s)
        if self.hurt_t > 0:
            s.blit(tinted(s, (255, 255, 255, 200)), (0, 0))
        surf.blit(s, (int(self.x - cx) - 14, int(self.y - cy) - 6))
        if self.state == "windup":      # telegraph
            surf.fill((255, 60, 40), (int(self.cx - cx) - 1, int(self.y - cy) - 12, 2, 4))


class Berserker(Actor):
    def __init__(self, x, n, g):
        super().__init__(x, GY - 26, 18, 26)
        self.g = g
        self.n = n
        self.maxhp = self.hp = 10 + 3 * n
        self.state = "dormant"
        self.timer = 0
        self.sande_cd = 150
        self.sande_t = 0
        self.sub = "aim"
        self.sub_t = 0
        self.dash_hit = False
        self.hit_done = False
        self.hurt_t = 0
        self.facing = -1
        self.anim = 0

    @property
    def sande_active(self):
        return self.state == "sande"

    @property
    def vulnerable(self):
        return self.state not in ("dormant", "intro", "dead")

    def phase2(self):
        return self.hp <= self.maxhp / 2

    def hurt(self, dmg, d, kb):
        if not self.vulnerable:
            return
        if self.state == "stun":
            dmg += 1
        self.hp -= dmg
        self.hurt_t = 8
        g = self.g
        g.play("hit")
        g.fx.blood(self.cx, self.cy - 2, d, 12)
        g.fx.neon(self.cx, self.cy - 4, 6, 3, [CYAN, (255, 255, 255), GOLD])
        if self.state in ("chase", "recover", "stun"):
            self.vx = d * kb * 0.4
        if self.hp <= 0:
            self.hp = 0
            self.state = "dead"
            self.g.play("boom")
            self.timer = 90
            self.vx = 0
            self.g.kills += 1
            for _ in range(5):
                g.fx.blood(self.cx, self.cy, random.choice((-1, 1)), 30)
                g.fx.neon(self.cx, self.cy, 24, 5)
            g.shake = 14
            g.hitstop = 10

    def attack_rect(self):
        r = self.rect
        if self.facing > 0:
            return Rect(r.right, r.y + 6, 34, 14)
        return Rect(r.left - 34, r.y + 6, 34, 14)

    def update(self, solids):
        """Runs in REAL time (dt = 1) so it stays fast while the world is slowed."""
        g = self.g
        p = g.player
        self.anim += 0.2
        self.hurt_t = max(0, self.hurt_t - 1)
        dx = p.cx - self.cx
        dy = p.cy - self.cy
        st = self.state
        if p.dead and st in ("sande", "warn", "windup", "slash"):
            self.state = st = "chase"
            self.vx = 0
        if st == "intro":
            self.timer -= 1
            if self.timer <= 0:
                self.state = "chase"
        elif st == "chase":
            self.facing = 1 if dx > 0 else -1
            speed = 1.1 + 0.05 * self.n + (0.3 if self.phase2() else 0)
            if abs(dx) > 30:
                self.vx = self.facing * speed
            else:
                self.vx *= 0.5
            if self.on_ground and dy < -46 and abs(dx) < 140:
                self.vy = -8.8
            if abs(dx) < 38 and abs(dy) < 34 and not p.dead:
                self.state = "windup"
                self.timer = 16
                self.vx = 0
            self.sande_cd -= 1
            if self.sande_cd <= 0 and not p.dead:
                self.state = "warn"
                g.play("warn")
                self.timer = 60
                self.vx = 0
        elif st == "windup":
            self.vx = 0
            self.facing = 1 if dx > 0 else -1
            self.timer -= 1
            if self.timer <= 0:
                self.state = "slash"
                self.timer = 8
                self.hit_done = False
        elif st == "slash":
            if not self.hit_done and self.attack_rect().colliderect(p.rect):
                self.hit_done = True
                p.hurt(1, self.cx, kb=3.6)
            self.timer -= 1
            if self.timer <= 0:
                self.state = "recover"
                self.timer = 18
        elif st == "recover":
            self.vx *= 0.6
            self.timer -= 1
            if self.timer <= 0:
                self.state = "chase"
        elif st == "warn":
            self.vx = 0
            self.facing = 1 if dx > 0 else -1
            self.timer -= 1
            if self.timer <= 0:
                self.state = "sande"
                g.play("sande")
                self.sande_t = 170
                self.sub = "aim"
                self.sub_t = 10
                g.fx.neon(self.cx, self.cy, 30, 5, [CYAN, (255, 255, 255)])
        elif st == "sande":
            self.sande_t -= 1
            fast = self.phase2()
            if self.sub == "aim":
                self.vx = 0
                self.facing = 1 if dx > 0 else -1
                self.sub_t -= 1
                if self.sub_t <= 0:
                    self.sub = "dash"
                    self.sub_t = 20 if fast else 18
                    self.dash_hit = False
            elif self.sub == "dash":
                self.vx = self.facing * 8.5
                self.sub_t -= 1
                g.add_afterimage(self)
                if not self.dash_hit and self.rect.colliderect(p.rect):
                    self.dash_hit = True
                    p.hurt(2, self.cx, kb=4.5, up=-3.5)
                if self.sub_t <= 0 or self.hit_x:
                    self.vx = 0
                    self.sub = "gap"
                    self.sub_t = 12 if fast else 16
            elif self.sub == "gap":
                self.vx *= 0.5
                self.sub_t -= 1
                if self.sub_t <= 0:
                    self.sub = "aim"
                    self.sub_t = 6 if fast else 10
            if self.sande_t <= 0:
                self.state = "stun"
                self.timer = 60
                self.vx = 0
                cd = (340 - 12 * self.n) * (0.7 if self.phase2() else 1.0)
                self.sande_cd = int(cd)
        elif st == "stun":
            self.vx *= 0.7
            self.timer -= 1
            if self.timer % 6 == 0:
                g.fx.neon(self.cx, self.y + 4, 2, 1.5, [CYAN])
            if self.timer <= 0:
                self.state = "chase"
        elif st == "dead":
            self.vx = 0
            self.timer -= 1
            if self.timer % 4 == 0:
                g.fx.neon(self.cx + random.uniform(-8, 8), self.cy + random.uniform(-12, 12), 6, 3)
                g.fx.blood(self.cx, self.cy, random.choice((-1, 1)), 4)
            if self.timer <= 0:
                self.alive = False
        self.physics(solids, 1.0)

    def pose(self):
        return {"windup": "windup", "slash": "slash"}.get(self.state, "idle")

    def sprite(self, glow=None):
        glow = self.state in ("warn", "sande") if glow is None else glow
        s = sprite_surface(60, 48)
        draw_berserker(s, 20, 14, self.anim, glow, self.pose(),
                       self.anim if abs(self.vx) > 0.3 else 0, not self.on_ground)
        if glow:
            ring = tinted(s, (0, 255, 255, 150))
            out = sprite_surface(60, 48)
            for off in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                out.blit(ring, off)
            out.blit(s, (0, 0))
            s = out
        return s

    def draw(self, surf, cx, cy):
        s = self.sprite()
        if self.facing < 0:
            s = pygame.transform.flip(s, True, False)
        s = outlined(s)
        if self.hurt_t > 0:
            s.blit(tinted(s, (255, 255, 255, 210)), (0, 0))
        surf.blit(s, (int(self.x - cx) - 20, int(self.y - cy) - 14))
        if self.state == "warn":
            surf.fill((0, 255, 255), (int(self.cx - cx) - 1, int(self.y - cy) - 20, 2, 5))


# --------------------------------------------------------------------------
# hazards
# --------------------------------------------------------------------------
class Pendulum:
    def __init__(self, px, py, length, speed, phase, amp):
        self.px, self.py, self.length = px, py, length
        self.speed, self.phase, self.amp = speed, phase, amp

    def update(self, dt):
        self.phase += self.speed * dt

    def tip(self):
        a = self.amp * math.sin(self.phase)
        return self.px + self.length * math.sin(a), self.py + self.length * math.cos(a), a

    def hits(self, rect):
        tx, ty, _ = self.tip()
        r = 8
        cx = clamp(tx, rect.left, rect.right)
        cy = clamp(ty, rect.top, rect.bottom)
        return (tx - cx) ** 2 + (ty - cy) ** 2 <= r * r

    def draw(self, surf, cx, cy):
        tx, ty, a = self.tip()
        sx, sy = self.px - cx, self.py - cy
        ex, ey = tx - cx, ty - cy
        n = 9
        for i in range(n):
            f = i / n
            x, y = int(lerp(sx, ex, f)), int(lerp(sy, ey, f))
            surf.fill((120, 120, 132) if i % 2 else (84, 84, 96), (x - 1, y - 1, 2, 2))
        # double-bladed axe head
        c = (int(ex), int(ey))
        pygame.draw.circle(surf, (60, 60, 72), c, 9)
        pygame.draw.circle(surf, (190, 196, 210), c, 8, 2)
        pygame.draw.circle(surf, (230, 40, 50), c, 3)
        for k in range(8):
            ang = k * math.pi / 4 + self.phase * 3
            pygame.draw.line(surf, (210, 214, 226), c,
                             (c[0] + math.cos(ang) * 11, c[1] + math.sin(ang) * 11), 1)
        pygame.draw.circle(surf, (200, 200, 210), (int(sx), int(sy)), 3)


# --------------------------------------------------------------------------
# level generation
# --------------------------------------------------------------------------
class Level:
    pass


def build_level(n):
    rng = random.Random(7919 * n + 13)
    biome = 0 if n <= 3 else 1 if n <= 7 else 2
    L = Level()
    L.n, L.biome = n, biome
    L.name = LEVEL_NAMES[n - 1]
    L.length = 2500 + 170 * n
    L.arena_x = L.length - 540
    L.blocks = []          # visual stone blocks other than floors (pillars, platforms)
    L.spikes = []
    L.pendulums = []
    L.soldiers = []        # (x, bounds0, bounds1)
    L.hearts = []
    L.beams = []
    L.pits = []
    L.torches = []
    L.spawn = (40, GY - 20)

    per_fight = min(4, 1 + (n + 1) // 3)
    hazards = {
        0: ["spikes", "pillar", "platforms", "pendulum"],
        1: ["spikes", "spike2", "pit", "pillar2", "pendulum", "pit", "spikes"],
        2: ["spikes", "pendulum", "pit", "pillar2", "spike2", "platforms"],
    }[biome]
    if n == 1:
        hazards = [h for h in hazards if h != "pendulum"]
    hazards = hazards[:]
    rng.shuffle(hazards)
    if n >= 2:        # every level from 2 on features swinging pendulum blades
        hazards.remove("pendulum")
        hazards.insert(0, "pendulum")
    x = 260
    slot = 0
    hz_i = 0
    while x < L.arena_x - 360:
        if slot % 3 == 0:
            kind = "fight"
        else:
            kind = hazards[hz_i % len(hazards)]
            hz_i += 1
            if n < 4 and kind in ("pit", "spike2"):
                kind = "spikes"
        slot += 1
        if kind == "fight":
            w = 300 + 20 * biome
            k = rng.randint(max(1, per_fight - 1), per_fight)
            if n == 1:
                k = 1
            for i in range(k):
                L.soldiers.append((x + 50 + (w - 100) * (i + 0.5) / k, x + 8, x + w - 8))
            if rng.random() < 0.35:
                L.hearts.append((x + w - 24, GY - 12))
            x += w
        elif kind == "spikes":
            sw = min(64, 40 + 3 * n)
            L.spikes.append(Rect(x + 60, GY - 6, sw, 6))
            if n >= 2:
                L.blocks.append(Rect(x + 60 + sw // 2 - 28, GY - 70, 56, 8))
            x += 60 + sw + 60
        elif kind == "spike2":
            L.spikes.append(Rect(x + 50, GY - 6, 48, 6))
            L.spikes.append(Rect(x + 50 + 48 + 44, GY - 6, 48, 6))
            x += 50 + 48 + 44 + 48 + 50
        elif kind == "pillar":
            h = rng.randint(80, 108)
            L.blocks.append(Rect(x + 70, GY - h, 16, h))
            if rng.random() < 0.5:
                L.hearts.append((x + 70 + 4, GY - h - 12))
            x += 70 + 16 + 70
        elif kind == "pillar2":
            L.blocks.append(Rect(x + 60, GY - 90, 16, 90))
            L.blocks.append(Rect(x + 60 + 16 + 80, GY - 104, 16, 104))
            x += 60 + 16 + 80 + 16 + 60
        elif kind == "platforms":
            L.blocks.append(Rect(x + 50, GY - 44, 56, 8))
            L.blocks.append(Rect(x + 120, GY - 84, 56, 8))
            L.blocks.append(Rect(x + 190, GY - 58, 56, 8))
            L.hearts.append((x + 144, GY - 96))
            L.soldiers.append((x + 130, x + 8, x + 272))
            x += 280
        elif kind == "pendulum":
            ys = 40
            L.beams.append(Rect(x + 30, ys - 6, 210, 8))
            spd = 0.035 + 0.002 * n
            L.pendulums.append(Pendulum(x + (95 if n >= 3 else 135), ys, 150, spd, 0.0, 1.0))
            if n >= 3:
                L.pendulums.append(Pendulum(x + 175, ys, 150, spd, math.pi, 1.0))
            x += 270
        elif kind == "pit":
            pw = min(64, 52 + 2 * max(0, n - 4))
            L.pits.append((x + 70, pw))
            x += 70 + pw + 70
    # floors with pit gaps
    L.floors = []
    pos = -40
    for px, pw in L.pits:
        L.floors.append(Rect(pos, GY, px - pos, 70))
        pos = px + pw
    L.floors.append(Rect(pos, GY, L.length + 40 - pos, 70))
    pit_floors = [Rect(px, GY + 48, pw, 40) for px, pw in L.pits]
    for px, pw in L.pits:
        L.spikes.append(Rect(px, GY + 48 - 7, pw, 7))
    # arena
    ax = L.arena_x
    L.blocks.append(Rect(ax + 110, GY - 52, 72, 8))
    L.blocks.append(Rect(ax + 330, GY - 52, 72, 8))
    L.hearts.append((ax + 140, GY - 64))
    L.boss_x = ax + 440
    L.portal_x = L.length - 60
    L.trigger_x = ax + 30
    L.lock = Rect(ax - 12, -100, 12, GY + 100)
    walls = [Rect(-40, -300, 40, 700), Rect(L.length, -300, 40, 700)]
    L.solids = L.floors + pit_floors + L.blocks + walls
    L.pit_floors = pit_floors
    if biome == 1:
        for tx in range(150, L.length, 130):
            L.torches.append((tx, 112))
    return L


# --------------------------------------------------------------------------
# backgrounds / scenery
# --------------------------------------------------------------------------
def gradient(w, h, top, bot):
    s = pygame.Surface((w, h))
    for y in range(h):
        pygame.draw.line(s, lerp_col(top, bot, y / (h - 1)), (0, y), (w, y))
    return s


def radial_alpha(r):
    s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
    for i in range(r, 0, -2):
        a = int(255 * (1 - i / r) ** 1.4)
        pygame.draw.circle(s, (255, 255, 255, a), (r, r), i)
    return s


def radial_add(r, color):
    s = pygame.Surface((r * 2, r * 2))
    for i in range(r, 0, -2):
        f = (1 - i / r) ** 1.8
        pygame.draw.circle(s, shade(color, f), (r, r), i)
    return s


class Scenery:
    TILE = 960

    def __init__(self, level):
        n, b = level.n, level.biome
        rng = random.Random(500 + n)
        T = self.TILE
        self.biome = b
        self.layers = []      # (surface, parallax)
        if b == 0:
            top, bot = SKIES[n - 1]
            self.sky = gradient(W, H, top, bot)
            sun = pygame.Surface((W, H), pygame.SRCALPHA)
            sc = (255, 244, 200) if n == 1 else (255, 214, 140) if n == 2 else (255, 120, 80)
            sy = 60 if n == 1 else 100 if n == 2 else 150
            for r, a in ((34, 40), (26, 80), (18, 255)):
                pygame.draw.circle(sun, sc + (a,), (350, sy), r)
            self.sky.blit(sun, (0, 0))
            clouds = pygame.Surface((T, H), pygame.SRCALPHA)
            for _ in range(9):
                cx, cy = rng.randint(20, T - 80), rng.randint(14, 100)
                for k in range(rng.randint(3, 5)):
                    pygame.draw.ellipse(clouds, (255, 255, 255, 190),
                                        (cx + k * 14, cy + rng.randint(-4, 4), 34, 14))
            hills = pygame.Surface((T, H), pygame.SRCALPHA)
            hc = lerp_col((96, 150, 130), shade(bot, 0.7), 0.3)
            pts = [(x, 150 + 22 * math.sin(2 * math.pi * 3 * x / T) + 10 * math.sin(2 * math.pi * 7 * x / T))
                   for x in range(0, T + 1, 8)]
            pygame.draw.polygon(hills, hc, pts + [(T, H), (0, H)])
            castle = pygame.Surface((T, H), pygame.SRCALPHA)
            cc = lerp_col((92, 100, 140), shade(bot, 0.6), 0.35)
            for tx in range(40, T - 120, 320):
                self.tower(castle, tx, rng, cc)
            self.layers = [(clouds, 0.08), (hills, 0.2), (castle, 0.4)]
        elif b == 1:
            tint = clamp((n - 4) / 3.0, 0, 1)
            self.sky = gradient(W, H, lerp_col((16, 14, 24), (10, 18, 20), tint),
                                lerp_col((26, 22, 36), (14, 26, 26), tint))
            wall = pygame.Surface((T, H), pygame.SRCALPHA)
            bc = lerp_col((34, 32, 46), (24, 40, 38), tint)
            for yy in range(0, H, 10):
                for xx in range(-(yy // 10 % 2) * 12, T, 24):
                    shd = rng.uniform(0.85, 1.15)
                    pygame.draw.rect(wall, shade(bc, shd), (xx, yy, 23, 9))
            for ax in range(0, T, 160):
                pygame.draw.rect(wall, (14, 12, 20), (ax + 40, 40, 60, 200))
                pygame.draw.ellipse(wall, (14, 12, 20), (ax + 40, 10, 60, 60))
                pygame.draw.rect(wall, shade(bc, 1.5), (ax + 36, 40, 4, 200))
                pygame.draw.rect(wall, shade(bc, 1.5), (ax + 100, 40, 4, 200))
            for cx_ in range(30, T, 90):
                ln = rng.randint(30, 90)
                for i in range(0, ln, 4):
                    pygame.draw.rect(wall, (90, 90, 100), (cx_ + (i // 4 % 2), i, 2, 3))
            self.layers = [(wall, 0.5)]
        else:
            tint = (n - 8) / 2.0
            self.sky = gradient(W, H, lerp_col((46, 8, 18), (30, 6, 24), tint),
                                lerp_col((104, 24, 34), (70, 14, 40), tint))
            far = pygame.Surface((T, H), pygame.SRCALPHA)
            for ax in range(0, T, 160):
                pygame.draw.rect(far, (60, 10, 22), (ax + 30, 50, 100, 200))
                pygame.draw.ellipse(far, (60, 10, 22), (ax + 30, 20, 100, 60))
                pygame.draw.rect(far, (255, 190, 90), (ax + 60, 70, 40, 90))      # window light
                pygame.draw.ellipse(far, (255, 190, 90), (ax + 60, 50, 40, 40))
                for k in range(4):
                    pygame.draw.line(far, (60, 10, 22), (ax + 70 + k * 7, 50), (ax + 70 + k * 7, 160), 1)
                pygame.draw.rect(far, (170, 18, 34), (ax + 6, 26, 14, 70))        # banner
                pygame.draw.polygon(far, (170, 18, 34), [(ax + 6, 96), (ax + 20, 96), (ax + 13, 108)])
                pygame.draw.rect(far, (230, 180, 60), (ax + 11, 40, 4, 16))
            cols = pygame.Surface((T, H), pygame.SRCALPHA)
            for ax in range(0, T, 160):
                self.column(cols, ax + 70)
            self.layers = [(far, 0.3), (cols, 0.62)]
        # lighting caches
        self.glow_a = {}
        self.glow_c = {}
        self.darkness = int(150 + (n - 4) * 14) if b == 1 else 0

    @staticmethod
    def tower(s, x, rng, c):
        w = rng.randint(40, 56)
        h = rng.randint(90, 140)
        base = GY + 30
        pygame.draw.rect(s, c, (x, base - h, w, h + 40))
        for k in range(0, w, 10):
            pygame.draw.rect(s, c, (x + k, base - h - 8, 6, 8))
        pygame.draw.rect(s, shade(c, 0.55), (x + w // 2 - 3, base - h + 22, 6, 12))
        pygame.draw.rect(s, c, (x + w + 6, base - 70, 90, 110))
        for k in range(0, 90, 10):
            pygame.draw.rect(s, c, (x + w + 6 + k, base - 78, 6, 8))
        pygame.draw.line(s, shade(c, 0.6), (x + w // 2, base - h - 8), (x + w // 2, base - h - 28), 1)
        pygame.draw.polygon(s, (190, 40, 50), [(x + w // 2, base - h - 28), (x + w // 2 + 14, base - h - 23),
                                               (x + w // 2, base - h - 18)])

    @staticmethod
    def column(s, x):
        m, dk, lt = (222, 216, 228), (164, 156, 178), (248, 244, 252)
        pygame.draw.rect(s, dk, (x - 4, 196, 30, 20))                  # base
        pygame.draw.rect(s, m, (x - 2, 192, 26, 8))
        pygame.draw.rect(s, m, (x, 40, 22, 156))                       # shaft
        for k in range(4):
            pygame.draw.line(s, dk, (x + 3 + k * 5, 42), (x + 3 + k * 5, 194), 1)
        pygame.draw.rect(s, lt, (x + 1, 40, 2, 156))
        pygame.draw.rect(s, m, (x - 4, 30, 30, 12))                    # capital
        pygame.draw.rect(s, (214, 170, 60), (x - 4, 28, 30, 3))
        pygame.draw.rect(s, dk, (x - 6, 20, 34, 10))

    def glow_alpha(self, r):
        if r not in self.glow_a:
            self.glow_a[r] = radial_alpha(r)
        return self.glow_a[r]

    def glow_add(self, r, color):
        k = (r, color)
        if k not in self.glow_c:
            self.glow_c[k] = radial_add(r, color)
        return self.glow_c[k]

    def draw_back(self, surf, camx):
        surf.blit(self.sky, (0, 0))
        T = self.TILE
        for layer, par in self.layers:
            off = int(camx * par) % T
            surf.blit(layer, (-off, 0))
            if T - off < W:
                surf.blit(layer, (T - off, 0))


def draw_block(surf, r, camx, pal, ground=False, biome=0):
    sr = r.move(-int(camx), 0)
    vis = sr.clip(surf.get_rect())
    if vis.w <= 0 or vis.h <= 0:
        return
    surf.fill(pal["base"], vis)
    old = surf.get_clip()
    surf.set_clip(vis)
    row = 0
    yy = sr.top
    while yy < sr.bottom:
        if yy + 8 > vis.top - 8 and yy < vis.bottom:
            pygame.draw.line(surf, pal["dark"], (vis.left, yy + 7), (vis.right, yy + 7))
            off = (row % 2) * 8
            base = sr.left + off
            start = base + ((vis.left - base) // 16) * 16
            for xx in range(start, vis.right, 16):
                pygame.draw.line(surf, pal["dark"], (xx, yy), (xx, yy + 7))
        yy += 8
        row += 1
    # top rim
    top = sr.top
    if biome == 0 and ground:
        surf.fill(pal["top"], (sr.x, top, sr.w, 4))
        surf.fill(shade(pal["top"], 1.25), (sr.x, top, sr.w, 1))
        for gx in range(max(vis.left, sr.x), vis.right, 3):
            if (gx * 7 + int(camx)) % 5 == 0:
                surf.fill(pal["top"], (gx, top - 2, 1, 2))
    elif biome == 2 and ground:
        surf.fill((150, 14, 30), (sr.x, top, sr.w, 5))            # crimson carpet
        surf.fill((60, 4, 14), (sr.x, top + 4, sr.w, 1))
        surf.fill(pal["top"], (sr.x, top, sr.w, 1))
    else:
        surf.fill(pal["light"], (sr.x, top, sr.w, 2))
        if biome == 1:
            surf.fill(pal["top"], (sr.x, top, sr.w, 1))
    surf.set_clip(old)
    if r.h < 70 or not ground:
        # edges of floating blocks
        pygame.draw.rect(surf, pal["dark"], sr, 1)


def draw_spikes(surf, r, camx, camy=0):
    x0 = r.x - int(camx)
    for sx in range(0, r.w, 6):
        pts = [(x0 + sx, r.bottom), (x0 + sx + 3, r.top - 1), (x0 + sx + 6, r.bottom)]
        pygame.draw.polygon(surf, (176, 182, 196), pts)
        pygame.draw.line(surf, (236, 240, 250), pts[0], pts[1], 1)
        surf.fill((190, 40, 40), (x0 + sx + 3, r.top, 1, 1))


# --------------------------------------------------------------------------
# game
# --------------------------------------------------------------------------
class Game:
    def __init__(self):
        pygame.font.init()
        self.canvas = pygame.Surface((W, H))
        self.f_s = pygame.font.Font(None, 16)
        self.f_m = pygame.font.Font(None, 24)
        self.f_l = pygame.font.Font(None, 46)
        self.text_cache = {}
        self.fx = Particles()
        self.state = "title"
        self.t = 0
        self.shake = 0.0
        self.hitstop = 0
        self.ts = 1.0
        self.cam = 0.0
        self.kills = 0
        self.level_no = 1
        self.fade = 0.0
        self.banner = 0
        self.after = []
        self.portal = None
        self.sounds = {}
        self.build_matrix()
        self.muted = False
        self.paused = False
        self.start_level(1, to_title=True)

    # ------------- setup -------------
    def build_matrix(self):
        rng = random.Random(3)
        chars = "01ABCDEF<>/\\+=*#"
        self.glyphs = []
        for a in (255, 150, 70):
            row = []
            for c in chars:
                s = self.f_s.render(c, False, (0, 255, 210))
                s.set_alpha(a)
                row.append(s)
            self.glyphs.append(row)
        self.cols = [(i * 11 + rng.randint(0, 4), rng.uniform(1.2, 3.6), rng.randint(0, 400),
                      rng.randint(0, 99)) for i in range(W // 11 + 1)]
        self.vignette = pygame.Surface((W, H), pygame.SRCALPHA)
        for i in range(0, 56, 2):
            pygame.draw.rect(self.vignette, (0, 0, 10, int(110 * (1 - i / 56) ** 2)),
                             (i, i, W - 2 * i, H - 2 * i), 2)
        self.scan = pygame.Surface((W, H), pygame.SRCALPHA)
        for y in range(0, H, 3):
            pygame.draw.line(self.scan, (0, 30, 40, 55), (0, y), (W, y))

    def start_level(self, n, to_title=False, retry=False):
        self.level_no = n
        self.paused = False
        self.L = build_level(n)
        self.scenery = Scenery(self.L)
        self.solids = list(self.L.solids)
        self.player = Player(*self.L.spawn, self)
        self.soldiers = [Soldier(x, b0, b1, n, self) for (x, b0, b1) in self.L.soldiers]
        self.boss = Berserker(self.L.boss_x, n, self)
        self.pendulums = [Pendulum(p.px, p.py, p.length, p.speed, p.phase, p.amp) for p in self.L.pendulums]
        self.hearts = [[x, y, random.random() * 6] for (x, y) in self.L.hearts]
        self.fx = Particles()
        self.after = []
        self.portal = None
        self.locked = False
        if to_title or n == 1:
            self.kills = 0
        elif retry:
            self.kills = self.level_kills_start      # a retry must not keep kills from the failed attempt
        self.level_kills_start = self.kills
        self.ts = 1.0
        self.cam = 0.0
        self.shake = 0.0
        self.hitstop = 0
        self.fade = 1.0
        self.banner = 0
        self.state = "title" if to_title else "play"
        self.clear_t = 0
        self.dead_msg_t = 0
        self.level_time = 0

    def play(self, name):
        if self.muted:
            return
        snd = self.sounds.get(name)
        if snd is not None:
            snd.play()

    def shadow(self, wd):
        if not hasattr(self, "_shadows"):
            self._shadows = {}
        if wd not in self._shadows:
            sh = pygame.Surface((wd, 5), pygame.SRCALPHA)
            pygame.draw.ellipse(sh, (0, 0, 0, 90), (0, 0, wd, 5))
            self._shadows[wd] = sh
        return self._shadows[wd]

    def add_afterimage(self, boss):
        self.after.append([boss.x, boss.y, boss.facing, 16])

    # ------------- text -------------
    def text(self, s, font, color, shadow=True):
        key = (s, id(font), color, shadow)
        if key not in self.text_cache:
            img = font.render(s, False, color)
            if shadow:
                sh = font.render(s, False, (0, 0, 0))
                out = pygame.Surface((img.get_width() + 1, img.get_height() + 1), pygame.SRCALPHA)
                out.blit(sh, (1, 1))
                out.blit(img, (0, 0))
                img = out
            if len(self.text_cache) > 400:
                self.text_cache.clear()
            self.text_cache[key] = img
        return self.text_cache[key]

    def put(self, surf, s, font, color, x, y, anchor="l"):
        img = self.text(s, font, color)
        if anchor == "c":
            x -= img.get_width() // 2
        elif anchor == "r":
            x -= img.get_width()
        surf.blit(img, (x, y))

    # ------------- update -------------
    def update(self, inp):
        self.t += 1
        P = inp.pressed
        if self.state == "title":
            self.fx.update(1)
            if "start" in P:
                self.start_level(1)
            for i in range(1, 11):
                if ("lv%d" % i) in P:
                    self.start_level(i)
            return
        if self.state == "win":
            self.fx.update(1)
            if "start" in P:
                self.start_level(1, to_title=True)
            return
        if "pause" in P and self.state in ("play", "dead"):
            self.paused = not self.paused
        if self.paused:
            if "title" in P:
                self.start_level(1, to_title=True)
                return
            if "restart" in P:
                self.paused = False
                self.start_level(self.level_no, retry=True)
            return
        if "restart" in P and self.state in ("play", "dead"):
            self.start_level(self.level_no, retry=True)
            return
        if self.state == "dead" and "start" in P and self.dead_msg_t > 60:
            self.start_level(self.level_no, retry=True)
            return
        self.world(inp)

    def world(self, inp):
        L, p, boss = self.L, self.player, self.boss
        self.fade = max(0.0, self.fade - 0.04)
        if self.hitstop > 0:
            self.hitstop -= 1
            return
        self.level_time += 1
        # ---- time dilation ----
        target = TIME_SLOW if boss.sande_active else 1.0
        self.ts += (target - self.ts) * 0.2
        if abs(self.ts - target) < 0.01:
            self.ts = target
        ts = self.ts
        k = (1.0 - ts) / (1.0 - TIME_SLOW)
        pdt = 1.0 - k * (1.0 - PLAYER_SLOW)

        # ---- arena trigger ----
        if not self.locked and boss.state == "dormant" and p.x > L.trigger_x:
            self.locked = True
            self.solids.append(L.lock)
            boss.state = "intro"
            boss.timer = 110
            self.banner = 160
            self.shake = 6
        if self.banner > 0:
            self.banner -= 1

        # ---- player ----
        if self.state == "clear":
            self.clear_t += 1
            p.update(pdt, Inp(), self.solids)
            if self.clear_t > 75:
                if self.level_no >= 10:
                    self.state = "win"
                else:
                    self.start_level(self.level_no + 1)
                return
        else:
            p.update(pdt, inp, self.solids)
        if p.dead and self.state == "play":
            self.state = "dead"
            self.dead_msg_t = 0
        if self.state == "dead":
            self.dead_msg_t += 1

        # ---- enemies ----
        live = [s for s in self.soldiers if s.alive]
        for s in live:
            s.update(ts, self.solids, live)
        self.soldiers = [s for s in self.soldiers if s.alive]
        if boss.alive:
            boss.update(self.solids)
        elif self.portal is None:
            self.portal = Rect(L.portal_x - 14, GY - 44, 28, 44)
            self.play("portal")
            self.solids = [s for s in self.solids if s is not L.lock]
            self.locked = False
            self.fx.neon(L.portal_x, GY - 20, 40, 5, [GOLD, (255, 255, 200)])

        # ---- hazards ----
        for pe in self.pendulums:
            pe.update(ts)
            if not p.dead and pe.hits(p.rect):
                p.hurt(1, pe.tip()[0], kb=3.2)
        pr = p.rect
        if not p.dead:
            for sp in L.spikes:
                if sp.colliderect(pr):
                    if p.hurt(1, p.cx + (random.choice((-1, 1))), kb=1.5, up=-6.5):
                        self.fx.blood(p.cx, p.y + p.h, 1, 8)
        # ---- pickups ----
        for h in list(self.hearts):
            h[2] += 0.06 * ts
            if not p.dead and Rect(int(h[0]), int(h[1]), 10, 10).colliderect(pr) and p.hp < p.maxhp:
                p.heal(2)
                self.play("pickup")
                self.hearts.remove(h)
                self.fx.neon(h[0] + 5, h[1] + 5, 14, 2.5, [(255, 90, 120), (255, 255, 255)])
        # ---- portal ----
        if self.portal is not None:
            if self.t % 2 == 0:
                a = random.uniform(0, math.tau)
                self.fx.add(L.portal_x + math.cos(a) * 12, GY - 20 + math.sin(a) * 20,
                            0, -0.6, 40, random.choice((GOLD, (255, 255, 200))), 1, -0.01, True)
            if self.state == "play" and self.portal.colliderect(pr):
                self.state = "clear"
                self.clear_t = 0
                self.fx.neon(p.cx, p.cy, 40, 5, [GOLD, (255, 255, 255)])

        # ---- player slash vs enemies ----
        sr = p.slash_rect()
        if sr is not None and not p.dead:
            dmg = 2 if p.combo == 2 else 1
            kb = 4.5 if p.combo == 2 else 2.6
            for e in self.soldiers + ([boss] if boss.alive else []):
                if id(e) in p.hit_set or not e.alive:
                    continue
                if isinstance(e, Berserker) and not e.vulnerable:
                    continue
                if sr.colliderect(e.rect):
                    p.hit_set.add(id(e))
                    e.hurt(dmg, p.facing, kb)
                    self.hitstop = max(self.hitstop, 3 if dmg == 1 else 5)
                    self.shake = max(self.shake, 2 if dmg == 1 else 4)

        # ---- particles / fx ----
        self.fx.update(ts)
        for a in self.after:
            a[3] -= 1
        self.after = [a for a in self.after if a[3] > 0]
        self.shake *= 0.85
        if self.shake < 0.2:
            self.shake = 0
        # ---- camera ----
        tgt = clamp(p.cx - W / 2 + p.facing * 28, 0, L.length - W)
        self.cam += (tgt - self.cam) * 0.12
        if self.t == 0:
            self.cam = tgt

    # ------------- drawing -------------
    def draw(self, out=None):
        c = self.canvas
        if self.state in ("title", "win"):
            self.draw_title_scene(c)
        else:
            self.draw_world(c)
        if out is not None:
            out.blit(c, (0, 0))
        return c

    def draw_world(self, c):
        L, p, boss = self.L, self.player, self.boss
        biome = BIOMES[L.biome]
        sh = self.shake
        camx = self.cam + (random.uniform(-sh, sh) if sh else 0)
        camy = random.uniform(-sh, sh) if sh else 0
        icx = int(camx)
        icy = int(camy)
        # world is drawn onto a work surface so we can offset vertically for shake
        self.scenery.draw_back(c, camx)
        for tx, ty in L.torches:
            sx = tx - icx
            if -20 < sx < W + 20:
                self.draw_torch(c, sx, ty)
        for r in L.beams:
            c.fill((60, 56, 70), r.move(-icx, 0))
            c.fill((96, 92, 110), (r.x - icx, r.y, r.w, 2))
        for r in L.floors:
            draw_block(c, r, icx, biome, True, L.biome)
        for r in L.pit_floors:
            draw_block(c, r, icx, biome, False, L.biome)
        for r in L.blocks:
            draw_block(c, r, icx, biome, False, L.biome)
        if self.locked:
            self.draw_lock(c, icx)
        for sp in L.spikes:
            draw_spikes(c, sp, icx)
        for pe in self.pendulums:
            pe.draw(c, icx, 0)
        for hx, hy, ph in self.hearts:
            yy = hy + math.sin(ph) * 2
            self.draw_heart(c, int(hx - icx), int(yy), 1, (240, 60, 90))
        if self.portal is not None:
            self.draw_portal(c, icx)
        # soft ground shadows
        for ent, wd in [(p, 16)] + [(e, 16) for e in self.soldiers] + ([(boss, 22)] if boss.alive else []):
            if ent.on_ground:
                c.blit(self.shadow(wd), (int(ent.cx - icx) - wd // 2, ent.rect.bottom - 2))
        # entities
        for a in self.after:
            sp = boss.sprite(glow=False)
            ghost = tinted(sp, (0, 235, 255, int(20 + 130 * a[3] / 16)))
            if a[2] < 0:
                ghost = pygame.transform.flip(ghost, True, False)
            c.blit(ghost, (int(a[0] - icx) - 20, int(a[1]) - 14))
        for s in self.soldiers:
            s.draw(c, icx, 0)
        if boss.alive:
            boss.draw(c, icx, 0)
        p.draw(c, icx, 0)
        p.draw_slash(c, icx, 0)
        self.fx.draw(c, icx, 0)
        # lighting for dungeon
        if L.biome == 1:
            self.draw_dungeon_light(c, icx)
        # sandevistan overlay
        self.draw_sande(c)
        c.blit(self.vignette, (0, 0))
        # screen shake vertical offset
        if icy:
            c.scroll(0, icy)
        self.draw_hud(c)
        if self.fade > 0:
            f = pygame.Surface((W, H))
            f.set_alpha(int(255 * self.fade))
            c.blit(f, (0, 0))
        if self.state == "clear":
            f = pygame.Surface((W, H))
            f.fill((255, 240, 190))
            f.set_alpha(int(clamp((self.clear_t - 20) / 55.0, 0, 1) * 255))
            c.blit(f, (0, 0))
        if self.paused:
            f = pygame.Surface((W, H), pygame.SRCALPHA)
            f.fill((0, 0, 20, 150))
            c.blit(f, (0, 0))
            self.put(c, "PAUSED", self.f_l, (255, 255, 255), W // 2, 90, "c")
            self.put(c, "Esc/P resume    R restart    T title    M sound %s" %
                     ("OFF" if self.muted else "ON"), self.f_s, (220, 230, 255), W // 2, 140, "c")
        if self.state == "dead":
            f = pygame.Surface((W, H), pygame.SRCALPHA)
            f.fill((60, 0, 0, int(clamp(self.dead_msg_t / 60.0, 0, 1) * 150)))
            c.blit(f, (0, 0))
            if self.dead_msg_t > 30:
                self.put(c, "YOU HAVE FALLEN", self.f_l, (230, 40, 50), W // 2, 100, "c")
                if self.dead_msg_t > 60:
                    self.put(c, "Press R or ENTER to retry the level", self.f_m, (240, 240, 240), W // 2, 148, "c")

    def draw_torch(self, c, sx, ty):
        pygame.draw.rect(c, (70, 52, 40), (sx - 1, ty, 3, 12))
        pygame.draw.rect(c, (110, 84, 60), (sx - 3, ty - 1, 7, 3))
        fl = 2 + int(2 * math.sin(self.t * 0.4 + sx))
        pygame.draw.rect(c, (255, 130, 30), (sx - 2, ty - 5 - fl, 5, 5 + fl))
        pygame.draw.rect(c, (255, 220, 90), (sx - 1, ty - 4 - fl // 2, 3, 3 + fl // 2))

    def draw_dungeon_light(self, c, icx):
        L, p = self.L, self.player
        dark = pygame.Surface((W, H), pygame.SRCALPHA)
        dark.fill((2, 2, 10, self.scenery.darkness))
        lights = [(tx - icx, ty - 6, 78) for tx, ty in L.torches if -90 < tx - icx < W + 90]
        lights.append((int(p.cx - icx), int(p.cy), 46))
        if self.portal is not None:
            lights.append((int(L.portal_x - icx), GY - 20, 70))
        for lx, ly, r in lights:
            fl = 1.0 + 0.08 * math.sin(self.t * 0.37 + lx)
            r2 = int(r * fl) // 2 * 2
            g = self.scenery.glow_alpha(r2)
            dark.blit(g, (lx - r2, ly - r2), special_flags=pygame.BLEND_RGBA_SUB)
        c.blit(dark, (0, 0))
        for tx, ty in L.torches:
            if -90 < tx - icx < W + 90:
                r = 60
                c.blit(self.scenery.glow_add(r, (120, 60, 14)), (tx - icx - r, ty - 6 - r),
                       special_flags=pygame.BLEND_RGB_ADD)

    def draw_lock(self, c, icx):
        r = self.L.lock.move(-icx, 0)
        for y in range(0, r.h, 6):
            if (y + self.t) % 12 < 8:
                c.fill((255, 60, 60), (r.x + 2, r.y + y, 8, 4))
        c.fill((255, 200, 200), (r.x + 5, r.y, 2, r.h))

    def draw_heart(self, c, x, y, s, col):
        pat = ["01100110", "11111111", "11111111", "01111110", "00111100", "00011000"]
        sz = 1 if s == 1 else 2
        for j, row in enumerate(pat):
            for i, ch in enumerate(row):
                if ch == "1":
                    shade_c = shade(col, 1.3) if (i < 3 and j < 2) else col
                    c.fill(shade_c, (x + i * sz, y + j * sz, sz, sz))

    def draw_portal(self, c, icx):
        px = int(self.L.portal_x - icx)
        py = GY - 22
        t = self.t * 0.08
        glow = self.scenery.glow_add(40, (200, 150, 30))
        c.blit(glow, (px - 40, py - 40), special_flags=pygame.BLEND_RGB_ADD)
        for i, (rx, ry, col) in enumerate(((13, 22, (255, 200, 60)), (10, 18, (255, 232, 130)),
                                           (6, 12, (255, 255, 235)))):
            pygame.draw.ellipse(c, col, (px - rx, py - ry, rx * 2, ry * 2), 2)
        for k in range(10):
            a = t * 2 + k * math.tau / 10
            c.fill((255, 250, 200), (px + int(math.cos(a) * 10), py + int(math.sin(a) * 18), 2, 2))

    def draw_sande(self, c):
        ts = self.ts
        boss = self.boss
        k = clamp((1.0 - ts) / (1.0 - TIME_SLOW), 0, 1)
        warn = boss.state == "warn"
        if k > 0.02:
            tint = pygame.Surface((W, H), pygame.SRCALPHA)
            tint.fill((0, 190, 255, int(70 * k)))
            c.blit(tint, (0, 0))
            for (x, sp, off, seed) in self.cols:
                head = (self.t * sp + off) % (H + 90) - 30
                for j in range(7):
                    y = int(head - j * 9)
                    if 0 <= y < H:
                        lvl = 0 if j == 0 else 1 if j < 3 else 2
                        g = self.glyphs[lvl][(seed + j + self.t // 6) % len(self.glyphs[lvl])]
                        c.blit(g, (x, y))
            c.blit(self.scan, (0, 0))
            # vignette bars
            bar = int(14 * k)
            c.fill((0, 20, 30), (0, 0, W, bar))
            c.fill((0, 20, 30), (0, H - bar, W, bar))
            if k > 0.5:
                blink = (self.t // 8) % 2 == 0
                col = (255, 80, 80) if blink else (255, 220, 220)
                self.put(c, "!! SANDEVISTAN ENGAGED !!", self.f_m, col, W // 2, 28, "c")
                self.put(c, "TEMPORAL DILATION  -75%", self.f_s, CYAN, W - 10, 52, "r")
                self.put(c, "TARGET LOCK: BLUE KNIGHT", self.f_s, CYAN, W - 10, 64, "r")
                self.put(c, "NEURAL LOAD %3d%%" % int(100 * boss.sande_t / 170), self.f_s, CYAN, W - 10, 76, "r")
        if warn:
            blink = (self.t // 5) % 2 == 0
            if blink:
                self.put(c, "WARNING // NEURAL-WARE SPOOLING", self.f_m, (255, 90, 90), W // 2, 30, "c")
            f = pygame.Surface((W, H), pygame.SRCALPHA)
            f.fill((0, 255, 255, 18 if blink else 8))
            c.blit(f, (0, 0))

    def draw_hud(self, c):
        p, L, boss = self.player, self.L, self.boss
        for i in range(p.maxhp):
            col = (236, 52, 84) if i < p.hp else (60, 36, 50)
            self.draw_heart(c, 8 + i * 18, 8, 2, col)
        # dash meter
        ready = 1.0 - clamp(p.dash_cd / DASH_CD, 0, 1)
        c.fill((20, 24, 40), (8, 26, 52, 5))
        c.fill(CYAN if ready >= 1 else (40, 100, 130), (9, 27, int(50 * ready), 3))
        self.put(c, "DASH", self.f_s, (170, 200, 220), 64, 25)
        self.put(c, "LEVEL %d  -  %s" % (L.n, L.name.upper()), self.f_s, (240, 240, 250), W - 8, 8, "r")
        self.put(c, "KILLS %d" % self.kills, self.f_s, (240, 200, 120), W - 8, 20, "r")
        if boss.alive and boss.state != "dormant":
            bw = 220
            x0 = (W - bw) // 2
            c.fill((10, 6, 12), (x0 - 2, H - 22, bw + 4, 10))
            c.fill((120, 14, 24), (x0, H - 20, bw, 6))
            c.fill((235, 60, 60), (x0, H - 20, int(bw * boss.hp / boss.maxhp), 6))
            self.put(c, "SANDEVISTAN BERSERKER MK.%s" % ROMAN[L.n - 1], self.f_s, (255, 230, 230), W // 2, H - 34, "c")
        if self.banner > 0 and self.state == "play":
            a = clamp(min(self.banner, 160 - self.banner) / 20.0, 0, 1)
            bar = pygame.Surface((W, 36), pygame.SRCALPHA)
            bar.fill((0, 0, 0, int(160 * a)))
            c.blit(bar, (0, 112))
            col = shade((255, 90, 90), a)
            self.put(c, "THE BERSERKER AWAKENS", self.f_m, col, W // 2, 118, "c")
            self.put(c, "Defeat him to open the portal", self.f_s, shade((230, 230, 240), a), W // 2, 136, "c")
        if L.n == 1 and self.level_time < 420 and self.state == "play":
            self.put(c, "Arrows/AD move   Up/Space jump (x2)   Shift dash   J/X slash", self.f_s,
                     (255, 255, 255), W // 2, 238, "c")
            self.put(c, "Jump into a wall to slide, jump again to wall-jump", self.f_s,
                     (220, 230, 255), W // 2, 250, "c")

    # ------------- title / win -------------
    def draw_title_scene(self, c):
        L = self.L
        self.scenery.draw_back(c, 0)
        biome = BIOMES[0]
        draw_block(c, Rect(0, GY, W, 70), 0, biome, True, 0)
        # hero vs boss
        t = self.t
        ks = sprite_surface(40, 32)
        draw_humanoid(ks, 14, 6, KNIGHT_PAL, 0, False, "rest")
        c.blit(pygame.transform.scale(ks, (80, 64)), (110, GY - 40 - 12 * 0 - 12))
        bs = sprite_surface(60, 48)
        draw_berserker(bs, 20, 14, t, False, "idle", 0, False)
        bs = pygame.transform.flip(bs, True, False)
        c.blit(pygame.transform.scale(bs, (120, 96)), (300, GY - 80))
        # cape flutter
        for i in range(6):
            x = 118 + 2 - i * 7
            y = GY - 36 + int(math.sin(t * 0.1 + i * 0.7) * (2 + i))
            pygame.draw.rect(c, (196, 28, 40), (x, y + 2 * i, 8, 5))
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 90))
        c.blit(veil, (0, 0))
        if self.state == "win":
            self.put(c, "THE REALM IS SAVED", self.f_l, GOLD, W // 2, 40, "c")
            self.put(c, "All 10 Sandevistan Berserkers have fallen.", self.f_m, (240, 240, 250), W // 2, 92, "c")
            self.put(c, "Total kills: %d" % self.kills, self.f_m, (240, 200, 120), W // 2, 118, "c")
            if (t // 30) % 2 == 0:
                self.put(c, "Press ENTER", self.f_m, (255, 255, 255), W // 2, 160, "c")
            return
        self.put(c, "BLUE KNIGHT", self.f_l, (90, 150, 255), W // 2, 14, "c")
        self.put(c, "vs. RED LEGION", self.f_l, (230, 60, 60), W // 2, 50, "c")
        flick = (255, 255, 255) if (t // 4) % 9 else CYAN
        self.put(c, "- SANDEVISTAN EDITION -", self.f_m, flick if (t // 4) % 9 == 0 else CYAN, W // 2, 90, "c")
        if (t // 30) % 2 == 0:
            self.put(c, "Press ENTER to begin", self.f_m, (255, 255, 255), W // 2, 128, "c")
        self.put(c, "Move: Arrows/AD   Jump: Up/Space (double, wall)   Dash: Shift   Slash: J/X",
                 self.f_s, (230, 230, 240), W // 2, 240, "c")
        self.put(c, "Press 1-9 / 0 on this screen to start from a specific level", self.f_s,
                 (200, 210, 230), W // 2, 252, "c")


# --------------------------------------------------------------------------
# main loop
# --------------------------------------------------------------------------
def run():
    try:
        pygame.mixer.pre_init(22050, -16, 1, 512)
    except Exception:
        pass
    pygame.init()
    pygame.display.set_caption("Blue Knight vs. Red Legion: Sandevistan Edition")
    try:
        screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
    except pygame.error:
        screen = pygame.display.set_mode((W * 2, H * 2))
    clock = pygame.time.Clock()
    game = Game()
    try:
        if pygame.mixer.get_init():
            game.sounds = build_sounds()
    except Exception:
        game.sounds = {}      # no audio device: play silently
    inp = Inp()
    scaled = screen.get_size() != (W, H)
    running = True
    while running:
        inp.pressed = set()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                for a, keys in KEYMAP.items():
                    if ev.key in keys:
                        inp.pressed.add(a)
                if ev.key == pygame.K_RETURN or ev.key == pygame.K_KP_ENTER:
                    inp.pressed.add("start")
                elif ev.key == pygame.K_r:
                    inp.pressed.add("restart")
                elif ev.key == pygame.K_p:
                    inp.pressed.add("pause")
                elif ev.key == pygame.K_m:
                    game.muted = not game.muted
                elif ev.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                elif ev.key == pygame.K_ESCAPE:
                    if game.state in ("title",):
                        running = False
                    elif game.state == "win":
                        game.start_level(1, to_title=True)
                    else:
                        inp.pressed.add("pause")      # Esc pauses; it never quits mid-game
                elif ev.key == pygame.K_t:
                    inp.pressed.add("title")
                elif pygame.K_0 <= ev.key <= pygame.K_9:
                    d = ev.key - pygame.K_0
                    inp.pressed.add("lv%d" % (10 if d == 0 else d))
        keys = pygame.key.get_pressed()
        inp.held = {a for a, ks in KEYMAP.items() if any(keys[k] for k in ks)}
        game.update(inp)
        c = game.draw()
        if scaled:
            pygame.transform.scale(c, screen.get_size(), screen)
        else:
            screen.blit(c, (0, 0))
        pygame.display.flip()
        clock.tick(FPS)
    pygame.quit()


def main():
    """Run the game; if anything unexpected happens, save the traceback to crash_log.txt."""
    try:
        run()
    except Exception:
        import os
        import traceback
        tb = traceback.format_exc()
        try:
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crash_log.txt")
            with open(path, "w") as f:
                f.write(tb)
            print("Game crashed - details saved to", path)
        except OSError:
            pass
        print(tb)
        pygame.quit()
        raise


if __name__ == "__main__":
    main()
