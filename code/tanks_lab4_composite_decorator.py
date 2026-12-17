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
SHIELD_COLOR = (70, 170, 255)

# Скорости и игровые параметры
PLAYER_SPEED = 3
ENEMY_SPEED = 2
BULLET_SPEED = 7
TANK_SIZE = 28
BULLET_SIZE = 8
PLAYER_LIVES = 3
SHIELD_DURATION = 300  # 5 секунд при 60 FPS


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


# ПАТТЕРН COMPOSITE (КОМПОНОВЩИК)
class WallGroup:
    """Составной объект, объединяющий стены и другие группы стен."""

    def __init__(self, name):
        self.name = name
        self.children = []

    def add(self, component):
        self.children.append(component)

    def remove(self, component):
        """Удаляет стену из текущей или вложенной группы."""
        if component in self.children:
            self.children.remove(component)
            return True
        for child in self.children:
            if isinstance(child, WallGroup) and child.remove(component):
                return True
        return False

    def __iter__(self):
        """Рекурсивно возвращает все стены из дерева компонентов."""
        for child in self.children:
            if isinstance(child, WallGroup):
                yield from child
            else:
                yield child

    def __len__(self):
        return sum(1 for _ in self)

    def draw(self, surface):
        for wall in self:
            wall.draw(surface)


class Tank(GameObject):
    """Базовый класс танка."""

    def __init__(self, position, color, speed):
        super().__init__(position, color)
        self.speed = speed
        self.direction = UP
        self.shoot_cooldown = 0

    def move(self, direction, walls, other_tanks=()):
        if direction == (0, 0):
            return
        self.direction = direction
        old_rect = self.rect.copy()
        self.rect.x += direction[0] * self.speed
        self.rect.y += direction[1] * self.speed
        if self._has_collision(walls, other_tanks):
            self.rect = old_rect

    def _has_collision(self, walls, other_tanks=()):
        if (self.rect.left < 0 or self.rect.top < 0 or
                self.rect.right > SCREEN_WIDTH or
                self.rect.bottom > SCREEN_HEIGHT):
            return True
        if any(self.rect.colliderect(wall.rect) for wall in walls):
            return True
        return any(self.rect.colliderect(tank.rect) for tank in other_tanks)

    def shoot(self):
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


# ПАТТЕРН DECORATOR (ДЕКОРАТОР)
class PlayerDecorator:
    """Базовый декоратор: оборачивает игрока и передаёт ему вызовы."""

    def __init__(self, wrapped):
        self._wrapped = wrapped

    def __getattr__(self, name):
        return getattr(self._wrapped, name)

    def __setattr__(self, name, value):
        if name == "_wrapped" or name.startswith("_"):
            object.__setattr__(self, name, value)
        else:
            setattr(self._wrapped, name, value)


class ShieldDecorator(PlayerDecorator):
    """Добавляет игроку временный защитный щит без изменения класса Player."""

    def __init__(self, wrapped):
        super().__init__(wrapped)
        self._shield_timer = 0

    def activate_shield(self):
        self._shield_timer = SHIELD_DURATION

    def update(self):
        self._wrapped.update()
        if self._shield_timer > 0:
            self._shield_timer -= 1

    def take_damage(self):
        if self._shield_timer <= 0:
            self._wrapped.lives -= 1

    def draw(self, surface):
        self._wrapped.draw(surface)
        if self._shield_timer > 0:
            pygame.draw.circle(
                surface, SHIELD_COLOR, self._wrapped.rect.center,
                TANK_SIZE, 3
            )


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
    """Создаёт составную карту из вложенных групп стен."""
    map_group = WallGroup("Карта")
    north_group = WallGroup("Северная часть")
    center_group = WallGroup("Центральная часть")
    south_group = WallGroup("Южная часть")

    north_group.add(Wall((120, 120), "brick"))
    north_group.add(Wall((160, 120), "brick"))
    north_group.add(Wall((400, 120), "brick"))
    north_group.add(Wall((440, 120), "brick"))

    center_group.add(Wall((240, 240), "steel"))
    center_group.add(Wall((280, 240), "steel"))

    south_group.add(Wall((360, 320), "brick"))
    south_group.add(Wall((400, 320), "brick"))
    south_group.add(Wall((80, 360), "brick"))
    south_group.add(Wall((120, 360), "brick"))

    map_group.add(north_group)
    map_group.add(center_group)
    map_group.add(south_group)
    return map_group


def handle_events(player, bullets):
    """Обрабатывает события, включая активацию щита клавишей E."""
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
            if event.key == pygame.K_e:
                player.activate_shield()
    return True


def update_bullets(bullets, walls, player, enemies):
    """Обновляет снаряды и обрабатывает попадания."""
    for bullet in bullets:
        bullet.update()
        if not bullet.alive:
            continue

        hit_wall = next(
            (wall for wall in walls if bullet.rect.colliderect(wall.rect)), None
        )
        if hit_wall:
            bullet.alive = False
            if hit_wall.destructible:
                walls.remove(hit_wall)
            continue

        if bullet.owner_color == PLAYER_COLOR:
            hit_enemy = next(
                (enemy for enemy in enemies
                 if bullet.rect.colliderect(enemy.rect)), None
            )
            if hit_enemy:
                enemies.remove(hit_enemy)
                player.score += 100
                bullet.alive = False
        elif bullet.rect.colliderect(player.rect):
            player.take_damage()
            bullet.alive = False

    bullets[:] = [bullet for bullet in bullets if bullet.alive]


def draw_game(screen, font, player, enemies, walls, bullets, game_state):
    screen.fill(BACKGROUND_COLOR)

    for x in range(0, SCREEN_WIDTH, GRID_SIZE):
        pygame.draw.line(screen, GRID_COLOR, (x, 0), (x, SCREEN_HEIGHT))
    for y in range(0, SCREEN_HEIGHT, GRID_SIZE):
        pygame.draw.line(screen, GRID_COLOR, (0, y), (SCREEN_WIDTH, y))

    walls.draw(screen)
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


def create_player():
    """Создаёт игрока и расширяет его возможности декоратором щита."""
    return ShieldDecorator(Player((300, 420)))


def create_enemies():
    return [Enemy((80, 40)), Enemy((300, 40)), Enemy((520, 40))]


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Танки — Composite и Decorator")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 22)

    player = create_player()
    enemies = create_enemies()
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
                        player = create_player()
                        enemies = create_enemies()
                        walls = create_walls()
                        bullets = []
                        game_state = "playing"

        draw_game(screen, font, player, enemies, walls, bullets, game_state)

    pygame.quit()


if __name__ == "__main__":
    main()
