import random
import pygame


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


class EnemyProxy:
    """Заместитель противника с отложенным созданием реального объекта."""

    ACTIVATION_DISTANCE = 260

    def __init__(self, position):
        self.position = position
        self._placeholder_rect = pygame.Rect(position, (TANK_SIZE, TANK_SIZE))
        self._real_enemy = None

    @property
    def rect(self):
        # До активации используется лёгкая прямоугольная область заместителя.
        if self._real_enemy is not None:
            return self._real_enemy.rect
        return self._placeholder_rect

    @property
    def is_loaded(self):
        return self._real_enemy is not None

    def _load_real_enemy(self):
        """Создаёт настоящий Enemy только при необходимости."""
        if self._real_enemy is None:
            self._real_enemy = Enemy(self.position)
        return self._real_enemy

    def update_ai(self, walls, player):
        """Контролирует доступ к ИИ: активирует врага рядом с игроком."""
        dx = self.rect.centerx - player.rect.centerx
        dy = self.rect.centery - player.rect.centery
        distance_squared = dx * dx + dy * dy

        if not self.is_loaded and distance_squared > self.ACTIVATION_DISTANCE ** 2:
            return None

        return self._load_real_enemy().update_ai(walls, player)

    def update(self):
        if self._real_enemy is not None:
            self._real_enemy.update()

    def draw(self, surface):
        if self._real_enemy is not None:
            self._real_enemy.draw(surface)
            return

        # Пока настоящий объект не создан, заместитель рисует упрощённый танк.
        pygame.draw.rect(surface, ENEMY_COLOR, self._placeholder_rect, border_radius=5)
        center = self._placeholder_rect.center
        pygame.draw.line(
            surface, (20, 20, 20), center,
            (center[0], center[1] + 21), 6
        )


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


def main():
    """Основная функция игры."""
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Танки")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 22)

    player = Player((300, 420))
    enemies = [
        EnemyProxy((80, 40)),
        EnemyProxy((300, 40)),
        EnemyProxy((520, 40))
    ]
    walls = create_walls()
    bullets = []
    game_state = "playing"

    running = True
    while running:
        clock.tick(FPS)

        if game_state == "playing":
            running = handle_events(player, bullets)

            keys = pygame.key.get_pressed()
            player.handle_keys(keys, walls, enemies)
            player.update()

            for enemy in enemies:
                enemy_bullet = enemy.update_ai(walls, player)
                if enemy_bullet:
                    bullets.append(enemy_bullet)
                enemy.update()

            update_bullets(bullets, walls, player, enemies)

            if player.lives <= 0:
                game_state = "lose"
            elif not enemies:
                game_state = "win"
        else:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_r:
                        player = Player((300, 420))
                        enemies = [
                            EnemyProxy((80, 40)),
                            EnemyProxy((300, 40)),
                            EnemyProxy((520, 40))
                        ]
                        walls = create_walls()
                        bullets = []
                        game_state = "playing"

        draw_game(screen, font, player, enemies, walls, bullets, game_state)

    pygame.quit()


if __name__ == "__main__":
    main()
