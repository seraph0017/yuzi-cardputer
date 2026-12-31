"""Offline, single-Mac receiver. No listening socket, discovery or automatic export."""
import hashlib
import io
import os
import re
import sqlite3
import stat
import wave
from contextlib import contextmanager
from dataclasses import dataclass, astuple
from pathlib import Path

CHUNK = 32768
LIMIT = {'note': 65536, 'todo': 4096, 'voice': 2097152, 'pocket': 8253}


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch('[A-Za-z0-9_-]{1,64}', value):
        raise ValueError('invalid identifier')
    return value


def digest(data):
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Event:
    device: str
    seq: int
    key: str
    kind: str
    size: int
    sha: str

    def check(self):
        identifier(self.device)
        identifier(self.key)
        if (type(self.seq) is not int or not 1 <= self.seq < 2**63 or
                not isinstance(self.kind, str) or self.kind not in LIMIT or
                type(self.size) is not int or not 1 <= self.size <= LIMIT[self.kind] or
                not isinstance(self.sha, str) or not re.fullmatch('[0-9a-f]{64}', self.sha)):
            raise ValueError('invalid manifest')


def validate(kind, data):
    if not isinstance(data, bytes) or not data or len(data) > LIMIT.get(kind, 0):
        raise ValueError('invalid length or kind')
    if kind == 'voice':
        try:
            with wave.open(io.BytesIO(data), 'rb') as w:
                n, width = w.getnframes(), w.getsampwidth()
                if (data[:4] != b'RIFF' or int.from_bytes(data[4:8], 'little')+8 != len(data)
                        or w.getnchannels() != 1 or width not in (1, 2) or not n
                        or w.getframerate() not in (4000, 8000, 16000, 48000)
                        or len(w.readframes(n)) != n*width):
                    raise ValueError('invalid voice format')
        except (EOFError, wave.Error) as exc:
            raise ValueError('invalid WAV') from exc
    elif kind == 'pocket':
        decode_snapshot(data)
    elif not data.decode('utf8').strip() or b'\0' in data:
        raise ValueError('empty or binary text')


def decode_snapshot(raw):
    """YZQ1 full generation. Never infer stable item identities from row order."""
    import struct
    import zlib
    if not 13 <= len(raw) <= LIMIT['pocket'] or raw[:4] != b'YZQ1':
        raise ValueError('bad snapshot')
    end = len(raw)-4
    if zlib.crc32(raw[:end]) != int.from_bytes(raw[end:], 'little'):
        raise ValueError('snapshot checksum')
    generation, count = struct.unpack_from('<IB', raw, 4)
    if not generation or count > 16:
        raise ValueError('snapshot header')
    items, pos = [], 9
    for _ in range(count):
        if pos+3 > end:
            raise ValueError('short entry')
        flags, n = struct.unpack_from('<BH', raw, pos)
        pos += 3
        group = flags & 3
        if (flags > 15 or group == 3 or (group == 0 and flags & 8) or
                not 1 <= n <= 512 or pos+n > end):
            raise ValueError('bad entry')
        text = raw[pos:pos+n].decode('utf8')
        if not text.isprintable():
            raise ValueError('non-printing text')
        items.append(dict(group=('quick', 'today', 'later')[group], star=bool(flags & 4),
                          done=bool(flags & 8), text=text))
        pos += n
    if pos != end:
        raise ValueError('trailing bytes')
    return generation, items


class DB:
    def __init__(self, directory):
        folder = Path(directory)
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        st = folder.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise ValueError('dedicated owner-only directory required')
        self.path = folder / self.filename
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_uid != os.getuid() or st.st_mode & 0o077:
                raise ValueError('unsafe database')
        finally:
            os.close(fd)
        with self.transaction() as c:
            c.execute('''CREATE TABLE IF NOT EXISTS events(
                device TEXT, seq INTEGER, key TEXT, kind TEXT, size INTEGER, sha TEXT,
                body BLOB, ack INTEGER DEFAULT 0, PRIMARY KEY(device,seq), UNIQUE(device,key))''')
            c.execute('CREATE TABLE IF NOT EXISTS objects(sha TEXT PRIMARY KEY, body BLOB NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS devices(device TEXT PRIMARY KEY)')

    @contextmanager
    def transaction(self):
        c = sqlite3.connect(self.path, timeout=10)
        try:
            c.execute('PRAGMA synchronous=FULL')
            c.execute('PRAGMA fullfsync=ON')
            c.execute('BEGIN IMMEDIATE')
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            c.close()


def verified(c, e):
    row = c.execute('SELECT body FROM objects WHERE sha=?', (e.sha,)).fetchone()
    if not row or len(row[0]) != e.size or digest(row[0]) != e.sha:
        raise ValueError('missing or damaged object')
    return row[0]


class Outbox(DB):
    """Persistent simulator of a sender, not firmware. Original bytes are retained."""
    filename = 'outbox.sqlite3'

    def enqueue(self, device, key, kind, data):
        identifier(device)
        identifier(key)
        validate(kind, data)
        with self.transaction() as c:
            existing = c.execute('SELECT seq,kind,body,size,sha FROM events WHERE device=? AND key=?',
                                 (device, key)).fetchone()
            if existing:
                seq, old_kind, old, old_size, old_sha = existing
                if old_kind != kind or old != data or old_size != len(data) or old_sha != digest(data):
                    raise ValueError('event key reused')
            else:
                seq = c.execute('SELECT coalesce(max(seq),0)+1 FROM events WHERE device=?',
                                (device,)).fetchone()[0]
            e = Event(device, seq, key, kind, len(data), digest(data))
            e.check()
            if not existing:
                c.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?,0)', (*astuple(e), data))
            return e

    def next(self, device):
        with self.transaction() as c:
            row = c.execute('SELECT * FROM events WHERE device=? AND ack=0 ORDER BY seq LIMIT 1',
                            (identifier(device),)).fetchone()
            if not row:
                return None
            e = Event(*row[:6])
            e.check()
            if digest(row[6]) != e.sha or len(row[6]) != e.size:
                raise ValueError('damaged sender copy')
            return e, row[6]

    def confirm(self, e):
        e.check()
        with self.transaction() as c:
            if c.execute('UPDATE events SET ack=1 WHERE device=? AND seq=? AND key=? AND kind=? AND size=? AND sha=?',
                         astuple(e)).rowcount != 1:
                raise ValueError('unknown receipt')


class Inbox(DB):
    """Local allow-list only. A device label is not authentication."""
    filename = 'inbox.sqlite3'

    def allow(self, device):
        with self.transaction() as c:
            c.execute('INSERT OR IGNORE INTO devices VALUES(?)', (identifier(device),))

    def revoke(self, device):
        with self.transaction() as c:
            c.execute('DELETE FROM devices WHERE device=?', (identifier(device),))

    def _state(self, c, e):
        e.check()
        if not c.execute('SELECT 1 FROM devices WHERE device=?', (e.device,)).fetchone():
            raise PermissionError('device not approved')
        row = c.execute('SELECT * FROM events WHERE device=? AND (seq=? OR key=?)',
                        (e.device, e.seq, e.key)).fetchone()
        if not row:
            return False, b''
        if row[:6] != astuple(e):
            raise ValueError('manifest conflict')
        if row[7] == 1 and row[6] is None:
            return True, verified(c, e)
        if row[7] != 0 or not isinstance(row[6], bytes) or len(row[6]) >= e.size:
            raise ValueError('invalid partial state')
        return False, row[6]

    def receipt(self, e):
        with self.transaction() as c:
            done, _ = self._state(c, e)
            if not done:
                raise ValueError('no durable receipt')
            return e

    def offset(self, e):
        with self.transaction() as c:
            return len(self._state(c, e)[1])

    def put(self, e, offset, chunk):
        if type(offset) is not int or offset < 0 or not isinstance(chunk, bytes) or not 1 <= len(chunk) <= CHUNK:
            raise ValueError('bad chunk')
        reset = False
        with self.transaction() as c:
            done, data = self._state(c, e)
            if offset < len(data):
                if data[offset:offset+len(chunk)] != chunk:
                    raise ValueError('overlap mismatch')
                return len(data)
            if done or offset != len(data) or offset+len(chunk) > e.size:
                raise ValueError('invalid offset or size')
            data += chunk
            complete = len(data) == e.size
            if complete and digest(data) != e.sha:
                # A corrupt earlier chunk must not permanently poison every retry.
                c.execute('UPDATE events SET body=? WHERE device=? AND seq=? AND ack=0',
                          (b'', e.device, e.seq))
                reset = True
            else:
                if complete:
                    validate(e.kind, data)
                    c.execute('INSERT OR IGNORE INTO objects VALUES(?,?)', (e.sha, data))
                    verified(c, e)
                c.execute('''INSERT INTO events VALUES(?,?,?,?,?,?,?,?)
                    ON CONFLICT(device,seq) DO UPDATE SET body=excluded.body,ack=excluded.ack''',
                          (*astuple(e), None if complete else data, int(complete)))
        if reset:
            raise ValueError('digest mismatch; restart at offset zero')
        return len(data)

    def cursor(self, device):
        with self.transaction() as c:
            pos = 0
            query = 'SELECT device,seq,key,kind,size,sha FROM events WHERE device=? AND ack=1 ORDER BY seq'
            for row in c.execute(query, (identifier(device),)):
                e = Event(*row)
                if e.seq != pos+1:
                    break
                e.check()
                verified(c, e)
                pos = e.seq
            return pos

    def read(self, device, seq):
        with self.transaction() as c:
            row = c.execute('SELECT * FROM events WHERE device=? AND seq=? AND ack=1',
                            (identifier(device), seq)).fetchone()
            if not row:
                raise KeyError('not committed')
            return verified(c, Event(*row[:6]))

    def stats(self):
        with self.transaction() as c:
            return (c.execute('SELECT count(*) FROM events WHERE ack=1').fetchone()[0],
                    c.execute('SELECT count(*) FROM objects').fetchone()[0])


def pump(sender, receiver, device):
    """Explicit one-shot delivery; a failed attempt leaves the sender event queued."""
    sent = total = 0
    while True:
        nxt = sender.next(device)
        if nxt is None:
            return sent, total
        event, data = nxt
        pos = receiver.offset(event)
        while pos < event.size:
            part = data[pos:pos+CHUNK]
            pos = receiver.put(event, pos, part)
            total += len(part)
        receipt = receiver.receipt(event)
        if receipt != event:
            raise ValueError('wrong receipt')
        sender.confirm(receipt)
        sent += 1
