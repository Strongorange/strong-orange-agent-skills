from collections import Counter


def solve(payload):
    counts = []
    for start, end, minimum in payload["queries"]:
        frequency = Counter(visitor for timestamp, visitor in payload["events"]
                            if start <= timestamp < end)
        counts.append(sum(total >= minimum for total in frequency.values()))
    return counts
