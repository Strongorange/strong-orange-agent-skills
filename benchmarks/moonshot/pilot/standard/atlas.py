from itertools import accumulate
from operator import or_
from random import Random

# 시계를 읽을 수 없어 배치 단계 수로 CPU 사용량을 제한
STEP_BUDGET = 120_000
SETUP_DIVISOR = 12
UPRIGHT_SHARE = 0.4
TURNED_SHARE = 0.2
RULE_CHANGE_RATE = 0.25
PEAK_MOVE_RATE = 0.2
WALL = 1 << 40
IGNORE_WALL_HEIGHT = 1
IGNORE_GAP_WIDTH = 2
PREFER_LOW_WALL = 4


def place_in_order(order, sizes, sheet_width, height_limit, waste_limit, rule):
    """가장 낮은 틈부터 채운 배치와 점수, 쓴 단계 수. 한도를 넘으면 배치는 None."""
    width_masks = [0] * (sheet_width + 1)
    height_masks = {}
    bit = 1
    for image in order:
        width, height = sizes[image]
        width_masks[width] |= bit
        height_masks[height] = height_masks.get(height, 0) | bit
        bit <<= 1
    fitting_masks = list(accumulate(width_masks, or_))
    remaining = bit - 1
    prefer_low_wall = rule & PREFER_LOW_WALL != 0
    lefts = [0, 0, sheet_width]
    tops = [WALL, 0, WALL]
    placed = []
    waste = steps = highest = 0
    while remaining:
        steps += 1
        floor = min(tops)
        index = tops.index(floor)
        left = lefts[index]
        gap = lefts[index + 1] - left
        left_wall = tops[index - 1] - floor
        right_wall = tops[index + 1] - floor
        candidates = remaining & fitting_masks[gap]
        if not candidates:
            rise = left_wall if left_wall < right_wall else right_wall
            waste += gap * rise
            if waste > waste_limit:
                return None, highest, steps
            if left_wall == right_wall:
                del lefts[index:index + 2], tops[index:index + 2]
            elif left_wall < right_wall:
                del lefts[index], tops[index]
            else:
                del lefts[index + 1], tops[index]
                tops[index] = floor + rise
            continue
        left_match = height_masks.get(left_wall, 0)
        right_match = height_masks.get(right_wall, 0)
        exact = 0 if rule & IGNORE_GAP_WIDTH else candidates & width_masks[gap]
        if exact:
            chosen = exact & (left_match | right_match) or exact
        elif rule & IGNORE_WALL_HEIGHT:
            chosen = candidates
        else:
            chosen = candidates & (left_match | right_match) or candidates
        chosen &= -chosen
        remaining ^= chosen
        image = order[chosen.bit_length() - 1]
        width, height = sizes[image]
        top = floor + height
        if top > highest:
            if top > height_limit:
                return None, top, steps
            highest = top
        if width == gap:
            placed.append((image, left, floor))
            tops[index] = top
            if height == right_wall:
                del lefts[index + 1], tops[index + 1]
            if height == left_wall:
                del lefts[index], tops[index]
        elif height == left_wall or (height != right_wall and (left_wall >= right_wall) != prefer_low_wall):
            placed.append((image, left, floor))
            if height == left_wall:
                lefts[index] = left + width
            else:
                lefts.insert(index + 1, left + width)
                tops.insert(index, top)
        else:
            start = left + gap - width
            placed.append((image, start, floor))
            if height == right_wall:
                lefts[index + 1] = start
            else:
                lefts.insert(index + 1, start)
                tops.insert(index + 1, top)
    # 높이가 같으면 이미지 사이에 갇힌 빈칸이 적은 배치를 우선
    return placed, highest + waste / (sheet_width * highest), steps


def search(sizes, sheet_width, goal, budget, generator, order, rule):
    """높이가 goal 이하가 되거나 budget 을 다 쓸 때까지 순서와 규칙을 바꿔 봄."""
    count = len(sizes)
    area = sum(width * height for width, height in sizes)
    # 용지가 넓을수록 폭별 비트를 만드는 준비 비용이 커짐
    setup_steps = 10 + sheet_width // SETUP_DIVISOR
    placed, score, steps = place_in_order(order, sizes, sheet_width, WALL, WALL * WALL, rule)
    used_steps = steps + setup_steps
    while int(score) > goal and used_steps < budget:
        trial = order[:]
        trial_rule = rule
        if generator.random() < RULE_CHANGE_RATE:
            trial_rule ^= 1 << int(generator.random() * 3)
        else:
            source = int(generator.random() * count)
            target = int(generator.random() * count)
            if generator.random() < PEAK_MOVE_RATE:
                peak = max(placed, key=lambda item: item[2] + sizes[item[0]][1])[0]
                source = order.index(peak)
                target = int(generator.random() * (source + 1))
            if sizes[order[source]] == sizes[order[target]]:
                used_steps += 1
                continue
            if generator.random() < 0.5:
                trial[source], trial[target] = trial[target], trial[source]
            else:
                trial.insert(target, trial.pop(source))
        trial_placed, trial_score, steps = place_in_order(
            trial, sizes, sheet_width, score, score * sheet_width - area, trial_rule
        )
        used_steps += steps + setup_steps
        if trial_placed is not None and trial_score <= score:
            order, rule, placed, score = trial, trial_rule, trial_placed, trial_score
    return placed, int(score), used_steps, order, rule


def initial_order(sizes, sheet_width):
    images = range(len(sizes))
    orders = [
        sorted(images, key=lambda image: (-sizes[image][0], -sizes[image][1])),
        sorted(images, key=lambda image: (-sizes[image][1], -sizes[image][0])),
        sorted(images, key=lambda image: -sizes[image][0] * sizes[image][1]),
        sorted(images, key=lambda image: -sum(sizes[image])),
    ]
    return min(orders, key=lambda order: place_in_order(order, sizes, sheet_width, WALL, WALL * WALL, 0)[1])


def solve(payload):
    sheet_width = payload["width"]
    sizes = [tuple(size) for size in payload["sizes"]]
    if not sizes:
        return []
    area = sum(width * height for width, height in sizes)
    lower_bound = max(
        -(-area // sheet_width),
        max(height for _, height in sizes),
        sum(height for width, height in sizes if 2 * width > sheet_width),
    )
    generator = Random(20)
    best, best_height, used_steps, order, rule = search(
        sizes, sheet_width, lower_bound, STEP_BUDGET * UPRIGHT_SHARE,
        generator, initial_order(sizes, sheet_width), 0,
    )

    # 가로세로를 바꿔 높이를 1씩 줄이면 길쭉한 이미지에서 더 촘촘한 배치가 나옴
    turned = [(height, width) for width, height in sizes]
    turned_order = initial_order(turned, best_height)
    turned_rule = 0
    turned_limit = used_steps + STEP_BUDGET * TURNED_SHARE
    while best_height > lower_bound and used_steps < turned_limit:
        placed, extent, steps, turned_order, turned_rule = search(
            turned, best_height - 1, sheet_width, turned_limit - used_steps, generator, turned_order, turned_rule
        )
        used_steps += steps
        if extent <= sheet_width:
            best = [(image, left, top) for image, top, left in placed]
            best_height = max(top + sizes[image][1] for image, _, top in best)
            turned_limit = STEP_BUDGET
            order = None

    if order and best_height > lower_bound:
        best = search(sizes, sheet_width, lower_bound, STEP_BUDGET - used_steps, generator, order, rule)[0]
    positions = [None] * len(sizes)
    for image, left, top in best:
        positions[image] = [left, top]
    return positions
