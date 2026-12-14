import os

import psycopg
from psycopg.types.json import Jsonb

DATABASE_URL = os.environ["DATABASE_URL"]


def init():
    with psycopg.connect(DATABASE_URL) as db:
        db.execute("CREATE TABLE IF NOT EXISTS blocks (cid TEXT PRIMARY KEY, data BYTEA NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS manifests (cid TEXT PRIMARY KEY, data JSONB NOT NULL)")


def read(db, kind, key):
    if kind == "blocks":
        row = db.execute("SELECT data FROM blocks WHERE cid = %s", (key,)).fetchone()
    else:
        row = db.execute("SELECT data FROM manifests WHERE cid = %s", (key,)).fetchone()
    return row[0] if row else None


def save(db, kind, key, value):
    if kind == "blocks":
        db.execute("INSERT INTO blocks VALUES (%s, %s) ON CONFLICT DO NOTHING", (key, value))
    else:
        db.execute("INSERT INTO manifests VALUES (%s, %s) ON CONFLICT DO NOTHING", (key, Jsonb(value)))


def save_file(blocks, key, manifest):
    with psycopg.connect(DATABASE_URL) as db:
        for block_id in sorted(blocks):
            save(db, "blocks", block_id, blocks[block_id])
        save(db, "manifests", key, manifest)
