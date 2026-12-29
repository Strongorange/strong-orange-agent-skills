from bisect import bisect_left
from operator import itemgetter


def solve(payload):
    events = sorted(payload["events"], key=itemgetter(0))
    queries = payload["queries"]
    timestamps = [event[0] for event in events]
    visitors = [event[1] for event in events]
    end_times = [query[1] for query in queries]

    # 사용자마다 최근 1~3번째 방문 위치에만 그 순번을 기록. 순번 N인 위치가 구간 안에 있으면 N번 이상 방문.
    # 위치 0은 이전 방문이 없다는 표시라 실제 방문은 1부터 시작.
    recency_ranks = bytearray(len(events) + 1)
    previous_positions = [0] * (len(events) + 1)
    latest_positions = {}
    rank_totals = [0, 0, 0, 0]
    counts = [0] * len(queries)
    added = 0

    for query_index in sorted(range(len(queries)), key=end_times.__getitem__):
        start, end, minimum = queries[query_index]
        stop = bisect_left(timestamps, end, added)
        if added < stop:
            for position, visitor in enumerate(visitors[added:stop], added + 1):
                second = latest_positions.get(visitor, 0)
                if second:
                    third = previous_positions[second]
                    if third:
                        fourth = previous_positions[third]
                        if fourth:
                            recency_ranks[fourth] = 0
                        else:
                            rank_totals[3] += 1
                        recency_ranks[third] = 3
                    else:
                        rank_totals[2] += 1
                    recency_ranks[second] = 2
                    previous_positions[position] = second
                recency_ranks[position] = 1
                latest_positions[visitor] = position
            rank_totals[1] = len(latest_positions)
            added = stop

        # 구간과 구간 앞쪽 중 짧은 쪽만 세어 긴 구간의 비용을 줄임.
        first = bisect_left(timestamps, start, 0, stop) + 1
        if first * 2 > stop:
            counts[query_index] = recency_ranks.count(minimum, first, stop + 1)
        else:
            counts[query_index] = rank_totals[minimum] - recency_ranks.count(minimum, 1, first)
    return counts
