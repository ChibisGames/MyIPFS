import json
import os
import socket
from itertools import count

import requests

from ipfs_node.storage import distribute, verified

NODE_NAME = os.environ["NODE_NAME"]
IPFS_PEER = os.getenv("IPFS_PEER", "").rstrip("/")
OWN = f"http://{NODE_NAME}:5000"
HEADERS = {"X-Replication": "true"}


def discover_peers():
    missing = 0
    peers = [IPFS_PEER] if IPFS_PEER and IPFS_PEER != OWN else []
    for i in count(1):
        name = f"ipfs-node-{i}"
        try:
            socket.gethostbyname(name)
        except socket.gaierror:
            # Одна нода может быть выключена между двумя работающими.
            missing += 1
            if missing == 2:
                break
            continue
        missing = 0
        url = f"http://{name}:5000"
        if url != OWN and url not in peers:
            peers.append(url)
    return peers


def send_batch(url, key, manifest, blocks):
    # CID блока служит именем поля multipart.
    # Манифест передаём даже без блоков.
    files = {"manifest": ("manifest.json", json.dumps(manifest))}
    files.update({cid: ("block", data) for cid, data in blocks.items()})
    try:
        response = requests.put(
            f"{url}/files", files=files, headers={**HEADERS, "X-Manifest-CID": key}, timeout=10
        )
        return response.status_code == 201 and response.json() == {"cid": key}
    except requests.RequestException:
        return False


def send_part(url, key, manifest, blocks):
    # Ограничиваем размер запроса 64 блоками.
    keys = list(blocks)
    if not keys:
        return send_batch(url, key, manifest, {})
    for start in range(0, len(keys), 64):
        batch = {cid: blocks[cid] for cid in keys[start:start + 64]}
        if not send_batch(url, key, manifest, batch):
            return False
    return True


def replicate(blocks, key, manifest):
    peers = discover_peers()
    while peers:
        parts = distribute(blocks, sorted([OWN, *peers]))
        failed = [url for url in peers if not send_part(url, key, manifest, parts[url])]
        if not failed:
            return parts[OWN], True
        # Перераспределяем блоки только между оставшимися нодами.
        peers = [url for url in peers if url not in failed]
    return blocks, False


def fetch(peers, kind, key):
    for url in peers:
        try:
            response = requests.get(f"{url}/{kind}/{key}", headers=HEADERS, timeout=5)
            if response.status_code != 200:
                continue
            value = response.content if kind == "blocks" else response.json()
            if verified(kind, key, value):
                return value
        except requests.RequestException:
            continue
    return None
