"""Лабораторная № 4: эволюционный поиск композиции плаката."""

import random


SIZE = 24
POPULATION_SIZE = 30
BUDGET = 1200
PALETTE = (
    (246, 239, 222),  # фон
    (31, 70, 82),     # тёмный прямоугольник
    (223, 98, 72),     # коралловый круг
    (234, 189, 77),    # жёлтая полоса
    (71, 124, 137),    # голубой круг
    (35, 48, 62),      # нижний акцент
)
SHAPES = ("rect", "circle", "rect", "circle", "rect")
LENGTHS = (4, 3, 4, 3, 4)
OFFSETS = (0, 4, 7, 11, 14)

# Координаты подобраны заранее; алгоритмы получают только изображение на сетке.
TARGET = (2, 3, 13, 18, 17, 8, 6, 6, 16, 15, 4,
          8, 8, 3, 17, 15, 4, 7)


def normalize(genome):
    """Не допускаем нулевых размеров и выхода координат за сетку."""
    values = list(genome)
    for offset, kind in zip(OFFSETS, SHAPES):
        values[offset] = max(0, min(SIZE - 1, values[offset]))
        values[offset + 1] = max(0, min(SIZE - 1, values[offset + 1]))
        if kind == "rect":
            values[offset + 2] = max(1, min(SIZE, values[offset + 2]))
            values[offset + 3] = max(1, min(SIZE, values[offset + 3]))
        else:
            values[offset + 2] = max(1, min(SIZE // 2, values[offset + 2]))
    return tuple(values)


def random_genome(rng):
    genome = []
    for kind in SHAPES:
        if kind == "rect":
            genome.extend((rng.randrange(SIZE), rng.randrange(SIZE),
                           rng.randint(3, SIZE - 3), rng.randint(3, SIZE - 3)))
        else:
            genome.extend((rng.randrange(SIZE), rng.randrange(SIZE),
                           rng.randint(2, SIZE // 3)))
    return tuple(genome)


def render(genome):
    """Рисуем пять слоёв на сетке; каждый пиксель хранит номер цвета."""
    pixels = [0] * (SIZE * SIZE)
    for color, (offset, kind) in enumerate(zip(OFFSETS, SHAPES), start=1):
        x, y, a = genome[offset:offset + 3]
        if kind == "rect":
            b = genome[offset + 3]
            for row in range(y, min(y + b, SIZE)):
                start = row * SIZE
                for col in range(x, min(x + a, SIZE)):
                    pixels[start + col] = color
        else:
            left, right = max(0, x - a), min(SIZE, x + a + 1)
            top, bottom = max(0, y - a), min(SIZE, y + a + 1)
            for row in range(top, bottom):
                start = row * SIZE
                for col in range(left, right):
                    if (col - x) ** 2 + (row - y) ** 2 <= a * a:
                        pixels[start + col] = color
    return pixels


TARGET_PIXELS = render(TARGET)
COLOR_COST = [[sum((a - b) ** 2 for a, b in zip(first, second)) /
               (3 * 255 ** 2) for second in PALETTE] for first in PALETTE]


def score_parts(genome):
    """Средняя ошибка цвета и доля несовпавших горизонтальных/вертикальных границ."""
    pixels = render(genome)
    color = sum(COLOR_COST[a][b] for a, b in zip(pixels, TARGET_PIXELS)) / len(pixels)
    different_edges = 0
    edge_count = 2 * SIZE * (SIZE - 1)
    for row in range(SIZE):
        for col in range(SIZE):
            i = row * SIZE + col
            if col + 1 < SIZE:
                different_edges += ((pixels[i] != pixels[i + 1]) !=
                                    (TARGET_PIXELS[i] != TARGET_PIXELS[i + 1]))
            if row + 1 < SIZE:
                different_edges += ((pixels[i] != pixels[i + SIZE]) !=
                                    (TARGET_PIXELS[i] != TARGET_PIXELS[i + SIZE]))
    return color, different_edges / edge_count


def fitness(genome):
    color, edges = score_parts(genome)
    return 0.75 * color + 0.25 * edges


def tournament(population, rng):
    return min(rng.sample(population, 3), key=lambda item: item[1])[0]


def make_child(first, second, rng):
    """Берём целые фигуры от родителей, затем меняем отдельные параметры."""
    child = []
    for offset, length in zip(OFFSETS, LENGTHS):
        parent = first if rng.random() < 0.5 else second
        child.extend(parent[offset:offset + length])
    for i in range(len(child)):
        if rng.random() < 0.16:
            child[i] += rng.choice((-4, -3, -2, -1, 1, 2, 3, 4))
    return normalize(child)


def local_step(genome, rng):
    """Одна оценка соседней композиции, учитываемая в общем бюджете."""
    candidate = list(genome)
    i = rng.randrange(len(candidate))
    candidate[i] += rng.choice((-2, -1, 1, 2))
    return normalize(candidate)


def run(seed, memetic=False):
    rng = random.Random(seed)
    population = [(genome, fitness(genome))
                  for genome in (random_genome(rng) for _ in range(POPULATION_SIZE))]
    evaluations = POPULATION_SIZE
    best = min(population, key=lambda item: item[1])
    history = [(evaluations, best[1])]

    while evaluations < BUDGET:
        first = tournament(population, rng)
        second = tournament(population, rng)
        child = make_child(first, second, rng)
        value = fitness(child)
        evaluations += 1

        if memetic and evaluations < BUDGET and rng.random() < 0.6:
            neighbor = local_step(child, rng)
            neighbor_value = fitness(neighbor)
            evaluations += 1
            if neighbor_value < value:
                child, value = neighbor, neighbor_value

        worst = max(range(len(population)), key=lambda i: population[i][1])
        if value < population[worst][1]:
            population[worst] = (child, value)
        if value < best[1]:
            best = (child, value)
        history.append((evaluations, best[1]))

    return best[0], best[1], history


def svg_poster(genome, title="Плакат"):
    """Тот же порядок фигур в векторном изображении для демонстрации."""
    scale = 16
    background = PALETTE[0]
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="384" height="384" '
             f'viewBox="0 0 {SIZE * scale} {SIZE * scale}">',
             f'<title>{title}</title>',
             f'<rect width="384" height="384" fill="rgb{background}"/>']
    for color, (offset, kind) in enumerate(zip(OFFSETS, SHAPES), start=1):
        x, y, a = genome[offset:offset + 3]
        fill = f'rgb{PALETTE[color]}'
        if kind == "rect":
            b = genome[offset + 3]
            lines.append(f'<rect x="{x * scale}" y="{y * scale}" '
                         f'width="{a * scale}" height="{b * scale}" fill="{fill}"/>')
        else:
            lines.append(f'<circle cx="{(x + 0.5) * scale}" cy="{(y + 0.5) * scale}" '
                         f'r="{a * scale}" fill="{fill}"/>')
    lines.append('</svg>')
    return '\n'.join(lines) + '\n'
