"""
ASTEROID RUSH  -  a neon space shooter built with pygame-ce

Install:  pip install pygame-ce
Run:      python asteroid_rush.py

Controls
  A / D or Left / Right ... rotate
  W or Up ................. thrust
  SPACE ................... shoot (hold to keep firing)
  P ....................... pause
  ESC ..................... quit
Powerups (shoot asteroids to get drops)
  R = rapid fire   T = triple shot   S = shield
"""
import math
import os
import random
import sys

import pygame

W, H = 960, 640
FPS = 60
VERSION = "1.1"
# Next to the .exe when packaged (PyInstaller unpacks the script into a temporary
# folder that's wiped on exit), otherwise next to this file.
_HERE = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
HS_FILE = os.path.join(_HERE, "asteroid_rush_highscore.txt")

BG = (8, 8, 20)
CYAN = (80, 240, 255)
PINK = (255, 80, 180)
YELLOW = (255, 230, 90)
GREEN = (110, 255, 140)
WHITE = (235, 235, 255)
ORANGE = (255, 150, 60)

V2 = pygame.Vector2


def wrap(pos, margin=0):
    pos.x = (pos.x + margin) % (W + 2 * margin) - margin
    pos.y = (pos.y + margin) % (H + 2 * margin) - margin


def load_hs():
    try:
        with open(HS_FILE) as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return 0


def save_hs(v):
    try:
        with open(HS_FILE, "w") as f:
            f.write(str(v))
    except OSError:
        pass


class Particle:
    def __init__(self, pos, vel, color, life, size=3):
        self.pos, self.vel, self.color = V2(pos), V2(vel), color
        self.life = self.max_life = life
        self.size = size

    def update(self, dt):
        self.pos += self.vel * dt
        self.vel *= 0.98 ** (dt * 60)
        self.life -= dt

    def draw(self, s):
        t = max(self.life / self.max_life, 0)
        c = tuple(int(v * t) for v in self.color)
        r = max(1, int(self.size * t))
        pygame.draw.circle(s, c, self.pos, r)


class Bullet:
    def __init__(self, pos, vel):
        self.pos, self.vel = V2(pos), V2(vel)
        self.life = 1.1
        self.radius = 3

    def update(self, dt):
        self.pos += self.vel * dt
        wrap(self.pos)
        self.life -= dt

    def draw(self, s):
        tail = self.pos - self.vel.normalize() * 10
        pygame.draw.line(s, YELLOW, tail, self.pos, 3)


class Asteroid:
    RADII = {3: 46, 2: 28, 1: 15}
    SCORE = {3: 20, 2: 50, 1: 100}

    def __init__(self, pos, size, vel=None):
        self.pos = V2(pos)
        self.size = size
        self.radius = self.RADII[size]
        speed = random.uniform(40, 90) * (1 + (3 - size) * 0.45)
        self.vel = V2(vel) if vel is not None else V2(speed, 0).rotate(random.uniform(0, 360))
        self.angle = random.uniform(0, 360)
        self.spin = random.uniform(-60, 60)
        n = random.randint(9, 13)
        self.shape = [
            V2(self.radius * random.uniform(0.72, 1.1), 0).rotate(360 / n * i) for i in range(n)
        ]
        self.color = random.choice([CYAN, PINK, GREEN, ORANGE])

    def update(self, dt):
        self.pos += self.vel * dt
        self.angle += self.spin * dt
        wrap(self.pos, self.radius)

    def draw(self, s):
        pts = [self.pos + p.rotate(self.angle) for p in self.shape]
        pygame.draw.polygon(s, self.color, pts, 2)


class Powerup:
    INFO = {"R": ("RAPID", YELLOW), "T": ("TRIPLE", PINK), "S": ("SHIELD", CYAN)}

    def __init__(self, pos, kind):
        self.pos, self.kind = V2(pos), kind
        self.vel = V2(random.uniform(15, 35), 0).rotate(random.uniform(0, 360))
        self.life = 9.0
        self.radius = 14
        self.t = 0.0

    def update(self, dt):
        self.pos += self.vel * dt
        wrap(self.pos)
        self.life -= dt
        self.t += dt

    def draw(self, s, font):
        if self.life < 3 and int(self.life * 6) % 2:
            return
        color = self.INFO[self.kind][1]
        r = self.radius + math.sin(self.t * 6) * 2
        pygame.draw.circle(s, color, self.pos, r, 2)
        img = font.render(self.kind, True, color)
        s.blit(img, img.get_rect(center=self.pos))


class Player:
    def __init__(self):
        self.reset()

    def reset(self):
        self.pos = V2(W / 2, H / 2)
        self.vel = V2()
        self.angle = 0.0
        self.radius = 12
        self.cooldown = 0.0
        self.invuln = 2.0
        self.rapid = self.triple = self.shield = 0.0

    @property
    def dir(self):
        return V2(0, -1).rotate(self.angle)

    def update(self, dt, inp, game):
        turn = (inp["right"] - inp["left"]) * 230
        self.angle += turn * dt
        if inp["thrust"]:
            self.vel += self.dir * 420 * dt
            if random.random() < 0.8:
                game.particles.append(
                    Particle(self.pos - self.dir * 12, -self.dir * random.uniform(80, 180)
                             + V2(random.uniform(-30, 30), random.uniform(-30, 30)),
                             random.choice([ORANGE, YELLOW]), 0.35, 3))
        self.vel *= 0.985 ** (dt * 60)
        if self.vel.length() > 380:
            self.vel.scale_to_length(380)
        self.pos += self.vel * dt
        wrap(self.pos, 10)

        self.cooldown -= dt
        self.invuln = max(0, self.invuln - dt)
        self.rapid = max(0, self.rapid - dt)
        self.triple = max(0, self.triple - dt)
        self.shield = max(0, self.shield - dt)

        if inp["shoot"] and self.cooldown <= 0:
            self.cooldown = 0.10 if self.rapid else 0.26
            angles = [-12, 0, 12] if self.triple else [0]
            for a in angles:
                d = self.dir.rotate(a)
                game.bullets.append(Bullet(self.pos + d * 16, d * 620 + self.vel * 0.4))
            game.shake = max(game.shake, 1.5)

    def draw(self, s):
        if self.invuln > 0 and int(self.invuln * 10) % 2:
            return
        d = self.dir
        nose = self.pos + d * 18
        left = self.pos + d.rotate(140) * 15
        right = self.pos + d.rotate(-140) * 15
        back = self.pos - d * 6
        pygame.draw.polygon(s, CYAN, [nose, left, back, right], 2)
        if self.shield > 0:
            pulse = 4 * math.sin(pygame.time.get_ticks() / 90)
            pygame.draw.circle(s, CYAN, self.pos, 24 + pulse, 1)


class Game:
    MENU, PLAY, OVER = range(3)

    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Asteroid Rush")
        self.screen = pygame.display.set_mode((W, H))
        self.canvas = pygame.Surface((W, H))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 28)
        self.small = pygame.font.Font(None, 22)
        self.big = pygame.font.Font(None, 96)
        self.mid = pygame.font.Font(None, 44)
        self.stars = [[random.uniform(0, W), random.uniform(0, H), random.choice([1, 1, 2, 3])]
                      for _ in range(110)]
        self.high = load_hs()
        self.state = Game.MENU
        self.paused = False
        self.shake = 0.0
        self.t = 0.0
        self.particles, self.bullets, self.rocks, self.powerups = [], [], [], []
        self.player = Player()
        self.attract()

    # ---------- setup ----------
    def attract(self):
        self.rocks = [Asteroid(self.edge_pos(), random.choice([3, 2])) for _ in range(7)]

    def new_game(self):
        self.state = Game.PLAY
        self.score = 0
        self.lives = 3
        self.wave = 0
        self.wave_timer = 0.8
        self.banner = 0.0
        self.particles, self.bullets, self.rocks, self.powerups = [], [], [], []
        self.player = Player()

    def edge_pos(self, avoid=None):
        for _ in range(30):
            if random.random() < 0.5:
                p = V2(random.choice([0, W]), random.uniform(0, H))
            else:
                p = V2(random.uniform(0, W), random.choice([0, H]))
            if avoid is None or p.distance_to(avoid) > 220:
                return p
        return p

    def start_wave(self):
        self.wave += 1
        self.banner = 2.0
        for _ in range(min(3 + self.wave, 12)):
            self.rocks.append(Asteroid(self.edge_pos(self.player.pos), 3))

    # ---------- effects ----------
    def burst(self, pos, color, n=18, speed=220, life=0.7):
        for _ in range(n):
            v = V2(random.uniform(40, speed), 0).rotate(random.uniform(0, 360))
            self.particles.append(Particle(pos, v, color, random.uniform(0.3, life), random.randint(2, 4)))

    def add_score(self, n):
        self.score += n
        if self.score > self.high:
            self.high = self.score

    # ---------- input ----------
    def read_input(self):
        k = pygame.key.get_pressed()
        return {
            "left": k[pygame.K_a] or k[pygame.K_LEFT],
            "right": k[pygame.K_d] or k[pygame.K_RIGHT],
            "thrust": k[pygame.K_w] or k[pygame.K_UP],
            "shoot": k[pygame.K_SPACE],
        }

    # ---------- update ----------
    def break_rock(self, rock):
        self.burst(rock.pos, rock.color, 10 + rock.size * 6)
        self.add_score(Asteroid.SCORE[rock.size])
        self.shake = max(self.shake, 3 + rock.size * 2)
        if rock.size > 1:
            for _ in range(2):
                v = rock.vel.rotate(random.uniform(-60, 60)) * random.uniform(1.1, 1.5)
                self.rocks.append(Asteroid(rock.pos, rock.size - 1, v))
        if random.random() < 0.13:
            self.powerups.append(Powerup(rock.pos, random.choice("RTS")))

    def kill_player(self):
        p = self.player
        self.burst(p.pos, CYAN, 40, 320, 1.0)
        self.burst(p.pos, WHITE, 15, 200, 0.6)
        self.shake = 14
        self.lives -= 1
        if self.lives <= 0:
            self.state = Game.OVER
            save_hs(self.high)
        else:
            p.reset()

    def update(self, dt, inp=None):
        self.t += dt
        for st in self.stars:
            st[0] = (st[0] - st[2] * 6 * dt) % W
        self.shake = max(0, self.shake - 30 * dt)

        for o in self.particles:
            o.update(dt)
        self.particles = [o for o in self.particles if o.life > 0]

        if self.state == Game.MENU or self.state == Game.OVER:
            for r in self.rocks:
                r.update(dt)
            return

        inp = inp or self.read_input()
        p = self.player
        p.update(dt, inp, self)

        for b in self.bullets:
            b.update(dt)
        self.bullets = [b for b in self.bullets if b.life > 0]
        for r in self.rocks:
            r.update(dt)
        for u in self.powerups:
            u.update(dt)
        self.powerups = [u for u in self.powerups if u.life > 0]

        # bullets vs rocks
        for b in self.bullets:
            for r in self.rocks:
                if b.pos.distance_to(r.pos) < r.radius + b.radius:
                    b.life = 0
                    r.radius = -1
                    self.break_rock(r)
                    break
        self.rocks = [r for r in self.rocks if r.radius > 0]

        # player vs rocks
        if p.invuln <= 0:
            for r in self.rocks:
                if p.pos.distance_to(r.pos) < r.radius + p.radius - 2:
                    if p.shield > 0:
                        p.shield = 0
                        p.invuln = 1.0
                        self.burst(p.pos, CYAN, 25)
                        self.rocks.remove(r)
                        self.break_rock(r)
                    else:
                        self.kill_player()
                    break

        # powerups
        for u in self.powerups[:]:
            if p.pos.distance_to(u.pos) < u.radius + p.radius + 4:
                self.powerups.remove(u)
                self.burst(u.pos, Powerup.INFO[u.kind][1], 14)
                if u.kind == "R":
                    p.rapid = 10
                elif u.kind == "T":
                    p.triple = 10
                else:
                    p.shield = 12
                self.add_score(25)

        # waves
        if not self.rocks:
            self.wave_timer -= dt
            if self.wave_timer <= 0:
                self.start_wave()
                self.wave_timer = 1.5
        self.banner = max(0, self.banner - dt)

    # ---------- draw ----------
    def text(self, surf, font, msg, color, center=None, topleft=None, topright=None):
        img = font.render(msg, True, color)
        r = img.get_rect()
        if center:
            r.center = center
        if topleft:
            r.topleft = topleft
        if topright:
            r.topright = topright
        surf.blit(img, r)

    def draw(self):
        s = self.canvas
        s.fill(BG)
        for x, y, z in self.stars:
            c = 50 + z * 40
            pygame.draw.circle(s, (c, c, c + 20), (x, y), z / 2 + 0.5)

        for r in self.rocks:
            r.draw(s)
        for u in self.powerups:
            u.draw(s, self.small)
        for b in self.bullets:
            b.draw(s)
        if self.state == Game.PLAY:
            self.player.draw(s)
        for o in self.particles:
            o.draw(s)

        if self.state == Game.MENU:
            pulse = 1 + 0.03 * math.sin(self.t * 3)
            title = self.big.render("ASTEROID RUSH", True, CYAN)
            title = pygame.transform.rotozoom(title, 0, pulse)
            s.blit(title, title.get_rect(center=(W / 2, 200)))
            self.text(s, self.mid, "Press ENTER or SPACE to start", WHITE, center=(W / 2, 320))
            lines = ["A/D or arrows - rotate     W/Up - thrust     SPACE - shoot",
                     "R = rapid fire    T = triple shot    S = shield",
                     "P - pause     ESC - quit"]
            for i, ln in enumerate(lines):
                self.text(s, self.font, ln, (150, 150, 190), center=(W / 2, 410 + i * 30))
            self.text(s, self.font, f"HIGH SCORE  {self.high}", YELLOW, center=(W / 2, 540))
        else:
            self.text(s, self.mid, f"{self.score}", WHITE, topleft=(20, 14))
            self.text(s, self.small, f"HI {self.high}", YELLOW, topleft=(22, 52))
            self.text(s, self.font, f"WAVE {self.wave}", PINK, topright=(W - 20, 16))
            for i in range(self.lives):
                x = W - 30 - i * 26
                pygame.draw.polygon(s, CYAN, [(x, 52), (x - 8, 70), (x, 65), (x + 8, 70)], 2)
            p = self.player
            y = H - 28
            for label, t, col in (("RAPID", p.rapid, YELLOW), ("TRIPLE", p.triple, PINK), ("SHIELD", p.shield, CYAN)):
                if t > 0:
                    self.text(s, self.small, label, col, topleft=(20, y))
                    pygame.draw.rect(s, col, (90, y + 4, int(t * 10), 8))
                    y -= 22
            if self.state == Game.PLAY and self.banner > 0:
                a = min(1, self.banner)
                col = tuple(int(c * a) for c in WHITE)
                self.text(s, self.big, f"WAVE {self.wave}", col, center=(W / 2, H / 2 - 120))
            if self.state == Game.OVER:
                self.text(s, self.big, "GAME OVER", PINK, center=(W / 2, 230))
                self.text(s, self.mid, f"Score {self.score}", WHITE, center=(W / 2, 320))
                if self.score >= self.high and self.score > 0:
                    self.text(s, self.font, "NEW HIGH SCORE!", YELLOW, center=(W / 2, 365))
                self.text(s, self.font, "ENTER - play again     ESC - quit", (170, 170, 210), center=(W / 2, 430))
            if self.paused:
                self.text(s, self.big, "PAUSED", YELLOW, center=(W / 2, H / 2))

        ox = oy = 0
        if self.shake > 0:
            ox = random.uniform(-self.shake, self.shake)
            oy = random.uniform(-self.shake, self.shake)
        self.screen.fill(BG)
        self.screen.blit(s, (ox, oy))
        pygame.display.flip()

    # ---------- main loop ----------
    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000, 0.05)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    return
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_ESCAPE:
                        save_hs(self.high)
                        return
                    if e.key == pygame.K_p and self.state == Game.PLAY:
                        self.paused = not self.paused
                    if e.key in (pygame.K_RETURN, pygame.K_SPACE) and self.state in (Game.MENU, Game.OVER):
                        self.new_game()
            if not self.paused:
                self.update(dt)
            self.draw()


if __name__ == "__main__":
    Game().run()
    pygame.quit()
    sys.exit()
