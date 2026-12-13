import pygame
import sys
import random
import math

# Initialize Pygame
pygame.init()
pygame.font.init()

# Display Configuration
SCREEN_WIDTH = 960
SCREEN_HEIGHT = 540
FPS = 60

# Palette Constants
COLOR_BG_COURTYARD = (28, 32, 42)
COLOR_BG_DUNGEON   = (18, 14, 24)
COLOR_BG_THRONE    = (35, 10, 20)

COLOR_STONE_DARK   = (45, 48, 58)
COLOR_STONE_MID    = (75, 80, 95)
COLOR_STONE_LIGHT  = (110, 115, 135)

COLOR_KNIGHT_BLUE  = (30, 110, 230)
COLOR_KNIGHT_STEEL = (170, 185, 210)
COLOR_KNIGHT_VISOR = (255, 215, 0)
COLOR_CAPE_RED     = (180, 30, 40)

COLOR_RED_FOOT     = (200, 40, 40)
COLOR_RED_BERSERKER= (140, 15, 30)
COLOR_SANDEVISTAN  = (0, 245, 255)
COLOR_GOLD         = (255, 215, 0)

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Blue Knight vs Red Legion: Sandevistan Edition")
clock = pygame.time.Clock()

font_small = pygame.font.SysFont("Consolas", 16, bold=True)
font_large = pygame.font.SysFont("Consolas", 36, bold=True)

# ---------------------------------------------------------
# PARTICLE & VISUAL EFFECTS SYSTEM
# ---------------------------------------------------------
class Particle:
    def __init__(self, x, y, vx, vy, color, lifetime, radius=3):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.lifetime = lifetime
        self.max_life = lifetime
        self.radius = radius

    def update(self, time_scale):
        self.x += self.vx * time_scale
        self.y += self.vy * time_scale
        self.lifetime -= 1

    def draw(self, surface, camera):
        if self.lifetime > 0:
            alpha = int(255 * (self.lifetime / self.max_life))
            cam_x = int(self.x + camera.camera.x)
            cam_y = int(self.y + camera.camera.y)
            
            p_surf = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
            r, g, b = self.color[:3]
            pygame.draw.circle(p_surf, (r, g, b, alpha), (self.radius, self.radius), self.radius)
            surface.blit(p_surf, (cam_x - self.radius, cam_y - self.radius))


# ---------------------------------------------------------
# CAMERA SYSTEM
# ---------------------------------------------------------
class Camera:
    def __init__(self, width, height):
        self.camera = pygame.Rect(0, 0, width, height)
        self.width = width
        self.height = height

    def apply(self, entity):
        return entity.rect.move(self.camera.topleft)

    def apply_rect(self, rect):
        return rect.move(self.camera.topleft)

    def update(self, target):
        x = -target.rect.centerx + int(SCREEN_WIDTH / 2)
        y = -target.rect.centery + int(SCREEN_HEIGHT / 2)
        x = min(0, max(-(self.width - SCREEN_WIDTH), x))
        y = min(0, max(-(self.height - SCREEN_HEIGHT), y))
        self.camera = pygame.Rect(x, y, self.width, self.height)


# ---------------------------------------------------------
# PLAYER: BLUE KNIGHT
# ---------------------------------------------------------
class BlueKnight(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.rect = pygame.Rect(x, y, 36, 52)
        self.vx = 0
        self.vy = 0
        self.speed = 5.5
        self.jump_power = -11.5
        self.gravity = 0.55
        self.on_ground = False
        self.facing = 1

        self.max_hp = 100
        self.hp = 100
        self.is_attacking = False
        self.attack_timer = 0
        self.attack_cooldown = 0
        self.attack_box = pygame.Rect(0, 0, 0, 0)
        
        self.is_dashing = False
        self.dash_timer = 0
        self.dash_cooldown = 0

    def handle_input(self, time_scale):
        keys = pygame.key.get_pressed()
        if self.dash_timer <= 0:
            self.vx = 0
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:
                self.vx = -self.speed
                self.facing = -1
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                self.vx = self.speed
                self.facing = 1

            if (keys[pygame.K_w] or keys[pygame.K_SPACE]) and self.on_ground:
                self.vy = self.jump_power
                self.on_ground = False

            if keys[pygame.K_LSHIFT] and self.dash_cooldown <= 0:
                self.is_dashing = True
                self.dash_timer = 10
                self.dash_cooldown = 35

            if (keys[pygame.K_j] or keys[pygame.K_z]) and self.attack_cooldown <= 0:
                self.is_attacking = True
                self.attack_timer = 14
                self.attack_cooldown = 22

    def update(self, platforms, particles):
        if self.dash_timer > 0:
            self.vx = self.facing * 13
            self.dash_timer -= 1
            # Dash particles
            particles.append(Particle(self.rect.centerx, self.rect.bottom - 6, random.uniform(-1, 1), random.uniform(-1, 0), COLOR_KNIGHT_STEEL, 12, 4))
        else:
            self.is_dashing = False

        if self.dash_cooldown > 0:
            self.dash_cooldown -= 1
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
        if self.attack_timer > 0:
            self.attack_timer -= 1
            if self.attack_timer == 0:
                self.is_attacking = False

        self.vy += self.gravity
        if self.vy > 13: self.vy = 13

        # Collisions
        self.rect.x += int(self.vx)
        for plat in platforms:
            if self.rect.colliderect(plat.rect):
                if self.vx > 0: self.rect.right = plat.rect.left
                elif self.vx < 0: self.rect.left = plat.rect.right

        self.rect.y += int(self.vy)
        self.on_ground = False
        for plat in platforms:
            if self.rect.colliderect(plat.rect):
                if self.vy > 0:
                    self.rect.bottom = plat.rect.top
                    self.vy = 0
                    self.on_ground = True
                elif self.vy < 0:
                    self.rect.top = plat.rect.bottom
                    self.vy = 0

        # Sword attack bounding box
        if self.is_attacking:
            atk_w = 42
            atk_x = self.rect.right if self.facing == 1 else self.rect.left - atk_w
            self.attack_box = pygame.Rect(atk_x, self.rect.y + 6, atk_w, 36)
        else:
            self.attack_box = pygame.Rect(0, 0, 0, 0)

    def draw(self, surface, camera):
        pos = camera.apply(self)

        # Draw Flowing Cape
        cape_x = pos.left if self.facing == 1 else pos.right
        cape_pts = [
            (cape_x, pos.top + 10),
            (cape_x - (16 * self.facing), pos.top + 28),
            (cape_x - (10 * self.facing), pos.bottom - 4)
        ]
        pygame.draw.polygon(surface, COLOR_CAPE_RED, cape_pts)

        # Body Armor
        pygame.draw.rect(surface, COLOR_KNIGHT_BLUE, pos, border_radius=5)
        # Shoulder Guards & Steel Trims
        pygame.draw.rect(surface, COLOR_KNIGHT_STEEL, (pos.x + 4, pos.y + 12, 28, 22), border_radius=3)
        # Helmet & Visor
        pygame.draw.rect(surface, COLOR_KNIGHT_STEEL, (pos.x + 6, pos.y + 2, 24, 14), border_radius=4)
        visor_x = pos.x + (18 if self.facing == 1 else 6)
        pygame.draw.rect(surface, COLOR_KNIGHT_VISOR, (visor_x, pos.y + 6, 10, 4))

        # Animated Sword Slash Arc
        if self.is_attacking:
            atk_pos = camera.apply_rect(self.attack_box)
            arc_surf = pygame.Surface((atk_pos.width, atk_pos.height), pygame.SRCALPHA)
            pygame.draw.ellipse(arc_surf, (220, 240, 255, 200), (0, 0, atk_pos.width, atk_pos.height))
            surface.blit(arc_surf, atk_pos.topleft)

        # Health bar
        bar_w = 36
        fill_w = int((self.hp / self.max_hp) * bar_w)
        pygame.draw.rect(surface, (40, 40, 40), (pos.x, pos.y - 12, bar_w, 5))
        pygame.draw.rect(surface, (0, 220, 100), (pos.x, pos.y - 12, max(0, fill_w), 5))


# ---------------------------------------------------------
# RED FOOT SOLDIER
# ---------------------------------------------------------
class RedFootSoldier(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.rect = pygame.Rect(x, y, 32, 48)
        self.hp = 35
        self.max_hp = 35
        self.vx = 2
        self.vy = 0
        self.start_x = x
        self.patrol_dist = 140

    def update(self, platforms, time_scale):
        self.rect.x += int(self.vx * time_scale)
        if abs(self.rect.x - self.start_x) > self.patrol_dist:
            self.vx *= -1

        self.vy += 0.5
        self.rect.y += int(self.vy)
        for plat in platforms:
            if self.rect.colliderect(plat.rect):
                if self.vy > 0:
                    self.rect.bottom = plat.rect.top
                    self.vy = 0

    def draw(self, surface, camera):
        pos = camera.apply(self)
        pygame.draw.rect(surface, COLOR_RED_FOOT, pos, border_radius=4)
        # Helmet & Tunic detail
        pygame.draw.rect(surface, (100, 20, 20), (pos.x + 4, pos.y + 14, 24, 20))
        pygame.draw.rect(surface, COLOR_KNIGHT_STEEL, (pos.x + 6, pos.y + 3, 20, 12), border_radius=3)

        # Health Bar
        fill_w = int((self.hp / self.max_hp) * 32)
        pygame.draw.rect(surface, (40, 40, 40), (pos.x, pos.y - 10, 32, 4))
        pygame.draw.rect(surface, (230, 30, 30), (pos.x, pos.y - 10, max(0, fill_w), 4))


# ---------------------------------------------------------
# SANDEVISTAN BERSERKER (1 PER LEVEL BOSS)
# ---------------------------------------------------------
class SandevistanBerserker(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.rect = pygame.Rect(x, y, 44, 60)
        self.hp = 140
        self.max_hp = 140
        self.vx = 0
        self.vy = 0
        self.facing = -1

        self.sandevistan_active = False
        self.sandy_timer = 0
        self.sandy_cooldown = 160
        self.afterimages = []

        self.is_attacking = False
        self.attack_cooldown = 0
        self.attack_box = pygame.Rect(0, 0, 0, 0)

    def update(self, player, platforms, set_time_scale, particles):
        dist = player.rect.centerx - self.rect.centerx
        self.facing = 1 if dist > 0 else -1

        # Activate Sandevistan in combat range
        if abs(dist) < 320 and self.sandy_cooldown <= 0 and not self.sandevistan_active:
            self.sandevistan_active = True
            self.sandy_timer = 140
            self.sandy_cooldown = 320

        if self.sandevistan_active:
            set_time_scale(0.25)
            self.sandy_timer -= 1
            
            # Save trail positions for Sandevistan ghosting effect
            if len(self.afterimages) > 8:
                self.afterimages.pop(0)
            self.afterimages.append((self.rect.copy(), self.facing))
            
            # Sandevistan cyan spark particles
            particles.append(Particle(self.rect.centerx + random.randint(-15, 15), self.rect.centery + random.randint(-20, 20), random.uniform(-2, 2), random.uniform(-2, 2), COLOR_SANDEVISTAN, 15, 3))

            self.vx = self.facing * 7.5
            if self.sandy_timer <= 0:
                self.sandevistan_active = False
                set_time_scale(1.0)
        else:
            self.sandy_cooldown -= 1
            if abs(dist) < 240:
                self.vx = self.facing * 2.8
            else:
                self.vx = 0

        # Attack logic
        if abs(dist) < 50 and self.attack_cooldown <= 0:
            self.is_attacking = True
            self.attack_cooldown = 40
            atk_x = self.rect.right if self.facing == 1 else self.rect.left - 46
            self.attack_box = pygame.Rect(atk_x, self.rect.y + 8, 46, 40)

        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
            if self.attack_cooldown < 24:
                self.is_attacking = False
                self.attack_box = pygame.Rect(0, 0, 0, 0)

        # Movement physics
        self.rect.x += int(self.vx)
        self.vy += 0.55
        self.rect.y += int(self.vy)
        for plat in platforms:
            if self.rect.colliderect(plat.rect):
                if self.vy > 0:
                    self.rect.bottom = plat.rect.top
                    self.vy = 0

    def draw(self, surface, camera):
        # Draw Sandevistan Afterimage Ghost Trails
        if self.sandevistan_active:
            for idx, (img_rect, ghost_facing) in enumerate(self.afterimages):
                ghost_pos = camera.apply_rect(img_rect)
                ghost_surf = pygame.Surface((44, 60), pygame.SRCALPHA)
                alpha = int(30 + (idx * 25))
                pygame.draw.rect(ghost_surf, (0, 245, 255, alpha), (0, 0, 44, 60), border_radius=6)
                surface.blit(ghost_surf, ghost_pos)

        # Main Boss Sprite
        pos = camera.apply(self)
        body_color = (255, 90, 0) if self.sandevistan_active else COLOR_RED_BERSERKER
        pygame.draw.rect(surface, body_color, pos, border_radius=6)
        
        # Cybernetic Cyberpunk Spine/Implant Glow
        spine_x = pos.left + 4 if self.facing == 1 else pos.right - 8
        pygame.draw.rect(surface, COLOR_SANDEVISTAN, (spine_x, pos.top + 8, 4, 40))

        # Demon Horned Helmet & Glowing Visor
        pygame.draw.rect(surface, (60, 10, 10), (pos.x + 6, pos.y + 4, 32, 16), border_radius=4)
        eye_x = pos.x + (28 if self.facing == 1 else 6)
        pygame.draw.rect(surface, COLOR_SANDEVISTAN if self.sandevistan_active else (255, 215, 0), (eye_x, pos.y + 10, 10, 4))

        # Heavy Swing Visual
        if self.is_attacking:
            atk_pos = camera.apply_rect(self.attack_box)
            pygame.draw.rect(surface, (255, 40, 0), atk_pos, border_radius=4)

        # Boss HP Bar
        fill_w = int((self.hp / self.max_hp) * 44)
        pygame.draw.rect(surface, (40, 40, 40), (pos.x, pos.y - 12, 44, 6))
        pygame.draw.rect(surface, (255, 30, 30), (pos.x, pos.y - 12, max(0, fill_w), 6))


# ---------------------------------------------------------
# ENVIRONMENT & TILES
# ---------------------------------------------------------
class Platform(pygame.sprite.Sprite):
    def __init__(self, x, y, width, height):
        super().__init__()
        self.rect = pygame.Rect(x, y, width, height)

    def draw(self, surface, camera):
        pos = camera.apply_rect(self.rect)
        pygame.draw.rect(surface, COLOR_STONE_MID, pos, border_radius=3)
        pygame.draw.rect(surface, COLOR_STONE_LIGHT, pos, width=2, border_radius=3)
        
        # Brick texture pattern
        for bx in range(pos.left, pos.right, 32):
            pygame.draw.line(surface, COLOR_STONE_DARK, (bx, pos.top), (bx, pos.bottom), 1)

class SpikeTrap(pygame.sprite.Sprite):
    def __init__(self, x, y, width):
        super().__init__()
        self.rect = pygame.Rect(x, y, width, 18)

    def draw(self, surface, camera):
        pos = camera.apply_rect(self.rect)
        for i in range(0, self.rect.width, 16):
            tri = [(pos.x + i, pos.bottom), (pos.x + i + 8, pos.top), (pos.x + i + 16, pos.bottom)]
            pygame.draw.polygon(surface, (160, 165, 175), tri)
            pygame.draw.polygon(surface, (180, 20, 20), [(pos.x + i + 6, pos.top + 6), (pos.x + i + 8, pos.top), (pos.x + i + 10, pos.top + 6)])

class LevelExit(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.rect = pygame.Rect(x, y, 44, 70)
        self.anim_frame = 0

    def draw(self, surface, camera):
        self.anim_frame += 0.1
        pos = camera.apply_rect(self.rect)
        pygame.draw.rect(surface, COLOR_GOLD, pos, border_radius=8)
        
        # Inner swirling portal effect
        inner_w = int(24 + math.sin(self.anim_frame) * 4)
        inner_rect = pygame.Rect(pos.centerx - inner_w // 2, pos.top + 8, inner_w, 54)
        pygame.draw.rect(surface, (255, 255, 240), inner_rect, border_radius=6)


# ---------------------------------------------------------
# PROCEDURAL LEVEL GENERATOR (10 LEVELS)
# ---------------------------------------------------------
def build_level(level_num):
    width = 2400 + (level_num * 320)
    height = 600

    platforms = []
    spikes = []
    foot_soldiers = []

    # Ground & Bounds
    platforms.append(Platform(0, height - 40, width, 40))
    platforms.append(Platform(0, 0, 40, height))
    platforms.append(Platform(width - 40, 0, 40, height))

    curr_x = 220
    while curr_x < width - 450:
        plat_w = random.randint(140, 260)
        plat_y = random.randint(height - 230, height - 100)
        platforms.append(Platform(curr_x, plat_y, plat_w, 22))

        if random.random() < 0.65:
            foot_soldiers.append(RedFootSoldier(curr_x + 30, plat_y - 48))

        if random.random() < 0.45:
            spikes.append(SpikeTrap(curr_x + plat_w + 20, height - 58, 80))

        curr_x += plat_w + random.randint(90, 170)

    # EXACTLY 1 BERSERKER PER LEVEL
    berserker = SandevistanBerserker(width - 600, height - 100)
    exit_gate = LevelExit(width - 110, height - 110)

    return width, height, platforms, spikes, foot_soldiers, berserker, exit_gate


# ---------------------------------------------------------
# MAIN GAME LOOP
# ---------------------------------------------------------
def main():
    current_level = 1
    total_levels = 10
    time_scale = 1.0

    def set_time_scale(scale):
        nonlocal time_scale
        time_scale = scale

    lvl_w, lvl_h, platforms, spikes, foot_soldiers, berserker, exit_gate = build_level(current_level)
    player = BlueKnight(100, lvl_h - 120)
    camera = Camera(lvl_w, lvl_h)
    particles = []

    running = True
    game_over = False
    game_won = False

    while running:
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r and (game_over or game_won):
                    current_level = 1
                    game_over = False
                    game_won = False
                    lvl_w, lvl_h, platforms, spikes, foot_soldiers, berserker, exit_gate = build_level(current_level)
                    player = BlueKnight(100, lvl_h - 120)
                    camera = Camera(lvl_w, lvl_h)
                    particles.clear()

        if not game_over and not game_won:
            player.handle_input(time_scale)
            player.update(platforms, particles)

            if berserker.hp > 0:
                berserker.update(player, platforms, set_time_scale, particles)
            else:
                set_time_scale(1.0)

            for mob in foot_soldiers:
                mob.update(platforms, time_scale)

            # Update Particles
            for p in particles[:]:
                p.update(time_scale)
                if p.lifetime <= 0:
                    particles.remove(p)

            # Combat Collisions
            if player.is_attacking:
                for mob in foot_soldiers[:]:
                    if player.attack_box.colliderect(mob.rect):
                        mob.hp -= 18
                        # Blood Impact particles
                        for _ in range(4):
                            particles.append(Particle(mob.rect.centerx, mob.rect.centery, random.uniform(-3, 3), random.uniform(-3, 1), (220, 20, 20), 16))
                        if mob.hp <= 0:
                            foot_soldiers.remove(mob)

                if berserker.hp > 0 and player.attack_box.colliderect(berserker.rect):
                    berserker.hp -= 10
                    for _ in range(5):
                        particles.append(Particle(berserker.rect.centerx, berserker.rect.centery, random.uniform(-4, 4), random.uniform(-4, 1), (255, 100, 0), 18))

            if berserker.hp > 0 and berserker.is_attacking and berserker.attack_box.colliderect(player.rect) and not player.is_dashing:
                player.hp -= 1.8

            for mob in foot_soldiers:
                if mob.rect.colliderect(player.rect) and not player.is_dashing:
                    player.hp -= 0.5

            for spike in spikes:
                if spike.rect.colliderect(player.rect) and not player.is_dashing:
                    player.hp -= 2.2

            if player.hp <= 0:
                game_over = True

            # Progression Check
            if player.rect.colliderect(exit_gate.rect):
                if current_level < total_levels:
                    current_level += 1
                    lvl_w, lvl_h, platforms, spikes, foot_soldiers, berserker, exit_gate = build_level(current_level)
                    player.rect.topleft = (100, lvl_h - 120)
                    camera = Camera(lvl_w, lvl_h)
                    set_time_scale(1.0)
                    particles.clear()
                else:
                    game_won = True

            camera.update(player)

        # ---------------------------------------------------------
        # DRAWING & STAGE THEMING
        # ---------------------------------------------------------
        if current_level <= 3:
            screen.fill(COLOR_BG_COURTYARD)
        elif current_level <= 7:
            screen.fill(COLOR_BG_DUNGEON)
        else:
            screen.fill(COLOR_BG_THRONE)

        for plat in platforms: plat.draw(screen, camera)
        for spike in spikes: spike.draw(screen, camera)
        exit_gate.draw(screen, camera)

        for mob in foot_soldiers: mob.draw(screen, camera)
        if berserker.hp > 0: berserker.draw(screen, camera)
        player.draw(screen, camera)

        for p in particles: p.draw(screen, camera)

        # Sandevistan Screen-Wide Matrix Overlay
        if berserker.sandevistan_active and berserker.hp > 0:
            sandy_ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            sandy_ov.fill((0, 245, 255, 25))
            screen.blit(sandy_ov, (0, 0))
            
            s_txt = font_small.render("⚠️ WARNING: SANDEVISTAN TIME DILATION ACTIVE ⚠️", True, COLOR_SANDEVISTAN)
            screen.blit(s_txt, (SCREEN_WIDTH // 2 - s_txt.get_width() // 2, 50))

        # HUD
        screen.blit(font_small.render(f"LEVEL: {current_level}/{total_levels}", True, (255, 255, 255)), (20, 20))
        screen.blit(font_small.render(f"HP: {max(0, int(player.hp))}/{player.max_hp}", True, (255, 255, 255)), (20, 42))

        if game_over:
            txt = font_large.render("YOU WERE DEFEATED", True, (240, 50, 50))
            sub = font_small.render("Press 'R' to Restart Campaign", True, (250, 250, 250))
            screen.blit(txt, (SCREEN_WIDTH // 2 - txt.get_width() // 2, SCREEN_HEIGHT // 2 - 30))
            screen.blit(sub, (SCREEN_WIDTH // 2 - sub.get_width() // 2, SCREEN_HEIGHT // 2 + 15))

        if game_won:
            txt = font_large.render("VICTORY! RED LEGION DESTROYED!", True, COLOR_GOLD)
            sub = font_small.render("Press 'R' to Play Again", True, (250, 250, 250))
            screen.blit(txt, (SCREEN_WIDTH // 2 - txt.get_width() // 2, SCREEN_HEIGHT // 2 - 30))
            screen.blit(sub, (SCREEN_WIDTH // 2 - sub.get_width() // 2, SCREEN_HEIGHT // 2 + 15))

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()