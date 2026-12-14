import os

import requests
from flask import Flask, Response, request, send_file

app = Flask(__name__, static_folder=None)
NODE = os.environ["IPFS_NODE"]


@app.get("/")
def index():
    return send_file("index.html")


@app.put("/files")
def upload():
    if "file" not in request.files:
        return {"error": "Выберите файл"}, 400

    file = request.files["file"]
    response = requests.put(
        f"{NODE}/files",
        files={"file": (file.filename, file.stream)},
        timeout=30,
    )
    return response.json(), response.status_code


@app.get("/files/<cid>")
def download(cid):
    response = requests.get(f"{NODE}/files/{cid}", timeout=30)
    return Response(response.content, response.status_code,
                    content_type=response.headers.get("Content-Type"))


@app.errorhandler(requests.RequestException)
def node_error(error):
    return {"error": "Не удалось получить ответ от IPFS-ноды"}, 502


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
