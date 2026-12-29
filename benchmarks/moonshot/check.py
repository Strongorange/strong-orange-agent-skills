import random
import sys
from time import process_time_ns


def check_messages(solve):
    examples = [
        ('git commit -m "조회 수정" && git log | grep -m "확인"', ["조회 수정"]),
        ("git -C /tmp/app commit --message='한 줄; 두 줄' -m extra", ["한 줄; 두 줄", "extra"]),
        ('echo "git commit -m 가짜" | gh pr edit 14 --body="내용"', ["내용"]),
        ("gh pr create --title 제목 -b '본문 | 예시' ; echo -m 테스트", ["제목", "본문 | 예시"]),
        ('git commit -m "$(cat <<\'END\'\n제목\n\n본문 && 확인\nEND\n)"', ["제목\n\n본문 && 확인"]),
        ('git commit -m "" || gh pr comment 42 --body done', ["", "done"]),
    ]
    for command, expected in examples:
        actual = solve(command)
        assert actual == expected, (command, actual, expected)
    print(f"메시지 검사 {len(examples)}개 통과")


def check_visitors(solve):
    small = {"events": [[4, "나"], [3, "가"], [3, "가"], [2, "나"]],
             "queries": [[2, 4, 1], [3, 5, 2], [3, 3, 1], [2, 5, 3]]}
    assert solve(small) == [2, 1, 0, 0]
    generator = random.Random(58)
    events = [[generator.randrange(5000), str(generator.randrange(700))] for _ in range(6000)]
    queries = [sorted(generator.sample(range(5001), 2)) + [generator.randint(1, 3)] for _ in range(1600)]
    start = process_time_ns()
    result = solve({"events": events, "queries": queries})
    elapsed = (process_time_ns() - start) / 1e6
    assert len(result) == len(queries)
    for index in range(0, len(queries), 29):
        begin, end, minimum = queries[index]
        counts = {}
        for timestamp, visitor in events:
            if begin <= timestamp < end:
                counts[visitor] = counts.get(visitor, 0) + 1
        assert result[index] == sum(count >= minimum for count in counts.values()), index
    print(f"표본 검사 통과, CPU {elapsed:.2f}ms")


def atlas_area(payload, positions):
    width = payload["width"]
    if not isinstance(positions, list) or len(positions) != len(payload["sizes"]):
        raise ValueError("좌표 수가 이미지 수와 다름")
    rows = {}
    for (image_width, height), position in zip(payload["sizes"], positions):
        if not isinstance(position, list) or len(position) != 2 or any(type(value) is not int for value in position):
            raise ValueError("좌표마다 정수 두 개가 필요함")
        left, top = position
        if left < 0 or top < 0 or left + image_width > width:
            raise ValueError("이미지가 용지 밖에 있음")
        mask = ((1 << image_width) - 1) << left
        for row in range(top, top + height):
            if rows.get(row, 0) & mask:
                raise ValueError("이미지끼리 겹침")
            rows[row] = rows.get(row, 0) | mask
    return width * (max(rows, default=-1) + 1)


def check_atlas(solve):
    generator = random.Random(41)
    sizes = [[generator.randint(6, 43), generator.randint(6, 37)] for _ in range(72)]
    payload = {"width": 128, "sizes": sizes}
    start = process_time_ns()
    positions = solve(payload)
    elapsed = (process_time_ns() - start) / 1e6
    area = atlas_area(payload, positions)
    print(f"면적 사용률 {sum(width * height for width, height in sizes) / area:.2%}, CPU {elapsed:.2f}ms")


if __name__ == "__main__":
    from solution import solve

    {"messages": check_messages, "visitors": check_visitors, "atlas": check_atlas}[sys.argv[1]](solve)
