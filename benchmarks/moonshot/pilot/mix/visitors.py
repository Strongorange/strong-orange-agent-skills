from bisect import bisect_left
from collections import Counter
from itertools import accumulate, repeat
from operator import itemgetter

PREFIX_BITS_LIMIT = 32 * 1024 * 1024 * 8


def solve(payload):
    events = payload["events"]
    queries = payload["queries"]
    if not events or not queries:
        return [0] * len(queries)

    ordered = sorted(events, key=itemgetter(0))
    timestamps = list(map(itemgetter(0), ordered))
    visitors = list(map(itemgetter(1), ordered))
    visits = Counter(visitors)
    starts = list(map(bisect_left, repeat(timestamps), map(itemgetter(0), queries)))
    ends = list(map(bisect_left, repeat(timestamps), map(itemgetter(1), queries)))
    minimums = list(map(itemgetter(2), queries))

    # 사용자마다 칸 하나를 주고, 방문 수가 최소 횟수 이상일 때만 칸의 맨 위 비트가 켜지게 폭을 잡음
    flag_shift = max(2, (max(visits.values()) - 1).bit_length())
    field_width = flag_shift + 1
    # 누적합 전체가 메모리 제한을 넘지 않게 사용자를 나눠 계산
    group_size = max(1, PREFIX_BITS_LIMIT // (len(events) * field_width))
    names = list(visits)
    totals = [0] * len(queries)
    for first in range(0, len(names), group_size):
        group = names[first:first + group_size]
        units = {name: 1 << shift for name, shift in zip(group, range(0, len(group) * field_width, field_width))}
        prefixes = list(accumulate(map(units.get, visitors, repeat(0)), initial=0))
        ones = ((1 << len(group) * field_width) - 1) // ((1 << field_width) - 1)
        flags = ones << flag_shift
        biases = [flags - ones * minimum for minimum in range(4)]
        counts = [
            (prefixes[end] - prefixes[start] + biases[minimum] & flags).bit_count()
            for start, end, minimum in zip(starts, ends, minimums)
        ]
        totals = counts if len(group) == len(names) else [total + count for total, count in zip(totals, counts)]
    return totals
