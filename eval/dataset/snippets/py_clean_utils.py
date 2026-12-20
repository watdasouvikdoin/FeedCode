from collections.abc import Iterable


def chunked(items: Iterable[int], size: int) -> list[list[int]]:
    """Split items into consecutive lists of at most `size` elements."""
    if size < 1:
        raise ValueError("size must be at least 1")
    chunks: list[list[int]] = []
    current: list[int] = []
    for item in items:
        current.append(item)
        if len(current) == size:
            chunks.append(current)
            current = []
    if current:
        chunks.append(current)
    return chunks
