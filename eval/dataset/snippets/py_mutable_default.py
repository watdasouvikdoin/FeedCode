def add_tag(tag: str, tags: list[str] = []) -> list[str]:
    """Return the tag list with `tag` added once."""
    if tag not in tags:
        tags.append(tag)
    return tags


def tags_for(post: dict) -> list[str]:
    result = []
    for tag in post.get("tags", []):
        result = add_tag(tag)
    return result
