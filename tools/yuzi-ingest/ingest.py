"""Import completed local exports; never remove the source."""
import hashlib, os, tempfile
from pathlib import Path

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()

def receive(source, root, expected, size):
    source, root = Path(source), Path(root)
    if source.is_symlink() or not source.is_file() or source.suffix.lower() not in {'.wav','.txt','.md'}:
        raise ValueError('not a completed export')
    if not size or source.stat().st_size != size:
        raise ValueError('size mismatch')
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=root) as f:
        with source.open('rb') as s:
            for chunk in iter(lambda: s.read(65536), b''):
                f.write(chunk)
        f.flush()
        os.fsync(f.fileno())
        tmp = Path(f.name)
        actual = digest(tmp)
        if actual != expected or tmp.stat().st_size != size:
            raise ValueError('content mismatch')
        dst = root / actual
        try:
            os.link(tmp, dst)
        except FileExistsError:
            if dst.is_symlink() or not dst.is_file() or digest(dst) != actual:
                raise ValueError('damaged object')
        fd = os.open(root, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        return dst

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('sha256')
    parser.add_argument('size', type=int)
    args = parser.parse_args()
    print(receive(args.source, Path(__file__).resolve().parent/'private'/'objects', args.sha256, args.size).name)
