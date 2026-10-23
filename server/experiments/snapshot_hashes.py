import hashlib


def snapshot_hash_matches(path, digest):
    if not path.is_file():
        return False
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() == digest:
        return True

    # Frozen snapshots can record either checkout's line endings for text inputs.
    lf = content.replace(b'\r\n', b'\n')
    crlf = lf.replace(b'\n', b'\r\n')
    return any(hashlib.sha256(data).hexdigest() == digest for data in (lf, crlf))
