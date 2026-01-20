import pygame
import math
import os

# --- Constants ---
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# Colors
WHITE = (255, 255, 255)
GREEN_SLIME = (50, 200, 50)
RED_DANGER = (255, 50, 50)
ARROW_COLOR = (255, 255, 0)
PREDICTION_COLOR = (255, 255, 255, 150) # Transparent white
GRAY_PLATFORM = (100, 100, 100)

# Background Colors
SKY_BLUE = (135, 206, 235)
MARS_RED = (150, 50, 50)
CAVE_DARK = (20, 20, 40)

# --- PHYSICS SETTINGS (TUNED FOR SMOOTHNESS) ---
GRAVITY = 0.5       # Slightly lower for floatier feel
FRICTION = 0.95     # Slide factor
BOUNCE = 0.6        # bounciness
MAX_POWER = 18      # Maximum launch speed
POWER_SCALE = 0.12  # Mouse drag sensitivity
STOP_THRESHOLD = 0.2 # Below this speed, force stop to prevent jitter

# --- Helper Functions ---
def load_or_generate(filename, size, color, is_circle=False):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(script_dir, filename)
    try:
        img = pygame.image.load(path).convert_alpha()
        img = pygame.transform.scale(img, size)
        return img, True
    except (FileNotFoundError, pygame.error):
        surf = pygame.Surface(size, pygame.SRCALPHA)
        if is_circle:
            pygame.draw.circle(surf, color, (size[0]//2, size[1]//2), size[0]//2)
            # Add a cute face so we can see rotation (optional)
            pygame.draw.circle(surf, (255,255,255), (size[0]//2 - 5, size[1]//2 - 5), 5)
            pygame.draw.circle(surf, (255,255,255), (size[0]//2 + 5, size[1]//2 - 5), 5)
        else:
            surf.fill(color)
            pygame.draw.rect(surf, (50,50,50), surf.get_rect(), 2)
        return surf, False

# --- Classes ---

class Camera:
    def __init__(self, width, height):
        self.scroll = pygame.math.Vector2(0, 0)
        self.width = width
        self.height = height

    def apply(self, rect):
        # We return a new rect moved by the negative scroll amount
        return rect.move(round(-self.scroll.x), round(-self.scroll.y))

    def apply_pos(self, pos):
        return (pos[0] - self.scroll.x, pos[1] - self.scroll.y)

    def update(self, target):
        # Target position (Center of screen)
        target_x = target.rect.centerx - self.width // 2
        target_y = target.rect.centery - self.height // 2

        # Soft boundary at bottom (Ground)
        target_y = min(0, target_y)

        # Smooth Dampening (The "Smooth" Sauce)
        # Using a division factor creates an asymptotic approach
        self.scroll.x += (target_x - self.scroll.x) / 10
        self.scroll.y += (target_y - self.scroll.y) / 10

class Player(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image, _ = load_or_generate("slime.png", (40, 40), GREEN_SLIME, is_circle=True)
        self.rect = self.image.get_rect(center=(x, y))
        
        # --- SMOOTHNESS UPGRADE: Floating Point Position ---
        # Pygame Rects are integers. For smooth physics, we need floats.
        self.pos = pygame.math.Vector2(x, y)
        self.vel = pygame.math.Vector2(0, 0)
        
        self.on_ground = False

    def update(self, platforms, hazards):
        # Apply Gravity
        self.vel.y += GRAVITY
        
        # --- X AXIS MOVEMENT ---
        self.pos.x += self.vel.x
        self.rect.centerx = round(self.pos.x) # Update rect for collision
        self.collision(platforms, 'horizontal')
        
        # --- Y AXIS MOVEMENT ---
        self.pos.y += self.vel.y
        self.rect.centery = round(self.pos.y) # Update rect for collision
        self.collision(platforms, 'vertical')

        # Apply Friction
        self.vel.x *= FRICTION

        # Stop micro-movements (Jitter prevention)
        if abs(self.vel.x) < STOP_THRESHOLD:
            self.vel.x = 0

        # Hazard Check
        if pygame.sprite.spritecollide(self, hazards, False, pygame.sprite.collide_mask):
            self.reset_position()

    def collision(self, platforms, direction):
        hits = pygame.sprite.spritecollide(self, platforms, False)
        if hits:
            platform = hits[0]
            
            if direction == 'horizontal':
                if self.vel.x > 0:
                    self.rect.right = platform.rect.left
                elif self.vel.x < 0:
                    self.rect.left = platform.rect.right
                
                # Reflect velocity with bounce
                self.vel.x *= -BOUNCE
                # Sync float position to the new rect position
                self.pos.x = self.rect.centerx 

            if direction == 'vertical':
                if self.vel.y > 0:
                    self.rect.bottom = platform.rect.top
                    self.vel.y *= -BOUNCE
                    self.on_ground = True
                    # Stop infinite bouncing on ground
                    if abs(self.vel.y) < 1.0:
                        self.vel.y = 0
                elif self.vel.y < 0:
                    self.rect.top = platform.rect.bottom
                    self.vel.y *= -0.5
                
                # Sync float position
                self.pos.y = self.rect.centery

    def launch(self, mouse_pos, camera_scroll):
        # Calculate world position of mouse
        world_mouse_x = mouse_pos[0] + camera_scroll.x
        world_mouse_y = mouse_pos[1] + camera_scroll.y

        dx = self.pos.x - world_mouse_x
        dy = self.pos.y - world_mouse_y

        dist = math.hypot(dx, dy) * POWER_SCALE
        dist = min(dist, MAX_POWER)
        
        angle = math.atan2(dy, dx)

        self.vel.x = math.cos(angle) * dist
        self.vel.y = math.sin(angle) * dist
        self.on_ground = False

    def reset_position(self):
        self.pos = pygame.math.Vector2(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 150)
        self.rect.center = (int(self.pos.x), int(self.pos.y))
        self.vel = pygame.math.Vector2(0, 0)

class Platform(pygame.sprite.Sprite):
    def __init__(self, x, y, width, height, img_name=None):
        super().__init__()
        if img_name:
             self.image, _ = load_or_generate(img_name, (width, height), GRAY_PLATFORM)
        else:
             self.image = pygame.Surface((width, height))
             self.image.fill(GRAY_PLATFORM)
             pygame.draw.rect(self.image, (200, 200, 200), self.image.get_rect(), 2)

        self.rect = self.image.get_rect(topleft=(x, y))

class Hazard(pygame.sprite.Sprite):
    def __init__(self, x, y, w, h):
        super().__init__()
        self.image = pygame.Surface((w, h))
        self.image.fill(RED_DANGER)
        self.rect = self.image.get_rect(topleft=(x, y))
        self.mask = pygame.mask.from_surface(self.image)

# --- Drawing Helpers ---

def draw_trajectory(screen, player, mouse_pos, camera):
    """Calculates and draws where the player WILL go."""
    # 1. Calculate the hypothetical velocity
    world_mouse_x = mouse_pos[0] + camera.scroll.x
    world_mouse_y = mouse_pos[1] + camera.scroll.y
    
    dx = player.pos.x - world_mouse_x
    dy = player.pos.y - world_mouse_y
    
    dist = math.hypot(dx, dy) * POWER_SCALE
    dist = min(dist, MAX_POWER)
    angle = math.atan2(dy, dx)
    
    vx = math.cos(angle) * dist
    vy = math.sin(angle) * dist
    
    # 2. Simulate physics for 15 steps
    sim_x, sim_y = player.pos.x, player.pos.y
    
    for i in range(1, 15):
        sim_x += vx
        sim_y += vy
        vy += GRAVITY # Apply Gravity to simulation
        
        # Draw dot
        draw_pos = (round(sim_x - camera.scroll.x), round(sim_y - camera.scroll.y))
        
        # Fade out dots further away
        radius = max(2, 6 - (i // 3))
        pygame.draw.circle(screen, ARROW_COLOR, draw_pos, radius)


# --- Main Loop ---

def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Slime Jump: Smooth Edition")
    clock = pygame.time.Clock()

    # Load Backgrounds
    bg_meadow, has_bg1 = load_or_generate("cartoon.webp", (SCREEN_WIDTH, SCREEN_HEIGHT), SKY_BLUE)
    bg_mars, has_bg2 = load_or_generate("background3.png", (SCREEN_WIDTH, SCREEN_HEIGHT), MARS_RED)
    bg_cave, has_bg3 = load_or_generate("background2.png", (SCREEN_WIDTH, SCREEN_HEIGHT), CAVE_DARK)

    # Setup Sprites
    all_sprites = pygame.sprite.Group()
    platforms = pygame.sprite.Group()
    hazards = pygame.sprite.Group()

    level_data = [
        (SCREEN_WIDTH//2 - 150, SCREEN_HEIGHT - 80, 300, 40, "platform2.png"),
        (100, SCREEN_HEIGHT - 250, 150, 30, "stones.png"),
        (450, SCREEN_HEIGHT - 350, 150, 30, "stones.png"),
        (250, SCREEN_HEIGHT - 500, 150, 30, "platform.png"),
        (100, -100, 200, 30, "platform.png"),
        (400, -250, 150, 30, "stones.png"),
        (150, -450, 100, 30, "platform2.png"),
        (500, -600, 150, 30, "stones.png"),
        (250, -850, 150, 30, "stones.png"),
        (50, -1000, 200, 30, "platform.png"),
        (400, -1150, 150, 30, "platform.png"),
        (200, -1300, 300, 40, "platform2.png"),
    ]

    for x, y, w, h, img in level_data:
        p = Platform(x, y, w, h, img_name=img)
        platforms.add(p)
        all_sprites.add(p)

    h1 = Hazard(280, -470, 80, 20)
    h2 = Hazard(430, -270, 50, 20)
    hazards.add(h1, h2)
    all_sprites.add(h1, h2)

    player = Player(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 150)
    all_sprites.add(player)

    camera = Camera(SCREEN_WIDTH, SCREEN_HEIGHT)

    is_dragging = False
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    is_dragging = True
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1 and is_dragging:
                    is_dragging = False
                    player.launch(pygame.mouse.get_pos(), camera.scroll)

        # Update
        player.update(platforms, hazards)
        camera.update(player)

        # Draw
        screen.fill((0, 0, 0))

        # Parallax/Background Logic
        py = player.rect.centery
        if py > -200:
            if has_bg1: screen.blit(bg_meadow, (0, 0))
            else: screen.fill(SKY_BLUE)
        elif py > -800:
            if has_bg2: screen.blit(bg_mars, (0, 0))
            else: screen.fill(MARS_RED)
        else:
            if has_bg3: screen.blit(bg_cave, (0, 0))
            else: screen.fill(CAVE_DARK)

        # Draw Entities
        for entity in all_sprites:
            screen.blit(entity.image, camera.apply(entity.rect))

        # Draw Prediction Arc
        if is_dragging:
            draw_trajectory(screen, player, pygame.mouse.get_pos(), camera)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    main()