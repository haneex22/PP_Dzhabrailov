"""Игра «Танки». Лабораторная работа № 7. Команда и Итератор."""


import random

from abc import ABC, abstractmethod

import pygame

WINDOW_TITLE = "Танки — ЛР 7. Команда и Итератор"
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


class Command(ABC):
    @abstractmethod
    def execute(self, game):
        """Выполняет игровое действие."""


class MoveCommand(Command):
    def __init__(self, direction):
        self.direction = direction

    def execute(self, game):
        game.player.move(self.direction, game.walls, game.enemies)


class FireCommand(Command):
    def execute(self, game):
        bullet = game.player.shoot()
        if bullet is not None:
            game.bullets.append(bullet)


class SelectTargetCommand(Command):
    def execute(self, game):
        game.next_target()


class PlayerControls:
    def __init__(self):
        self.moves = (
            ((pygame.K_UP, pygame.K_w), MoveCommand(UP)),
            ((pygame.K_DOWN, pygame.K_s), MoveCommand(DOWN)),
            ((pygame.K_LEFT, pygame.K_a), MoveCommand(LEFT)),
            ((pygame.K_RIGHT, pygame.K_d), MoveCommand(RIGHT)),
        )
        self.actions = {pygame.K_SPACE: FireCommand(), pygame.K_TAB: SelectTargetCommand()}

    def for_key(self, key):
        return self.actions.get(key)

    def for_held_keys(self, keys):
        return next(
            (command for bindings, command in self.moves if any(keys[key] for key in bindings)),
            None,
        )


class EnemyIterator:
    def __init__(self, roster):
        self.roster = roster
        self.snapshot = iter(tuple(roster.members))

    def __iter__(self):
        return self

    def __next__(self):
        for enemy in self.snapshot:
            if enemy in self.roster:
                return enemy
        raise StopIteration


class EnemyRoster:
    def __init__(self, enemies):
        self.members = list(enemies)

    def __iter__(self):
        return EnemyIterator(self)

    def __len__(self):
        return len(self.members)

    def __contains__(self, enemy):
        return enemy in self.members

    def remove(self, enemy):
        self.members.remove(enemy)


class Game:
    hint = "Стрелки / WASD — ход, пробел — огонь, Tab — цель"

    def __init__(self):
        self.controls = PlayerControls()
        self.restart()

    def restart(self):
        self.player = Player((300, 420))
        self.enemies = EnemyRoster(
            Enemy(position) for position in ((80, 40), (300, 40), (520, 40))
        )
        self.target = None
        self.targets = iter(self.enemies)
        self.walls = create_walls()
        self.bullets = []
        self.state = "playing"

    def key_down(self, key):
        if self.state == "playing":
            command = self.controls.for_key(key)
            if command is not None:
                command.execute(self)
        elif key == pygame.K_r:
            self.restart()

    def next_target(self):
        self.target = next(self.targets, None)
        if self.target is None and self.enemies:
            self.targets = iter(self.enemies)
            self.target = next(self.targets, None)

    def step(self, keys):
        if self.state != "playing":
            return
        move = self.controls.for_held_keys(keys)
        if move is not None:
            move.execute(self)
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


def draw_field(screen, game):
    """Отрисовывает игровое поле."""
    player, enemies = game.player, game.enemies
    walls, bullets = game.walls, game.bullets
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
    if game.target is not None and game.target in enemies:
        rect = game.target.rect.inflate(10, 10)
        pygame.draw.rect(screen, (255, 215, 83), rect, 2, border_radius=4)


def center_panel(screen, font, lines):
    overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 175))
    screen.blit(overlay, (0, 0))
    start_y = SCREEN_HEIGHT // 2 - 15 * (len(lines) - 1)
    for index, line in enumerate(lines):
        image = font.render(line, True, TEXT_COLOR)
        center = (SCREEN_WIDTH // 2, start_y + 30 * index)
        screen.blit(image, image.get_rect(center=center))


def draw_game(screen, font, small_font, game):
    draw_field(screen, game)
    bar = pygame.Rect(0, SCREEN_HEIGHT, SCREEN_WIDTH, HUD_HEIGHT)
    panel = pygame.Surface(bar.size, pygame.SRCALPHA)
    panel.fill((16, 19, 23, 218))
    screen.blit(panel, bar)
    stats = (
        f"Жизни: {game.player.lives}     Очки: {game.player.score}"
        f"     Противники: {len(game.enemies)}"
    )
    screen.blit(font.render(stats, True, TEXT_COLOR), (10, bar.top + 2))
    screen.blit(small_font.render(game.hint, True, TEXT_COLOR), (10, bar.top + 25))
    if game.state in ("win", "lose"):
        result = "ПОБЕДА!" if game.state == "win" else "ПОРАЖЕНИЕ"
        center_panel(screen, font, (result, "R — новая игра", game.hint))
    pygame.display.flip()


def main():
    pygame.init()
    try:
        screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT + HUD_HEIGHT))
        pygame.display.set_caption(WINDOW_TITLE)
        clock = pygame.time.Clock()
        font = pygame.font.SysFont("arial", 22)
        small_font = pygame.font.SysFont("arial", 16)
        game = Game()
        while True:
            clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return
                    game.key_down(event.key)
            game.step(pygame.key.get_pressed())
            draw_game(screen, font, small_font, game)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
