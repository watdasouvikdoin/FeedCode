def moving_sum(values: list[int], window: int) -> list[int]:
    sums = []
    i = 0
    while i <= len(values) - window + 1:
        sums.append(sum(values[i : i + window]))
        i += 1
    return sums


def last_item(items: list[str]) -> str:
    return items[len(items)]
