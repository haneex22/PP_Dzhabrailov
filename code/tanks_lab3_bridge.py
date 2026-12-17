import random
import pygame
from abc import ABC, abstractmethod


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

    def draw(self, surface):
        pygame.draw.rect(surface, self.color, self.rect, border_radius=5)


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

    def draw(self, surface):
        pygame.draw.rect(surface, self.color, self.rect)
        pygame.draw.rect(surface, (35, 35, 35), self.rect, 2)
        if self.destructible:
            pygame.draw.line(
                surface, (220, 145, 95),
                (self.rect.left, self.rect.centery),
                (self.rect.right, self.rect.centery), 2
            )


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

    def draw(self, surface):
        super().draw(surface)
        center = self.rect.center
        barrel_end = (
            center[0] + self.direction[0] * 21,
            center[1] + self.direction[1] * 21
        )
        pygame.draw.line(surface, (20, 20, 20), center, barrel_end, 6)


class Player(Tank):
    """Танк, которым управляет игрок."""

    def __init__(self, position):
        super().__init__(position, PLAYER_COLOR, PLAYER_SPEED)
        self.lives = PLAYER_LIVES
        self.score = 0

    def handle_keys(self, keys, walls, enemies):
        direction = (0, 0)

        if keys[pygame.K_UP] or keys[pygame.K_w]:
            direction = UP
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
            direction = DOWN
        elif keys[pygame.K_LEFT] or keys[pygame.K_a]:
            direction = LEFT
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            direction = RIGHT

        self.move(direction, walls, enemies)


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

    def draw(self, surface):
        pygame.draw.rect(surface, BULLET_COLOR, self.rect)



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


def create_enemies():
    """Создаёт группу противников."""
    return [
        Enemy((80, 40)),
        Enemy((300, 40)),
        Enemy((520, 40))
    ]


def handle_events(player, bullets):
    """Обрабатывает закрытие окна, выход и выстрел игрока."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False
            if event.key == pygame.K_SPACE:
                bullet = player.shoot()
                if bullet:
                    bullets.append(bullet)
    return True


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
            player.lives -= 1
            bullet.alive = False

    bullets[:] = [bullet for bullet in bullets if bullet.alive]


def draw_game(screen, font, player, enemies, walls, bullets, game_state):
    """Отрисовывает игровое поле и информационную строку."""
    screen.fill(BACKGROUND_COLOR)

    # Лёгкая сетка игрового поля
    for x in range(0, SCREEN_WIDTH, GRID_SIZE):
        pygame.draw.line(screen, GRID_COLOR, (x, 0), (x, SCREEN_HEIGHT))
    for y in range(0, SCREEN_HEIGHT, GRID_SIZE):
        pygame.draw.line(screen, GRID_COLOR, (0, y), (SCREEN_WIDTH, y))

    for wall in walls:
        wall.draw(screen)
    for bullet in bullets:
        bullet.draw(screen)
    player.draw(screen)
    for enemy in enemies:
        enemy.draw(screen)

    info = font.render(
        f"Lives: {player.lives}    Score: {player.score}    Enemies: {len(enemies)}",
        True, TEXT_COLOR
    )
    screen.blit(info, (10, SCREEN_HEIGHT - 28))

    if game_state in ("win", "lose"):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 175))
        screen.blit(overlay, (0, 0))

        message = "ПОБЕДА! Нажмите R для новой игры" if game_state == "win" else \
                  "ПОРАЖЕНИЕ! Нажмите R для новой игры"
        text = font.render(message, True, TEXT_COLOR)
        screen.blit(text, text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)))

    pygame.display.flip()



# ---------- Implementor: интерфейс игровой платформы ----------
class GamePlatform(ABC):
    """Абстракция платформенных операций."""

    @abstractmethod
    def open(self): ...

    @abstractmethod
    def poll_commands(self): ...

    @abstractmethod
    def get_player_direction(self): ...

    @abstractmethod
    def draw_frame(self, player, enemies, walls, bullets, game_state): ...

    @abstractmethod
    def wait(self): ...

    @abstractmethod
    def close(self): ...


# ---------- ConcreteImplementor: Pygame ----------
class PygamePlatform(GamePlatform):
    """Реализация интерфейса платформы средствами Pygame."""

    def open(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Танки — Bridge pattern")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 22)

    def poll_commands(self):
        commands = []
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                commands.append("quit")
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    commands.append("quit")
                elif event.key == pygame.K_SPACE:
                    commands.append("shoot")
                elif event.key == pygame.K_r:
                    commands.append("restart")
        return commands

    def get_player_direction(self):
        keys = pygame.key.get_pressed()
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            return UP
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            return DOWN
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            return LEFT
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            return RIGHT
        return (0, 0)

    def draw_frame(self, player, enemies, walls, bullets, game_state):
        draw_game(self.screen, self.font, player, enemies, walls, bullets, game_state)

    def wait(self):
        self.clock.tick(FPS)

    def close(self):
        pygame.quit()


# ---------- Abstraction: игровая логика ----------
class TankGame:
    """Игровой цикл и правила, работающие через GamePlatform."""

    def __init__(self, platform: GamePlatform):
        self.platform = platform
        self.platform.open()
        self.reset()

    def reset(self):
        self.player = Player((300, 420))
        self.enemies = create_enemies()
        self.walls = create_walls()
        self.bullets = []
        self.game_state = "playing"

    def _apply_commands(self, commands):
        for command in commands:
            if command == "quit":
                return False
            if command == "shoot" and self.game_state == "playing":
                bullet = self.player.shoot()
                if bullet:
                    self.bullets.append(bullet)
            elif command == "restart" and self.game_state in ("win", "lose"):
                self.reset()
        return True

    def _update(self):
        if self.game_state != "playing":
            return

        direction = self.platform.get_player_direction()
        self.player.move(direction, self.walls, self.enemies)
        self.player.update()

        for enemy in self.enemies:
            enemy_bullet = enemy.update_ai(self.walls, self.player)
            if enemy_bullet:
                self.bullets.append(enemy_bullet)
            enemy.update()

        update_bullets(self.bullets, self.walls, self.player, self.enemies)

        if self.player.lives <= 0:
            self.game_state = "lose"
        elif not self.enemies:
            self.game_state = "win"

    def run(self):
        running = True
        while running:
            running = self._apply_commands(self.platform.poll_commands())
            if running:
                self._update()
                self.platform.draw_frame(
                    self.player, self.enemies, self.walls,
                    self.bullets, self.game_state
                )
                self.platform.wait()
        self.platform.close()


if __name__ == "__main__":
    TankGame(PygamePlatform()).run()
