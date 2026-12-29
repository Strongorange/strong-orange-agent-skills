from math import exp
from random import Random

# 시계를 쓸 수 없어 배치 횟수로 CPU 시간을 제한
STEP_LIMIT = 100_000
START_HEAT = 0.6
WASTE_WEIGHT = 1


def solve(payload):
    sheet_width = payload["width"]
    sizes = payload["sizes"]
    if not sizes:
        return []
    widths = [width for width, _ in sizes]
    heights = [height for _, height in sizes]
    lower_bound = find_lower_bound(sheet_width, widths, heights)
    sort_keys = (
        lambda item: (-heights[item], -widths[item]),
        lambda item: (-widths[item], -heights[item]),
        lambda item: (-widths[item] * heights[item], -widths[item]),
        lambda item: (-widths[item] - heights[item], -widths[item]),
    )
    starts = []
    for sort_key in sort_keys:
        queue = PriorityQueue(sorted(range(len(sizes)), key=sort_key), widths, heights, sheet_width)
        starts.append((*pack(queue, lower_bound), queue))
    best_height, cost, best_placements, queue = min(starts, key=lambda start: start[:2])

    generator = Random(7)
    count = len(sizes)
    rounds = STEP_LIMIT // count
    for turn in range(rounds):
        if best_height == lower_bound:
            break
        first = generator.randrange(count)
        second = generator.randrange(count)
        if not queue.swap(first, second):
            continue
        height, next_cost, placements = pack(queue, lower_bound)
        if height < best_height:
            best_height = height
            best_placements = placements
        temperature = START_HEAT * (1 - turn / rounds) + 0.01
        if next_cost <= cost or generator.random() < exp((cost - next_cost) / temperature):
            cost = next_cost
        else:
            queue.swap(first, second)

    positions = [None] * count
    for item, left, top in best_placements:
        positions[item] = [left, top]
    return positions


def find_lower_bound(sheet_width, widths, heights):
    area = sum(width * height for width, height in zip(widths, heights))
    wide_total = sum(height for width, height in zip(widths, heights) if width * 2 > sheet_width)
    return max(-(-area // sheet_width), max(heights), wide_total)


class PriorityQueue:
    """우선순위를 비트 위치로 둔 이미지 목록. 가장 낮은 비트가 가장 먼저 놓을 이미지."""

    def __init__(self, order, widths, heights, sheet_width):
        self.order = list(order)
        self.widths = widths
        self.heights = heights
        self.same_width = [0] * (sheet_width + 1)
        self.fitting = [0] * (sheet_width + 1)
        self.same_height = {}
        for rank, item in enumerate(self.order):
            bit = 1 << rank
            self.same_width[widths[item]] |= bit
            self.same_height[heights[item]] = self.same_height.get(heights[item], 0) | bit
        mask = 0
        for width, same in enumerate(self.same_width):
            mask |= same
            self.fitting[width] = mask

    def swap(self, first, second):
        order = self.order
        first_item, second_item = order[first], order[second]
        first_width, second_width = self.widths[first_item], self.widths[second_item]
        first_height, second_height = self.heights[first_item], self.heights[second_item]
        if first_width == second_width and first_height == second_height:
            return False
        order[first], order[second] = second_item, first_item
        bits = 1 << first | 1 << second
        if first_width != second_width:
            self.same_width[first_width] ^= bits
            self.same_width[second_width] ^= bits
            fitting = self.fitting
            for width in range(min(first_width, second_width), max(first_width, second_width)):
                fitting[width] ^= bits
        if first_height != second_height:
            self.same_height[first_height] ^= bits
            self.same_height[second_height] ^= bits
        return True


def pack(queue, target_height):
    order, widths, heights = queue.order, queue.widths, queue.heights
    same_width, fitting, same_height = queue.same_width, queue.fitting, queue.same_height
    remaining = (1 << len(order)) - 1
    # 양쪽 벽을 목표 높이로 두면 맨 위에 딱 맞는 이미지를 먼저 고름
    wall = 1 << 40
    tops = [wall, 0, wall]
    spans = [0, len(fitting) - 1, 0]
    lefts = [0, 0, len(fitting) - 1]
    placements = []
    sheet_height = 0
    waste = 0
    while remaining:
        low = min(tops)
        slot = tops.index(low)
        span = spans[slot]
        left_top = tops[slot - 1]
        right_top = tops[slot + 1]
        candidates = same_width[span] & remaining
        if not candidates:
            candidates = fitting[span] & remaining
            if not candidates:
                raised = left_top if left_top < right_top else right_top
                waste += (raised - low) * span
                if left_top == raised:
                    spans[slot - 1] += span
                    if right_top == raised:
                        spans[slot - 1] += spans[slot + 1]
                        del tops[slot:slot + 2], spans[slot:slot + 2], lefts[slot:slot + 2]
                    else:
                        del tops[slot], spans[slot], lefts[slot]
                else:
                    spans[slot + 1] += span
                    lefts[slot + 1] = lefts[slot]
                    del tops[slot], spans[slot], lefts[slot]
                continue
        left_rise = (target_height if left_top == wall else left_top) - low
        right_rise = (target_height if right_top == wall else right_top) - low
        on_left = left_top >= right_top
        if on_left:
            chosen = candidates & same_height.get(left_rise, 0)
            if not chosen:
                chosen = candidates & same_height.get(right_rise, 0)
                if chosen:
                    on_left = False
        else:
            chosen = candidates & same_height.get(right_rise, 0)
            if not chosen:
                chosen = candidates & same_height.get(left_rise, 0)
                if chosen:
                    on_left = True
        if not chosen:
            chosen = candidates
        bit = chosen & -chosen
        remaining ^= bit
        item = order[bit.bit_length() - 1]
        width = widths[item]
        top = low + heights[item]
        if top > sheet_height:
            sheet_height = top
        left = lefts[slot]
        if width == span:
            placements.append((item, left, low))
            tops[slot] = top
            if right_top == top:
                spans[slot] += spans[slot + 1]
                del tops[slot + 1], spans[slot + 1], lefts[slot + 1]
            if left_top == top:
                spans[slot - 1] += spans[slot]
                del tops[slot], spans[slot], lefts[slot]
        elif on_left:
            placements.append((item, left, low))
            spans[slot] = span - width
            lefts[slot] = left + width
            if left_top == top:
                spans[slot - 1] += width
            else:
                tops.insert(slot, top)
                spans.insert(slot, width)
                lefts.insert(slot, left)
        else:
            left += span - width
            placements.append((item, left, low))
            spans[slot] = span - width
            if right_top == top:
                spans[slot + 1] += width
                lefts[slot + 1] = left
            else:
                tops.insert(slot + 1, top)
                spans.insert(slot + 1, width)
                lefts.insert(slot + 1, left)
    cost = sheet_height + WASTE_WEIGHT * waste / (len(fitting) - 1)
    return sheet_height, cost, placements
