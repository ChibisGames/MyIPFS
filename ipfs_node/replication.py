import os
import socket
from itertools import count

import requests

from ipfs_node.storage import verified

NODE_NAME = os.environ["NODE_NAME"]
IPFS_PEER = os.getenv("IPFS_PEER", "").rstrip("/")
HEADERS = {"X-Replication": "true"}


def discover_peers():
    own = f"http://{NODE_NAME}:5000"
    peers = [IPFS_PEER] if IPFS_PEER and IPFS_PEER != own else []
    for i in count(1):
        name = f"ipfs-node-{i}"
        try:
            socket.gethostbyname(name)
        except socket.gaierror:
            break
        url = f"http://{name}:5000"
        if url != own and url not in peers:
            peers.append(url)
    return peers


def replicate(data, key):
    for url in discover_peers():
        try:
            response = requests.put(
                f"{url}/files", files={"file": ("file", data)}, headers=HEADERS, timeout=10
            )
            if response.status_code == 201 and response.json() == {"cid": key}:
                return True
        except requests.RequestException:
            continue
    return False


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
