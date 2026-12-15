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
def nodes(request):
    project = f"ipfs-test-{uuid4().hex}"
    env = dict(os.environ, NODE1_PORT="0", NODE2_PORT="0", NODE3_PORT="0")

    def compose(*args):
        return subprocess.check_output(
            ["docker", "compose", "-p", project, "-f", "compose.yaml", *args],
            cwd=Path(__file__).resolve().parents[1], env=env, text=True
        ).strip()

    try:
        names = [f"ipfs-node-{i}" for i in range(1, request.param + 1)]
        compose("up", "--build", "-d", *names)
        urls = ["http://" + compose("port", name, "5000") for name in names]
        for url in urls:
            wait_for_node(url)
        yield urls, compose
    finally:
        compose("down", "-v")


@pytest.mark.parametrize("nodes", [2], indirect=True)
def test_replication(nodes):
    (first, second), compose = nodes
    container = compose("ps", "-q", "ipfs-node-1")
    data = os.urandom(1024 * 1024 + 1)

    response = requests.put(f"{first}/files", files={"file": ("test.bin", data)}, timeout=30)
    assert response.status_code == 201
    cid = response.json()["cid"]

    subprocess.run(["docker", "stop", container], check=True)

    response = requests.get(f"{second}/files/{cid}", timeout=30)
    assert response.status_code == 200
    assert response.content == data


@pytest.mark.parametrize("nodes", [3], indirect=True)
@pytest.mark.parametrize("stopped", [1, 2, 3])
def test_distribution(nodes, stopped):
    urls, compose = nodes
    data = os.urandom(6 * 256 * 1024)
    response = requests.put(urls[0] + "/files", files={"file": ("file", data)}, timeout=30)
    assert response.status_code == 201
    cid = response.json()["cid"]

    # Проверяем локальные записи до скачивания, пока кеш пуст.
    chunks = requests.get(f"{urls[0]}/manifests/{cid}", timeout=5).json()["chunks"]
    assert len(set(chunks)) == 6
    for i, url in enumerate(urls):
        manifest = requests.get(f"{url}/manifests/{cid}", headers={"X-Replication": "true"}, timeout=5)
        assert manifest.json() == {"chunks": chunks}
        rows = compose("exec", "-T", f"postgres-{i+1}", "psql", "-U", "postgres",
                       "-d", "ipfs", "-Atc", "SELECT cid FROM blocks")
        expected = {key for j, key in enumerate(chunks) if i in (j % 3, (j + 1) % 3)}
        assert set(rows.splitlines()) == expected

    # Получаем недостающие блоки с оставшейся ноды и проверяем кеш.
    compose("stop", f"ipfs-node-{stopped}")
    reader = urls[1] if stopped == 1 else urls[0]
    response = requests.get(f"{reader}/files/{cid}", timeout=30)
    assert response.status_code == 200
    assert response.content == data
    cached = requests.get(f"{reader}/files/{cid}", headers={"X-Replication": "true"}, timeout=5)
    assert cached.content == data
