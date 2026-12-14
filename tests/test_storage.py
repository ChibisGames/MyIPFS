from hashlib import sha256

from ipfs_node.storage import CHUNK_SIZE, assemble_file, split_file


def test_split_file_and_cid():
    first = b"a" * CHUNK_SIZE
    last = b"abc"
    blocks, manifest = split_file(first + last)

    first_cid = sha256(first).hexdigest()
    last_cid = sha256(last).hexdigest()
    assert manifest["chunks"] == [first_cid, last_cid]
    assert blocks == {first_cid: first, last_cid: last}


def test_assemble_file():
    blocks = {"a": b"Hello", "b": b"!"}
    manifest = {"chunks": ["b", "a", "b"]}

    assert assemble_file(manifest, blocks.get) == b"!Hello!"
