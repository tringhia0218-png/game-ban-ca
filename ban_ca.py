import math
import random
import pygame

#1.Thông số của game

WIDTH, HEIGHT, FPS = 960, 640, 60
START_COINS = 50          
SHOOT_DELAY = 0.25        
BULLET_SPEED = 600        
MAX_FISH = 14             
SPAWN_DELAY = 0.7         
CANNON_LEVELS = (1, 2, 3)  

# Các loại cá
FISH_TYPES = {
    "nho":  {"size": (44, 26),  "speed": 150, "hp": 1,  "reward": 2,  "color": (255, 170, 60), "weight": 50},
    "vua":  {"size": (72, 42),  "speed": 100, "hp": 4,  "reward": 8,  "color": (90, 180, 255), "weight": 30},
    "lon":  {"size": (120, 70), "speed": 65,  "hp": 12, "reward": 30, "color": (190, 110, 230), "weight": 12},
    "vang": {"size": (84, 48),  "speed": 210, "hp": 8,  "reward": 50, "color": (255, 215, 0),  "weight": 4},
}
LEVEL_COLORS = {1: (80, 200, 120), 2: (255, 180, 60), 3: (240, 90, 90)}

# 2.Hình vẽ trong game

def make_fish_image(size, color):
    w, h = size
    img = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.ellipse(img, color, (int(w * 0.22), 0, int(w * 0.78), h))                
    pygame.draw.polygon(img, color, [(int(w * 0.3), h // 2), (0, 0), (0, h)])            
    pygame.draw.circle(img, (255, 255, 255), (int(w * 0.82), int(h * 0.35)), max(3, h // 8))  
    pygame.draw.circle(img, (0, 0, 0), (int(w * 0.84), int(h * 0.35)), max(2, h // 16))       
    return img

def make_background():
    bg = pygame.Surface((WIDTH, HEIGHT))
    for y in range(HEIGHT):
        t = y / HEIGHT
        pygame.draw.line(bg, (int(20 * (1 - t)), int(120 - 70 * t), int(200 - 90 * t)), (0, y), (WIDTH, y))
    return bg


# 3. CAC DOI TUONG TRONG GAME

class Fish:
    images = {}  

    @classmethod
    def load_images(cls):
        for name, d in FISH_TYPES.items():
            right = make_fish_image(d["size"], d["color"]).convert_alpha()
            cls.images[(name, 1)] = right
            cls.images[(name, -1)] = pygame.transform.flip(right, True, False)

    def __init__(self, kind):
        data = FISH_TYPES[kind]
        self.speed, self.reward = data["speed"], data["reward"]
        self.hp = self.max_hp = data["hp"]
        self.direction = random.choice((-1, 1))           
        self.image = Fish.images[(kind, self.direction)]
        self.rect = self.image.get_rect()
        self.x = -self.rect.w / 2 if self.direction == 1 else WIDTH + self.rect.w / 2
        self.base_y = random.randint(70, HEIGHT - 170)
        self.phase = random.uniform(0, math.tau)          

    def update(self, dt):
        self.x += self.direction * self.speed * dt
        self.phase += dt * 3
        self.rect.center = (self.x, self.base_y + math.sin(self.phase) * 8)

    @property
    def hitbox(self):
        return self.rect.inflate(-self.rect.w * 0.2, -self.rect.h * 0.2)  

    @property
    def visible(self):
        return -150 < self.x < WIDTH + 150

    def draw(self, screen):
        screen.blit(self.image, self.rect)
        if self.hp < self.max_hp:                         
            bar = pygame.Rect(self.rect.x, self.rect.y - 8, self.rect.w, 5)
            pygame.draw.rect(screen, (60, 0, 0), bar)
            bar.w = int(bar.w * self.hp / self.max_hp)
            pygame.draw.rect(screen, (80, 230, 80), bar)


class Bullet:
    def __init__(self, pos, angle, damage):
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(math.cos(angle), math.sin(angle)) * BULLET_SPEED
        self.damage = damage
        self.alive = True

    def update(self, dt):
        self.pos += self.vel * dt
        if not (0 <= self.pos.x <= WIDTH and 0 <= self.pos.y <= HEIGHT):
            self.alive = False                            

    def draw(self, screen):
        pygame.draw.circle(screen, (255, 255, 255), self.pos, 4 + self.damage * 2)
        pygame.draw.circle(screen, LEVEL_COLORS[self.damage], self.pos, 2 + self.damage * 2)


class Popup:
    """Chu '+xu' bay len roi mo dan khi an duoc xu."""
    def __init__(self, text, pos, font):
        self.image = font.render(text, True, (255, 230, 80))
        self.pos = pygame.Vector2(pos)
        self.life = 1.0

    def update(self, dt):
        self.pos.y -= 60 * dt
        self.life -= dt

    def draw(self, screen):
        self.image.set_alpha(max(0, int(255 * self.life)))
        screen.blit(self.image, self.image.get_rect(center=self.pos))


class Cannon:
    def __init__(self):
        self.pos = pygame.Vector2(WIDTH / 2, HEIGHT - 25)
        self.level = 1
        self.angle = -math.pi / 2
        self.cooldown = 0.0

    def aim(self, mouse):
        dx, dy = mouse[0] - self.pos.x, min(mouse[1] - self.pos.y, -10)  # khong cho ngam xuong dat
        self.angle = math.atan2(dy, dx)

    @property
    def tip(self):
        return self.pos + pygame.Vector2(math.cos(self.angle), math.sin(self.angle)) * 55

    def draw(self, screen):
        color = LEVEL_COLORS[self.level]
        pygame.draw.line(screen, color, self.pos, self.tip, 10 + self.level * 3)
        pygame.draw.circle(screen, (50, 50, 60), self.pos, 28)
        pygame.draw.circle(screen, color, self.pos, 20)

# 4. LOP GAME CHINH

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Ban Ca An Xu")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 30)
        self.big_font = pygame.font.Font(None, 72)
        self.background = make_background().convert()
        Fish.load_images()
        # Chuan bi san danh sach ten ca va ti le xuat hien cho random.choices
        self.kinds = list(FISH_TYPES)
        self.weights = [FISH_TYPES[k]["weight"] for k in self.kinds]
        self.reset()

    def reset(self):
        self.coins = START_COINS
        self.cannon = Cannon()
        self.fishes, self.bullets, self.popups = [], [], []
        self.spawn_timer = 0.0
        self.running = True

    # ---------- xu ly su kien ----------
    def handle_events(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                self.running = False
            elif e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    self.cannon.level = e.key - pygame.K_0
                elif e.key == pygame.K_r and self.game_over:
                    self.reset()
            elif e.type == pygame.MOUSEWHEEL:
                self.cannon.level = min(3, max(1, self.cannon.level + e.y))

    @property
    def game_over(self):
        return self.coins < 1 and not self.bullets

    # ---------- cap nhat logic ----------
    def shoot(self):
        c = self.cannon
        if c.cooldown <= 0 and self.coins >= c.level:
            self.coins -= c.level                          
            self.bullets.append(Bullet(c.tip, c.angle, c.level))
            c.cooldown = SHOOT_DELAY

    def spawn_fish(self, dt):
        self.spawn_timer -= dt
        if self.spawn_timer <= 0 and len(self.fishes) < MAX_FISH:
            kind = random.choices(self.kinds, self.weights)[0]   
            self.fishes.append(Fish(kind))
            self.spawn_timer = SPAWN_DELAY

    def check_hits(self):
        for b in self.bullets:
            for f in self.fishes:
                if f.hp > 0 and f.hitbox.collidepoint(b.pos):
                    f.hp -= b.damage
                    b.alive = False
                    if f.hp <= 0:
                        self.coins += f.reward
                        self.popups.append(Popup(f"+{f.reward}", f.rect.center, self.font))
                    break                                   

    def update(self, dt):
        mouse = pygame.mouse.get_pos()
        self.cannon.aim(mouse)
        self.cannon.cooldown -= dt
        if pygame.mouse.get_pressed()[0]:
            self.shoot()
        self.spawn_fish(dt)
        for obj in self.fishes + self.bullets + self.popups:
            obj.update(dt)
        self.check_hits()
        # Giu lai nhung doi tuong con "song" (list comprehension)
        self.fishes = [f for f in self.fishes if f.hp > 0 and f.visible]
        self.bullets = [b for b in self.bullets if b.alive]
        self.popups = [p for p in self.popups if p.life > 0]

    # ---------- ve man hinh ----------
    def draw(self):
        self.screen.blit(self.background, (0, 0))
        for obj in self.fishes + self.bullets + self.popups:
            obj.draw(self.screen)
        self.cannon.draw(self.screen)
        info = f"Xu: {self.coins}    Sung cap {self.cannon.level} (gia {self.cannon.level} xu/vien)"
        self.screen.blit(self.font.render(info, True, (255, 255, 255)), (15, 12))
        hint = self.font.render("Chuot: ngam/ban | 1-2-3: doi sung | ESC: thoat", True, (200, 230, 255))
        self.screen.blit(hint, (15, HEIGHT - 30))
        if self.game_over:
            text = self.big_font.render("HET XU! Nhan R de choi lai", True, (255, 90, 90))
            self.screen.blit(text, text.get_rect(center=(WIDTH / 2, HEIGHT / 2)))
        pygame.display.flip()

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000               
            self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()


if __name__ == "__main__":
    Game().run()
