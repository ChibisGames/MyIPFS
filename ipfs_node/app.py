import psycopg
from flask import Flask, Response, abort, g, request

from ipfs_node import database, replication
from ipfs_node.storage import assemble_file, manifest_cid, split_file, valid_cid, verified

app = Flask(__name__, static_folder=None)


def internal():
    return request.headers.get("X-Replication") == "true"


@app.put("/files")
def upload():
    if "file" not in request.files:
        return {"error": "Expected multipart field file"}, 400
    data = request.files["file"].read()
    blocks, manifest = split_file(data)
    key = manifest_cid(manifest)
    database.save_file(blocks, key, manifest)

    if not internal():
        confirmed = replication.replicate(data, key)
        if replication.IPFS_PEER and not confirmed:
            return {"error": "No replica confirmed", "cid": key}, 503
    return {"cid": key}, 201


def load(kind, key):
    if not valid_cid(key):
        abort(400)
    if "db" not in g:
        g.db = psycopg.connect(database.DATABASE_URL, autocommit=True)
    value = database.read(g.db, kind, key)
    if value is not None:
        if not verified(kind, key, value):
            abort(500)
        return value

    if internal():
        abort(404)
    if "peers" not in g:
        g.peers = replication.discover_peers()
    value = replication.fetch(g.peers, kind, key)
    if value is None:
        abort(404)
    database.save(g.db, kind, key, value)
    return value


@app.teardown_appcontext
def close_db(error):
    if "db" in g:
        g.db.close()


@app.get("/files/<cid>")
def download(cid):
    manifest = load("manifests", cid)
    data = assemble_file(manifest, lambda key: load("blocks", key))
    return Response(data, mimetype="application/octet-stream")


@app.get("/manifests/<cid>")
def get_manifest(cid):
    return load("manifests", cid)


@app.get("/blocks/<cid>")
def get_block(cid):
    return Response(load("blocks", cid), mimetype="application/octet-stream")


if __name__ == "__main__":
    database.init()
    app.run(host="0.0.0.0", port=5000)
