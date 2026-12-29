def solve(payload):
    left = top = row_height = 0
    positions = []
    for width, height in payload["sizes"]:
        if left + width > payload["width"]:
            top += row_height
            left = row_height = 0
        positions.append([left, top])
        left += width
        row_height = max(row_height, height)
    return positions
