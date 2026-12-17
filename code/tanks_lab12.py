"""Игра «Танки». Лабораторная работа № 12. MVC."""


import random
import pygame

WINDOW_TITLE = "Танки — ЛР 12. MVC"
HUD_HEIGHT = 47


# Размеры игрового окна и сетки
SCREEN_WIDTH, SCREEN_HEIGHT = 640, 480
GRID_SIZE = 40
FPS = 60

# Направления движения
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)
DIRECTIONS = [UP, RIGHT, DOWN, LEFT]

# Цвета
BACKGROUND_COLOR = (25, 28, 32)
GRID_COLOR = (42, 46, 52)
PLAYER_COLOR = (50, 190, 85)
ENEMY_COLOR = (205, 65, 65)
BULLET_COLOR = (255, 220, 70)
BRICK_COLOR = (160, 85, 50)
STEEL_COLOR = (125, 135, 150)
TEXT_COLOR = (240, 240, 240)

# Скорости и игровые параметры
PLAYER_SPEED = 3
ENEMY_SPEED = 2
BULLET_SPEED = 7
TANK_SIZE = 28
BULLET_SIZE = 8
PLAYER_LIVES = 3


class GameObject:
    """Базовый класс игрового объекта."""

    def __init__(self, position, color):
        self.position = position
        self.color = color
        self.rect = pygame.Rect(position, (TANK_SIZE, TANK_SIZE))


class Wall(GameObject):
    """Стена. Кирпичную стену можно разрушить, стальную — нельзя."""

    def __init__(self, position, wall_type="brick"):
        color = BRICK_COLOR if wall_type == "brick" else STEEL_COLOR
        super().__init__(position, color)
        self.wall_type = wall_type
        self.rect = pygame.Rect(position, (GRID_SIZE, GRID_SIZE))

    @property
    def destructible(self):
        return self.wall_type == "brick"


class Tank(GameObject):
    """Базовый класс танка."""

    def __init__(self, position, color, speed):
        super().__init__(position, color)
        self.speed = speed
        self.direction = UP
        self.shoot_cooldown = 0

    def move(self, direction, walls, other_tanks=()):
        """Перемещает танк, если на пути нет препятствий."""
        if direction == (0, 0):
            return

        self.direction = direction
        old_rect = self.rect.copy()
        self.rect.x += direction[0] * self.speed
        self.rect.y += direction[1] * self.speed

        if self._has_collision(walls, other_tanks):
            self.rect = old_rect

    def _has_collision(self, walls, other_tanks=()):
        """Проверяет столкновение с границами, стенами и другими танками."""
        if (self.rect.left < 0 or self.rect.top < 0 or
                self.rect.right > SCREEN_WIDTH or
                self.rect.bottom > SCREEN_HEIGHT):
            return True

        if any(self.rect.colliderect(wall.rect) for wall in walls):
            return True

        return any(self.rect.colliderect(tank.rect) for tank in other_tanks)

    def shoot(self):
        """Создаёт снаряд в направлении танка."""
        if self.shoot_cooldown > 0:
            return None

        self.shoot_cooldown = 25
        center_x, center_y = self.rect.center
        return Bullet((center_x, center_y), self.direction, self.color)

    def update(self):
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1


class Player(Tank):
    """Танк, которым управляет игрок."""

    def __init__(self, position):
        super().__init__(position, PLAYER_COLOR, PLAYER_SPEED)
        self.lives = PLAYER_LIVES
        self.score = 0


class Enemy(Tank):
    """Противник с простым автоматическим движением."""

    def __init__(self, position):
        super().__init__(position, ENEMY_COLOR, ENEMY_SPEED)
        self.direction = DOWN
        self.change_direction_timer = 0

    def update_ai(self, walls, player):
        self.change_direction_timer += 1

        if self.change_direction_timer >= 45:
            self.change_direction_timer = 0
            self.direction = random.choice(DIRECTIONS)

        old_rect = self.rect.copy()
        self.move(self.direction, walls, (player,))
        if self.rect == old_rect:
            self.direction = random.choice(DIRECTIONS)

        # Противник периодически стреляет
        if random.randint(1, 100) <= 2:
            return self.shoot()

        return None


class Bullet:
    """Снаряд игрока или противника."""

    def __init__(self, position, direction, owner_color):
        self.rect = pygame.Rect(
            position[0] - BULLET_SIZE // 2,
            position[1] - BULLET_SIZE // 2,
            BULLET_SIZE, BULLET_SIZE
        )
        self.direction = direction
        self.owner_color = owner_color
        self.alive = True

    def update(self):
        self.rect.x += self.direction[0] * BULLET_SPEED
        self.rect.y += self.direction[1] * BULLET_SPEED

        if not pygame.Rect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT).colliderect(self.rect):
            self.alive = False


def create_walls():
    """Создаёт карту из кирпичных и стальных стен."""
    wall_positions = [
        (120, 120, "brick"), (160, 120, "brick"),
        (400, 120, "brick"), (440, 120, "brick"),
        (240, 240, "steel"), (280, 240, "steel"),
        (360, 320, "brick"), (400, 320, "brick"),
        (80, 360, "brick"), (120, 360, "brick")
    ]
    return [Wall((x, y), wall_type) for x, y, wall_type in wall_positions]


def update_bullets(bullets, walls, player, enemies):
    """Обновляет снаряды и обрабатывает попадания."""
    for bullet in bullets:
        bullet.update()
        if not bullet.alive:
            continue

        hit_wall = next(
            (wall for wall in walls if bullet.rect.colliderect(wall.rect)),
            None
        )
        if hit_wall:
            bullet.alive = False
            if hit_wall.destructible:
                walls.remove(hit_wall)
            continue

        if bullet.owner_color == PLAYER_COLOR:
            hit_enemy = next(
                (enemy for enemy in enemies
                 if bullet.rect.colliderect(enemy.rect)),
                None
            )
            if hit_enemy:
                enemies.remove(hit_enemy)
                player.score += 100
                bullet.alive = False
        elif bullet.rect.colliderect(player.rect):
            player.lives = max(0, player.lives - 1)
            bullet.alive = False

    bullets[:] = [bullet for bullet in bullets if bullet.alive]


class GameModel:
    """Состояние и правила боя."""

    def __init__(self):
        self.restart()

    def restart(self):
        self.player = Player((300, 420))
        self.enemies = [Enemy((80, 40)), Enemy((300, 40)), Enemy((520, 40))]
        self.walls = create_walls()
        self.bullets = []
        self.state = "playing"

    def shoot(self):
        if self.state == "playing":
            bullet = self.player.shoot()
            if bullet is not None:
                self.bullets.append(bullet)

    def step(self, direction):
        if self.state != "playing":
            return
        self.player.move(direction, self.walls, self.enemies)
        self.player.update()
        for enemy in self.enemies:
            bullet = enemy.update_ai(self.walls, self.player)
            if bullet is not None:
                self.bullets.append(bullet)
            enemy.update()
        update_bullets(self.bullets, self.walls, self.player, self.enemies)
        if self.player.lives <= 0:
            self.state = "lose"
        elif not self.enemies:
            self.state = "win"


class GameController:
    """Преобразует ввод Pygame в команды модели."""

    def __init__(self, model, view):
        self.model = model
        self.view = view
        self.clock = pygame.time.Clock()

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False
            if event.key == pygame.K_SPACE:
                self.model.shoot()
            elif event.key == pygame.K_r and self.model.state != "playing":
                self.model.restart()
        return True

    def advance(self, keys):
        bindings = (
            (pygame.K_UP, pygame.K_w, UP), (pygame.K_DOWN, pygame.K_s, DOWN),
            (pygame.K_LEFT, pygame.K_a, LEFT), (pygame.K_RIGHT, pygame.K_d, RIGHT),
        )
        direction = next((d for a, b, d in bindings if keys[a] or keys[b]), (0, 0))
        self.model.step(direction)
        self.view.draw(self.model)

    def run(self):
        while True:
            self.clock.tick(FPS)
            for event in pygame.event.get():
                if not self.handle_event(event):
                    return
            self.advance(pygame.key.get_pressed())


class GameView:
    """Рисует поле и интерфейс из данных модели."""

    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT + HUD_HEIGHT))
        pygame.display.set_caption(WINDOW_TITLE)
        self.font = pygame.font.SysFont("arial", 22)
        self.small_font = pygame.font.SysFont("arial", 16)

    def draw(self, model):
        self.screen.fill(BACKGROUND_COLOR)
        for x in range(0, SCREEN_WIDTH, GRID_SIZE):
            pygame.draw.line(self.screen, GRID_COLOR, (x, 0), (x, SCREEN_HEIGHT))
        for y in range(0, SCREEN_HEIGHT, GRID_SIZE):
            pygame.draw.line(self.screen, GRID_COLOR, (0, y), (SCREEN_WIDTH, y))
        for wall in model.walls:
            self.draw_wall(wall)
        for bullet in model.bullets:
            pygame.draw.rect(self.screen, BULLET_COLOR, bullet.rect)
        self.draw_tank(model.player)
        for enemy in model.enemies:
            self.draw_tank(enemy)
        self.draw_hud(model)
        if model.state in ("win", "lose"):
            result = "ПОБЕДА!" if model.state == "win" else "ПОРАЖЕНИЕ"
            center_panel(self.screen, self.font, (result, "R — новая игра"))
        pygame.display.flip()

    def draw_wall(self, wall):
        pygame.draw.rect(self.screen, wall.color, wall.rect)
        pygame.draw.rect(self.screen, (35, 35, 35), wall.rect, 2)
        if wall.destructible:
            pygame.draw.line(
                self.screen, (220, 145, 95),
                (wall.rect.left, wall.rect.centery), (wall.rect.right, wall.rect.centery), 2,
            )

    def draw_tank(self, tank):
        pygame.draw.rect(self.screen, tank.color, tank.rect, border_radius=5)
        x, y = tank.rect.center
        dx, dy = tank.direction
        pygame.draw.line(self.screen, (20, 20, 20), (x, y), (x + dx * 21, y + dy * 21), 6)

    def draw_hud(self, model):
        y = SCREEN_HEIGHT
        pygame.draw.rect(self.screen, (16, 19, 23), (0, y, SCREEN_WIDTH, HUD_HEIGHT))
        stats = (
            f"Жизни: {model.player.lives}     Очки: {model.player.score}"
            f"     Противники: {len(model.enemies)}"
        )
        hint = "Стрелки / WASD — движение, пробел — выстрел"
        self.screen.blit(self.font.render(stats, True, TEXT_COLOR), (10, y + 2))
        self.screen.blit(self.small_font.render(hint, True, TEXT_COLOR), (10, y + 25))


def center_panel(screen, font, lines):
    overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 175))
    screen.blit(overlay, (0, 0))
    start_y = SCREEN_HEIGHT // 2 - 15 * (len(lines) - 1)
    for index, line in enumerate(lines):
        image = font.render(line, True, TEXT_COLOR)
        center = (SCREEN_WIDTH // 2, start_y + 30 * index)
        screen.blit(image, image.get_rect(center=center))


def main():
    pygame.init()
    try:
        model = GameModel()
        view = GameView()
        GameController(model, view).run()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
