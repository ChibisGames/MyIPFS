import hashlib
import json
import re

CHUNK_SIZE = 256 * 1024


def cid(data):
    return hashlib.sha256(data).hexdigest()


def valid_cid(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def manifest_cid(manifest):
    raw = json.dumps(manifest, sort_keys=True, separators=(",", ":"))
    return cid(raw.encode())


def split_file(data):
    blocks = {}
    chunks = []
    for start in range(0, len(data), CHUNK_SIZE):
        block = data[start:start + CHUNK_SIZE]
        key = cid(block)
        blocks[key] = block
        chunks.append(key)
    return blocks, {"chunks": chunks}


def distribute(blocks, nodes):
    # Назначаем каждый уникальный блок двум соседним нодам по кругу,
    # более сложную структуру мб потом.
    parts = {node: {} for node in nodes}
    for i, (key, block) in enumerate(blocks.items()):
        for offset in (0, 1):
            node = nodes[(i + offset) % len(nodes)]
            parts[node][key] = block
    return parts


def assemble_file(manifest, get_block):
    return b"".join(get_block(key) for key in manifest["chunks"])


def verified(kind, key, value):
    if kind == "blocks":
        return cid(value) == key
    return (
        isinstance(value, dict)
        and set(value) == {"chunks"}
        and isinstance(value["chunks"], list)
        and all(valid_cid(item) for item in value["chunks"])
        and manifest_cid(value) == key
    )
