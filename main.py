import pygame
import asyncio
import random
import sys

# ---------- 游戏窗口设置 ----------
WIDTH, HEIGHT = 800, 400
FPS = 60

# ---------- 颜色 ----------
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 50, 50)
GREEN = (50, 255, 50)
YELLOW = (255, 255, 0)

# ---------- 玩家参数 ----------
PLAYER_WIDTH = 40
PLAYER_HEIGHT = 60
PLAYER_X = 120
GROUND_Y = 370                 # ← 修改这里：地平线高度（数越大越靠下）
PLAYER_Y_START = GROUND_Y - PLAYER_HEIGHT
GRAVITY = 0.8
JUMP_STRENGTH = -13
MAX_JUMPS = 2                  # 二段跳
MAX_LIVES = 3                  # 最大生命值
INVINCIBLE_FRAMES = 90         # 受伤后无敌帧数 (1.5秒)

# ---------- 障碍物参数 ----------
OBSTACLE_SPEED = 5
ROCK_WIDTH = 40
ROCK_HEIGHT = 40
ROCK_FREQ = 100
BEE_WIDTH = 40
BEE_HEIGHT = 40
BEE_FREQ = 150
BEE_MIN_Y = 120
BEE_MAX_Y = 250

# ---------- 护盾道具参数 ----------
SHIELD_WIDTH = 60              # 护盾显示尺寸（会比玩家大）
SHIELD_HEIGHT = 80
SHIELD_SPEED = 3
SHIELD_FREQ = 300

# ---------- 爱心参数 ----------
HEART_SIZE = 30                # 爱心显示大小

# ==================== 玩家类 ====================
class Player:
    def __init__(self, x):
        self.x = x
        self.y = GROUND_Y - PLAYER_HEIGHT
        self.vel_y = 0
        self.jump_count = 0
        self.width = PLAYER_WIDTH
        self.height = PLAYER_HEIGHT
        self.on_ground = True

        # 加载角色图
        self.img_normal = self.load_image("player1.png", PLAYER_WIDTH, PLAYER_HEIGHT)
        self.img_jump1 = self.load_image("player2.png", PLAYER_WIDTH, PLAYER_HEIGHT)
        self.img_jump2 = self.load_image("player3.png", PLAYER_WIDTH, PLAYER_HEIGHT)

        self.lives = MAX_LIVES
        self.invincible_timer = 0
        self.has_shield = False

        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)

    def load_image(self, filename, w, h):
        try:
            img = pygame.image.load(filename).convert_alpha()
            return pygame.transform.scale(img, (w, h))
        except:
            return None

    def get_current_image(self):
        if self.on_ground:
            return self.img_normal
        elif self.jump_count == 1:
            return self.img_jump1
        else:
            return self.img_jump2

    def jump(self):
        if self.jump_count < MAX_JUMPS:
            self.vel_y = JUMP_STRENGTH
            self.jump_count += 1
            self.on_ground = False

    def take_damage(self):
        if self.invincible_timer > 0:
            return True
        if self.has_shield:
            self.has_shield = False
            self.invincible_timer = INVINCIBLE_FRAMES
            return True
        else:
            self.lives -= 1
            if self.lives <= 0:
                return False
            self.invincible_timer = INVINCIBLE_FRAMES
            return True

    def update(self):
        self.vel_y += GRAVITY
        self.y += self.vel_y
        if self.y >= GROUND_Y - self.height:
            self.y = GROUND_Y - self.height
            self.vel_y = 0
            self.jump_count = 0
            self.on_ground = True
        self.rect.x = self.x
        self.rect.y = self.y
        if self.invincible_timer > 0:
            self.invincible_timer -= 1

    def draw(self, screen):
        img = self.get_current_image()
        if img:
            if self.invincible_timer > 0 and self.invincible_timer % 10 < 5:
                return
            screen.blit(img, (self.x, self.y))
        else:
            pygame.draw.rect(screen, (50, 50, 200), self.rect)

# ==================== 障碍物类 ====================
class Obstacle:
    def __init__(self, x, y, width, height, is_air=False):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.is_air = is_air
        self.speed = OBSTACLE_SPEED
        self.rect = pygame.Rect(self.x, self.y, width, height)
        self.anim_timer = 0
        self.anim_frame = 0

    def update(self):
        self.x -= self.speed
        self.rect.x = self.x
        self.anim_timer += 1
        if self.anim_timer >= 10:
            self.anim_frame = 1 - self.anim_frame
            self.anim_timer = 0

    def get_image(self):
        if self.is_air:
            return bee1_img if self.anim_frame == 0 else bee2_img
        else:
            return rock1_img if self.anim_frame == 0 else rock2_img

    def draw(self, screen):
        img = self.get_image()
        if img:
            screen.blit(img, (self.x, self.y))
        else:
            color = RED if not self.is_air else YELLOW
            pygame.draw.rect(screen, color, self.rect)

    def off_screen(self):
        return self.x + self.width < 0

# ==================== 护盾道具类 ====================
class ShieldItem:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = SHIELD_WIDTH
        self.height = SHIELD_HEIGHT
        self.speed = SHIELD_SPEED
        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)

    def update(self):
        self.x -= self.speed
        self.rect.x = self.x

    def draw(self, screen):
        if shield_img:
            screen.blit(shield_img, (self.x, self.y))
        else:
            pygame.draw.rect(screen, GREEN, self.rect)

    def off_screen(self):
        return self.x + self.width < 0

# ==================== 主游戏循环 ====================
async def main():
    global shield_img, bee1_img, bee2_img, rock1_img, rock2_img
    global heart1_img, heart2_img

    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("二段跳跑酷 - 生命+护盾")
    clock = pygame.time.Clock()

    # 加载背景
    bg_img = None
    try:
        bg_img = pygame.image.load("background.png").convert()
        bg_img = pygame.transform.scale(bg_img, (WIDTH, HEIGHT))
    except:
        pass

    # 加载护盾图，缩放为玩家周围适量大小
    shield_img = None
    try:
        shield_raw = pygame.image.load("shield.png").convert_alpha()
        # 护盾绘制时会动态调整大小，这里先不缩放
        shield_img = shield_raw
    except:
        pass

    # 加载障碍物图片
    bee1_img = bee2_img = rock1_img = rock2_img = None
    try:
        bee1_raw = pygame.image.load("bee1.png").convert_alpha()
        bee1_img = pygame.transform.scale(bee1_raw, (BEE_WIDTH, BEE_HEIGHT))
    except: pass
    try:
        bee2_raw = pygame.image.load("bee2.png").convert_alpha()
        bee2_img = pygame.transform.scale(bee2_raw, (BEE_WIDTH, BEE_HEIGHT))
    except: pass
    try:
        rock1_raw = pygame.image.load("rock1.png").convert_alpha()
        rock1_img = pygame.transform.scale(rock1_raw, (ROCK_WIDTH, ROCK_HEIGHT))
    except: pass
    try:
        rock2_raw = pygame.image.load("rock2.png").convert_alpha()
        rock2_img = pygame.transform.scale(rock2_raw, (ROCK_WIDTH, ROCK_HEIGHT))
    except: pass

    # 加载爱心图片
    heart1_img = heart2_img = None
    try:
        h1 = pygame.image.load("heart1.png").convert_alpha()
        heart1_img = pygame.transform.scale(h1, (HEART_SIZE, HEART_SIZE))
    except: pass
    try:
        h2 = pygame.image.load("heart2.png").convert_alpha()
        heart2_img = pygame.transform.scale(h2, (HEART_SIZE, HEART_SIZE))
    except: pass

    player = Player(PLAYER_X)
    obstacles = []
    shields = []
    frame = 0
    score = 0
    font = pygame.font.SysFont("Arial", 32)

    game_over = False

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    if game_over:
                        player = Player(PLAYER_X)
                        obstacles.clear()
                        shields.clear()
                        frame = 0
                        score = 0
                        game_over = False
                    else:
                        player.jump()
            if event.type == pygame.MOUSEBUTTONDOWN or event.type == pygame.FINGERDOWN:
                if game_over:
                    player = Player(PLAYER_X)
                    obstacles.clear()
                    shields.clear()
                    frame = 0
                    score = 0
                    game_over = False
                else:
                    player.jump()

        if not game_over:
            frame += 1
            if frame % ROCK_FREQ == 0:
                y_pos = GROUND_Y - ROCK_HEIGHT
                obstacles.append(Obstacle(WIDTH, y_pos, ROCK_WIDTH, ROCK_HEIGHT, is_air=False))
            if frame % BEE_FREQ == 0:
                y_pos = random.randint(BEE_MIN_Y, BEE_MAX_Y)
                obstacles.append(Obstacle(WIDTH, y_pos, BEE_WIDTH, BEE_HEIGHT, is_air=True))
            if frame % SHIELD_FREQ == 0:
                y_pos = random.randint(150, 250)
                shields.append(ShieldItem(WIDTH, y_pos))

            player.update()
            for obs in obstacles:
                obs.update()
            for sh in shields:
                sh.update()

            obstacles = [obs for obs in obstacles if not obs.off_screen()]
            shields = [sh for sh in shields if not sh.off_screen()]
            score += 1

            for obs in obstacles:
                if player.rect.colliderect(obs.rect):
                    if not player.take_damage():
                        game_over = True
                    break

            for sh in shields:
                if player.rect.colliderect(sh.rect):
                    player.has_shield = True
                    shields.remove(sh)
                    break

        # 绘制
        if bg_img:
            screen.blit(bg_img, (0, 0))
        else:
            screen.fill(WHITE)

        for obs in obstacles:
            obs.draw(screen)
        for sh in shields:
            sh.draw(screen)
        player.draw(screen)

        # ---- 护盾绘制（罩在玩家外面）----
        if player.has_shield and player.invincible_timer <= 0:
            if shield_img:
                # 根据玩家矩形动态调整护盾大小：比玩家宽高各大 20 像素
                pad = 10
                shield_w = player.width + pad * 2
                shield_h = player.height + pad * 2
                scaled_shield = pygame.transform.scale(shield_img, (shield_w, shield_h))
                shield_rect = scaled_shield.get_rect(center=player.rect.center)
                screen.blit(scaled_shield, shield_rect)
            else:
                # 无图则画一个绿色圆圈表示
                pygame.draw.circle(screen, GREEN, player.rect.center, 40, 3)

        # ---- 生命值爱心绘制（左上角）----
        for i in range(MAX_LIVES):
            if i < player.lives:
                img = heart1_img
            else:
                img = heart2_img
            if img:
                screen.blit(img, (10 + i * (HEART_SIZE + 5), 10))
            else:
                # 降级为文字
                color = RED if i < player.lives else (100,100,100)
                text = font.render("♥", True, color)
                screen.blit(text, (10 + i * 30, 10))

        # 分数（右上角）
        score_text = font.render(f"Score: {score // 10}", True, BLACK)
        score_rect = score_text.get_rect(topright=(WIDTH - 10, 10))
        screen.blit(score_text, score_rect)

        if game_over:
            over_text = font.render("GAME OVER - Tap to Restart", True, BLACK)
            over_rect = over_text.get_rect(center=(WIDTH//2, HEIGHT//2))
            screen.blit(over_text, over_rect)

        pygame.display.flip()
        clock.tick(FPS)
        await asyncio.sleep(0)

asyncio.run(main())