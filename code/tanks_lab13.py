"""Игра «Танки». Лабораторная работа № 13. CQRS."""


import random

from dataclasses import dataclass, replace

import pygame

WINDOW_TITLE = "Танки — ЛР 13. CQRS"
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


def update_bullets(game, commands):
    """Обновляет снаряды и обрабатывает попадания."""
    bullets, walls = game.bullets, game.walls
    player, enemies = game.player, game.enemies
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
                commands.destroy_wall(game, hit_wall)
            continue

        if bullet.owner_color == PLAYER_COLOR:
            hit_enemy = next(
                (enemy for enemy in enemies
                 if bullet.rect.colliderect(enemy.rect)),
                None
            )
            if hit_enemy:
                commands.destroy_enemy(game, hit_enemy)
                bullet.alive = False
        elif bullet.rect.colliderect(player.rect):
            commands.hit_player(game)
            bullet.alive = False

    bullets[:] = [bullet for bullet in bullets if bullet.alive]


@dataclass(frozen=True)
class BattleEvent:
    kind: str
    value: int = 0


@dataclass(frozen=True)
class BattleReadModel:
    lives: int = 0
    points: int = 0
    enemies: int = 0
    walls_broken: int = 0
    matches_finished: int = 0
    best: int = 0


class BattleProjection:
    """Применяет события записи к модели для чтения."""

    def __init__(self):
        self.model = BattleReadModel()

    def apply(self, event):
        model = self.model
        if event.kind == "started":
            self.model = BattleReadModel(
                lives=PLAYER_LIVES, enemies=event.value,
                matches_finished=model.matches_finished, best=model.best,
            )
        elif event.kind == "enemy_destroyed":
            self.model = replace(model, points=event.value, enemies=model.enemies - 1)
        elif event.kind == "wall_destroyed":
            self.model = replace(model, walls_broken=model.walls_broken + 1)
        elif event.kind == "player_hit":
            self.model = replace(model, lives=event.value)
        elif event.kind == "finished":
            self.model = replace(
                model, best=max(model.best, event.value),
                matches_finished=model.matches_finished + 1,
            )


class BattleCommands:
    """Сторона записи. Меняет объекты боя и сообщает о совершённых изменениях."""

    def __init__(self, publish):
        self.publish = publish

    def start(self, game):
        game.player = Player((300, 420))
        game.enemies = [Enemy((80, 40)), Enemy((300, 40)), Enemy((520, 40))]
        game.walls = create_walls()
        game.bullets = []
        game.state = "playing"
        self.publish(BattleEvent("started", len(game.enemies)))

    def destroy_wall(self, game, wall):
        game.walls.remove(wall)
        self.publish(BattleEvent("wall_destroyed"))

    def destroy_enemy(self, game, enemy):
        game.enemies.remove(enemy)
        game.player.score += 100
        self.publish(BattleEvent("enemy_destroyed", game.player.score))

    def hit_player(self, game):
        game.player.lives = max(0, game.player.lives - 1)
        self.publish(BattleEvent("player_hit", game.player.lives))

    def finish(self, game, state):
        if game.state == "playing":
            game.state = state
            self.publish(BattleEvent("finished", game.player.score))


class BattleQueries:
    """Возвращает только неизменяемые данные проекции."""

    def __init__(self, projection):
        self.projection = projection

    def statistics(self):
        return self.projection.model


class Game:
    def __init__(self):
        projection = BattleProjection()
        self.commands = BattleCommands(projection.apply)
        self.queries = BattleQueries(projection)
        self.restart()

    def restart(self):
        self.show_details = False
        self.commands.start(self)

    @property
    def hint(self):
        data = self.queries.statistics()
        if self.show_details:
            return (f"Разбито стен: {data.walls_broken}     Боёв окончено: "
                    f"{data.matches_finished}     Рекорд: {data.best}")
        return "Стрелки / WASD — ход, пробел — огонь, Tab — статистика"

    def key_down(self, key):
        if key == pygame.K_TAB:
            self.show_details = not self.show_details
        elif self.state == "playing" and key == pygame.K_SPACE:
            bullet = self.player.shoot()
            if bullet is not None:
                self.bullets.append(bullet)
        elif self.state != "playing" and key == pygame.K_r:
            self.restart()

    def step(self, keys):
        if self.state != "playing":
            return
        self.player.handle_keys(keys, self.walls, self.enemies)
        self.player.update()
        for enemy in self.enemies:
            bullet = enemy.update_ai(self.walls, self.player)
            if bullet is not None:
                self.bullets.append(bullet)
            enemy.update()

        update_bullets(self, self.commands)
        if self.player.lives <= 0:
            self.commands.finish(self, "lose")
        elif not self.enemies:
            self.commands.finish(self, "win")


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
    data = game.queries.statistics()
    stats = (
        f"Жизни: {data.lives}     Очки: {data.points}"
        f"     Противники: {data.enemies}"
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
