import pygame
import sys
import random

# Initialize Pygame
pygame.init()
pygame.font.init()

# Display Configuration
SCREEN_WIDTH = 960
SCREEN_HEIGHT = 540
FPS = 60
TILE_SIZE = 40

# Colors
COLOR_BG_COURTYARD = (40, 44, 52)
COLOR_BG_CATALANDS = (25, 20, 30)
COLOR_BG_THRONE    = (45, 15, 25)
COLOR_GROUND       = (70, 75, 85)
COLOR_PLATFORM     = (100, 105, 125)
COLOR_SPIKE        = (180, 50, 50)
COLOR_PORTAL       = (255, 215, 0)

COLOR_BLUE_KNIGHT  = (40, 120, 240)
COLOR_SANDEVISTAN  = (0, 240, 255) # Cyberpunk cyan glow when Sandevistan active
COLOR_RED_FOOT     = (220, 50, 50)
COLOR_RED_BERSERKER= (160, 20, 40)
COLOR_BERS_GLOW    = (255, 100, 0)
COLOR_SWORD        = (220, 220, 245)

# Game Window
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Blue Knight vs Red Legion: Sandevistan Berserker Edition")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Consolas", 18, bold=True)
big_font = pygame.font.SysFont("Consolas", 36, bold=True)

# ---------------------------------------------------------
# GAME ENGINE & CAMERAS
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
        # Limit scrolling to level bounds
        x = min(0, x)
        x = max(-(self.width - SCREEN_WIDTH), x)
        y = min(0, y)
        y = max(-(self.height - SCREEN_HEIGHT), y)
        self.camera = pygame.Rect(x, y, self.width, self.height)


# ---------------------------------------------------------
# PLAYER (BLUE KNIGHT)
# ---------------------------------------------------------
class BlueKnight(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.Surface((32, 48))
        self.image.fill(COLOR_BLUE_KNIGHT)
        self.rect = self.image.get_rect(topleft=(x, y))
        
        # Physics & Movement
        self.vx = 0
        self.vy = 0
        self.speed = 5
        self.jump_power = -11
        self.gravity = 0.5
        self.on_ground = False
        self.facing = 1 # 1 = right, -1 = left

        # Health & Combat
        self.max_hp = 100
        self.hp = 100
        self.is_attacking = False
        self.attack_cooldown = 0
        self.attack_box = pygame.Rect(0, 0, 0, 0)
        
        # Dodge Roll / Dash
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

            # Jump
            if (keys[pygame.K_w] or keys[pygame.K_SPACE]) and self.on_ground:
                self.vy = self.jump_power
                self.on_ground = False

            # Dash (Shift)
            if keys[pygame.K_LSHIFT] and self.dash_cooldown <= 0:
                self.is_dashing = True
                self.dash_timer = 12
                self.dash_cooldown = 40

            # Attack (J or Z)
            if (keys[pygame.K_j] or keys[pygame.K_z]) and self.attack_cooldown <= 0:
                self.is_attacking = True
                self.attack_cooldown = 20

    def update(self, platforms, time_scale):
        if self.dash_timer > 0:
            self.vx = self.facing * 12
            self.dash_timer -= 1
        else:
            self.is_dashing = False

        if self.dash_cooldown > 0:
            self.dash_cooldown -= 1
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1

        # Apply gravity (unaffected by Sandevistan for clean physics feel)
        self.vy += self.gravity
        if self.vy > 12:
            self.vy = 12

        # Horizontal movement & collisions
        self.rect.x += int(self.vx)
        for plat in platforms:
            if self.rect.colliderect(plat.rect):
                if self.vx > 0:
                    self.rect.right = plat.rect.left
                elif self.vx < 0:
                    self.rect.left = plat.rect.right

        # Vertical movement & collisions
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

        # Update attack hit box position
        if self.is_attacking:
            attack_width = 36
            attack_x = self.rect.right if self.facing == 1 else self.rect.left - attack_width
            self.attack_box = pygame.Rect(attack_x, self.rect.y + 10, attack_width, 28)
            if self.attack_cooldown < 10:
                self.is_attacking = False
        else:
            self.attack_box = pygame.Rect(0, 0, 0, 0)

    def draw(self, surface, camera):
        pos = camera.apply(self)
        pygame.draw.rect(surface, COLOR_BLUE_KNIGHT, pos, border_radius=4)
        
        # Eyes / Visor direction indicator
        visor_x = pos.x + (20 if self.facing == 1 else 4)
        pygame.draw.rect(surface, (180, 220, 255), (visor_x, pos.y + 8, 8, 6))

        # Attack swing trail
        if self.is_attacking:
            atk_pos = camera.apply_rect(self.attack_box)
            pygame.draw.rect(surface, COLOR_SWORD, atk_pos, border_radius=2)

        # Health bar above player
        bar_w = 32
        bar_h = 4
        fill_w = int((self.hp / self.max_hp) * bar_w)
        pygame.draw.rect(surface, (60, 60, 60), (pos.x, pos.y - 10, bar_w, bar_h))
        pygame.draw.rect(surface, (0, 220, 100), (pos.x, pos.y - 10, max(0, fill_w), bar_h))


# ---------------------------------------------------------
# RED FOOT SOLDIER (BASIC MELEE)
# ---------------------------------------------------------
class RedFootSoldier(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.Surface((30, 44))
        self.rect = self.image.get_rect(topleft=(x, y))
        self.hp = 30
        self.max_hp = 30
        self.vx = 2
        self.vy = 0
        self.patrol_distance = 120
        self.start_x = x

    def update(self, platforms, time_scale):
        # Move scaled by Sandevistan time ratio
        scaled_vx = self.vx * time_scale
        self.rect.x += int(scaled_vx)

        if abs(self.rect.x - self.start_x) > self.patrol_distance:
            self.vx *= -1

        # Gravity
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
        # Health bar
        fill_w = int((self.hp / self.max_hp) * 30)
        pygame.draw.rect(surface, (60, 60, 60), (pos.x, pos.y - 8, 30, 4))
        pygame.draw.rect(surface, (220, 0, 0), (pos.x, pos.y - 8, max(0, fill_w), 4))


# ---------------------------------------------------------
# RED BERSERKER (SANDEVISTAN ELITE BOSS)
# ---------------------------------------------------------
class SandevistanBerserker(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.rect = pygame.Rect(x, y, 40, 56)
        self.hp = 120
        self.max_hp = 120
        self.vx = 0
        self.vy = 0
        self.facing = -1
        
        # Sandevistan Mechanics
        self.sandevistan_active = False
        self.sandy_timer = 0
        self.sandy_cooldown = 180 # Uses it periodically
        self.afterimages = [] # Dynamic trail effects when sprinting in slow-mo
        
        self.attack_cooldown = 0
        self.is_attacking = False
        self.attack_box = pygame.Rect(0, 0, 0, 0)

    def update(self, player, platforms, set_time_scale_callback):
        dist_to_player = player.rect.centerx - self.rect.centerx
        
        # Determine facing
        if dist_to_player > 0:
            self.facing = 1
        else:
            self.facing = -1

        # Trigger Sandevistan if player is close and cooldown is ready
        if abs(dist_to_player) < 300 and self.sandy_cooldown <= 0 and not self.sandevistan_active:
            self.sandevistan_active = True
            self.sandy_timer = 150 # Duration of slow-mo (frames)
            self.sandy_cooldown = 360 # Cooldown until next activation

        # Update Sandevistan state
        if self.sandevistan_active:
            set_time_scale_callback(0.25) # Slow down world & player by 75%
            self.sandy_timer -= 1
            # Save afterimages for Cyberpunk blur effect
            if len(self.afterimages) > 6:
                self.afterimages.pop(0)
            self.afterimages.append(self.rect.copy())

            # Hyper speed movement during Sandevistan!
            self.vx = self.facing * 7
            if self.sandy_timer <= 0:
                self.sandevistan_active = False
                set_time_scale_callback(1.0) # Reset normal time speed
        else:
            self.sandy_cooldown -= 1
            # Normal AI pursuit speed
            if abs(dist_to_player) < 220:
                self.vx = self.facing * 2.5
            else:
                self.vx = 0

        # Attack logic
        if abs(dist_to_player) < 45 and self.attack_cooldown <= 0:
            self.is_attacking = True
            self.attack_cooldown = 40
            atk_x = self.rect.right if self.facing == 1 else self.rect.left - 40
            self.attack_box = pygame.Rect(atk_x, self.rect.y + 10, 40, 36)

        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
            if self.attack_cooldown < 25:
                self.is_attacking = False
                self.attack_box = pygame.Rect(0, 0, 0, 0)

        # Apply Movement & Gravity
        self.rect.x += int(self.vx)
        
        self.vy += 0.5
        self.rect.y += int(self.vy)
        for plat in platforms:
            if self.rect.colliderect(plat.rect):
                if self.vy > 0:
                    self.rect.bottom = plat.rect.top
                    self.vy = 0

    def draw(self, surface, camera):
        # Draw Cyberpunk Sandevistan Afterimage Trails
        if self.sandevistan_active:
            for idx, img_rect in enumerate(self.afterimages):
                ghost_pos = camera.apply_rect(img_rect)
                alpha_surface = pygame.Surface((40, 56), pygame.SRCALPHA)
                alpha = int(40 + (idx * 30))
                alpha_surface.fill((0, 240, 255, alpha))
                surface.blit(alpha_surface, ghost_pos)

        # Main Body
        pos = camera.apply(self)
        body_color = COLOR_BERS_GLOW if self.sandevistan_active else COLOR_RED_BERSERKER
        pygame.draw.rect(surface, body_color, pos, border_radius=6)
        
        # Cybernetic Eye Visor
        eye_x = pos.x + (26 if self.facing == 1 else 6)
        eye_color = COLOR_SANDEVISTAN if self.sandevistan_active else (255, 200, 0)
        pygame.draw.rect(surface, eye_color, (eye_x, pos.y + 10, 8, 6))

        # Heavy Attack Slash Visual
        if self.is_attacking:
            atk_pos = camera.apply_rect(self.attack_box)
            pygame.draw.rect(surface, (255, 60, 0), atk_pos, border_radius=4)

        # Boss Health Bar
        bar_w = 44
        bar_h = 6
        fill_w = int((self.hp / self.max_hp) * bar_w)
        pygame.draw.rect(surface, (40, 40, 40), (pos.x - 2, pos.y - 12, bar_w, bar_h))
        pygame.draw.rect(surface, (255, 30, 30), (pos.x - 2, pos.y - 12, max(0, fill_w), bar_h))


# ---------------------------------------------------------
# ENVIRONMENT (PLATFORMS, TRAPS, PORTAL)
# ---------------------------------------------------------
class Platform(pygame.sprite.Sprite):
    def __init__(self, x, y, width, height):
        super().__init__()
        self.rect = pygame.Rect(x, y, width, height)

    def draw(self, surface, camera):
        pos = camera.apply_rect(self.rect)
        pygame.draw.rect(surface, COLOR_PLATFORM, pos, border_radius=2)
        pygame.draw.rect(surface, (120, 125, 145), pos, width=2, border_radius=2)

class SpikeTrap(pygame.sprite.Sprite):
    def __init__(self, x, y, width):
        super().__init__()
        self.rect = pygame.Rect(x, y, width, 16)

    def draw(self, surface, camera):
        pos = camera.apply_rect(self.rect)
        for i in range(0, self.rect.width, 16):
            tri = [
                (pos.x + i, pos.bottom),
                (pos.x + i + 8, pos.top),
                (pos.x + i + 16, pos.bottom)
            ]
            pygame.draw.polygon(surface, COLOR_SPIKE, tri)

class LevelExit(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.rect = pygame.Rect(x, y, 40, 64)

    def draw(self, surface, camera):
        pos = camera.apply_rect(self.rect)
        pygame.draw.rect(surface, COLOR_PORTAL, pos, border_radius=8)
        pygame.draw.rect(surface, (255, 255, 255), pos.inflate(-8, -8), border_radius=6)


# ---------------------------------------------------------
# PROCEDURAL 10-LEVEL GENERATOR
# ---------------------------------------------------------
def build_level(level_num):
    width = 2400 + (level_num * 300)
    height = 600

    platforms = []
    spikes = []
    red_foot_soldiers = []
    
    # Ground floor
    platforms.append(Platform(0, height - 40, width, 40))
    # Outer Walls
    platforms.append(Platform(0, 0, 40, height))
    platforms.append(Platform(width - 40, 0, 40, height))

    # Generate procedural platforms, traps, and foot soldiers
    curr_x = 200
    while curr_x < width - 400:
        plat_w = random.randint(120, 240)
        plat_y = random.randint(height - 220, height - 100)
        platforms.append(Platform(curr_x, plat_y, plat_w, 20))

        # Add regular red enemies
        if random.random() < 0.6:
            red_foot_soldiers.append(RedFootSoldier(curr_x + 20, plat_y - 44))

        # Add floor spikes on ground gaps
        if random.random() < 0.45:
            spikes.append(SpikeTrap(curr_x + plat_w + 20, height - 56, 80))

        curr_x += plat_w + random.randint(80, 160)

    # EXACTLY 1 SANDEVISTAN BERSERKER PER LEVEL (Near the end arena)
    berserker_x = width - random.randint(450, 650)
    berserker = SandevistanBerserker(berserker_x, height - 100)

    # Victory Gate / Level Exit
    exit_gate = LevelExit(width - 100, height - 104)

    return width, height, platforms, spikes, red_foot_soldiers, berserker, exit_gate


# ---------------------------------------------------------
# MAIN GAME LOOP
# ---------------------------------------------------------
def main():
    current_level = 1
    total_levels = 10
    
    time_scale = 1.0 # Affected by Sandevistan activation

    def set_time_scale(scale):
        nonlocal time_scale
        time_scale = scale

    # Load initial level
    lvl_w, lvl_h, platforms, spikes, foot_soldiers, berserker, exit_gate = build_level(current_level)
    player = BlueKnight(100, lvl_h - 120)
    camera = Camera(lvl_w, lvl_h)

    running = True
    game_over = False
    game_won = False

    while running:
        clock.tick(FPS)

        # Event Handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r and (game_over or game_won):
                    # Restart Game
                    current_level = 1
                    game_over = False
                    game_won = False
                    lvl_w, lvl_h, platforms, spikes, foot_soldiers, berserker, exit_gate = build_level(current_level)
                    player = BlueKnight(100, lvl_h - 120)
                    camera = Camera(lvl_w, lvl_h)

        if not game_over and not game_won:
            # Player Actions & Physics
            player.handle_input(time_scale)
            player.update(platforms, time_scale)

            # Update Berserker AI
            if berserker.hp > 0:
                berserker.update(player, platforms, set_time_scale)
            else:
                set_time_scale(1.0) # Restore time if boss defeated

            # Update Foot Soldiers
            for mob in foot_soldiers:
                mob.update(platforms, time_scale)

            # Combat Checks: Player Attacking Enemies
            if player.is_attacking:
                for mob in foot_soldiers[:]:
                    if player.attack_box.colliderect(mob.rect):
                        mob.hp -= 15
                        if mob.hp <= 0:
                            foot_soldiers.remove(mob)

                if berserker.hp > 0 and player.attack_box.colliderect(berserker.rect):
                    berserker.hp -= 8

            # Combat Checks: Enemies Attacking Player
            if berserker.hp > 0 and berserker.is_attacking:
                if berserker.attack_box.colliderect(player.rect) and not player.is_dashing:
                    player.hp -= 1.5

            for mob in foot_soldiers:
                if mob.rect.colliderect(player.rect) and not player.is_dashing:
                    player.hp -= 0.4

            # Hazards Check
            for spike in spikes:
                if spike.rect.colliderect(player.rect) and not player.is_dashing:
                    player.hp -= 2.0

            # Death condition
            if player.hp <= 0:
                game_over = True

            # Level Completion Check
            if player.rect.colliderect(exit_gate.rect):
                if current_level < total_levels:
                    current_level += 1
                    lvl_w, lvl_h, platforms, spikes, foot_soldiers, berserker, exit_gate = build_level(current_level)
                    player.rect.topleft = (100, lvl_h - 120)
                    camera = Camera(lvl_w, lvl_h)
                    set_time_scale(1.0)
                else:
                    game_won = True

            # Camera follow
            camera.update(player)

        # ---------------------------------------------------------
        # RENDERING
        # ---------------------------------------------------------
        # Dynamic theme colors based on level progress
        if current_level <= 3:
            screen.fill(COLOR_BG_COURTYARD)
        elif current_level <= 7:
            screen.fill(COLOR_BG_CATALANDS)
        else:
            screen.fill(COLOR_BG_THRONE)

        # Draw Level Elements
        for plat in platforms:
            plat.draw(screen, camera)
        for spike in spikes:
            spike.draw(screen, camera)
        
        exit_gate.draw(screen, camera)

        # Draw Entities
        for mob in foot_soldiers:
            mob.draw(screen, camera)

        if berserker.hp > 0:
            berserker.draw(screen, camera)

        player.draw(screen, camera)

        # Cyberpunk Sandevistan Screen Overlay Effect
        if berserker.sandevistan_active and berserker.hp > 0:
            sandy_overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            sandy_overlay.fill((0, 240, 255, 30)) # Cyan slow-mo matrix tint
            screen.blit(sandy_overlay, (0, 0))
            
            sandy_txt = font.render("⚠️ WARNING: SANDEVISTAN TIME-DILATION ACTIVE ⚠️", True, (0, 240, 255))
            screen.blit(sandy_txt, (SCREEN_WIDTH // 2 - sandy_txt.get_width() // 2, 60))

        # HUD Overlay
        lvl_txt = font.render(f"LEVEL: {current_level}/{total_levels}", True, (255, 255, 255))
        hp_txt = font.render(f"HP: {max(0, int(player.hp))}/{player.max_hp}", True, (255, 255, 255))
        controls_txt = font.render("A/D: Move | SPACE: Jump | SHIFT: Dash | J/Z: Attack", True, (180, 180, 180))
        
        screen.blit(lvl_txt, (20, 20))
        screen.blit(hp_txt, (20, 42))
        screen.blit(controls_txt, (SCREEN_WIDTH - controls_txt.get_width() - 20, 20))

        # Game Over / Victory Overlay
        if game_over:
            over_txt = big_font.render("YOU WERE DEFEATED", True, (240, 50, 50))
            restart_txt = font.render("Press 'R' to Restart Campaign", True, (250, 250, 250))
            screen.blit(over_txt, (SCREEN_WIDTH // 2 - over_txt.get_width() // 2, SCREEN_HEIGHT // 2 - 40))
            screen.blit(restart_txt, (SCREEN_WIDTH // 2 - restart_txt.get_width() // 2, SCREEN_HEIGHT // 2 + 10))

        if game_won:
            win_txt = big_font.render("VICTORY! RED LEGION CONQUERED!", True, (255, 215, 0))
            restart_txt = font.render("Press 'R' to Play Again", True, (250, 250, 250))
            screen.blit(win_txt, (SCREEN_WIDTH // 2 - win_txt.get_width() // 2, SCREEN_HEIGHT // 2 - 40))
            screen.blit(restart_txt, (SCREEN_WIDTH // 2 - restart_txt.get_width() // 2, SCREEN_HEIGHT // 2 + 10))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()