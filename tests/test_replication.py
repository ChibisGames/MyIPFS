import os
import subprocess
import time
from pathlib import Path
from uuid import uuid4

import pytest
import requests


def wait_for_node(url):
    # Flask отвечает 400 на некорректный CID, когда нода готова.
    for _ in range(30):
        try:
            if requests.get(f"{url}/files/invalid", timeout=2).status_code == 400:
                return
        except requests.RequestException:
            pass
        time.sleep(1)
    pytest.fail(f"Нода {url} не запустилась")


@pytest.fixture
def nodes():
    project = f"ipfs-test-{uuid4().hex}"
    env = dict(os.environ, NODE1_PORT="0", NODE2_PORT="0")

    def compose(*args):
        return subprocess.check_output(
            ["docker", "compose", "-p", project, "-f", "compose.yaml", *args],
            cwd=Path(__file__).resolve().parents[1], env=env, text=True
        ).strip()

    try:
        compose("up", "--build", "-d", "ipfs-node-1", "ipfs-node-2")
        first = "http://" + compose("port", "ipfs-node-1", "5000")
        second = "http://" + compose("port", "ipfs-node-2", "5000")
        wait_for_node(first)
        wait_for_node(second)
        yield first, second, compose("ps", "-q", "ipfs-node-1")
    finally:
        compose("down", "-v")


def test_replication(nodes):
    first, second, container = nodes
    data = os.urandom(1024 * 1024 + 1)

    response = requests.put(f"{first}/files", files={"file": ("test.bin", data)}, timeout=30)
    assert response.status_code == 201
    cid = response.json()["cid"]

    subprocess.run(["docker", "stop", container], check=True)

    response = requests.get(f"{second}/files/{cid}", timeout=30)
    assert response.status_code == 200
    assert response.content == data
