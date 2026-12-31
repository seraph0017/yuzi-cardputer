"""Single-question Mac client. Never scans a volume or accepts inbound requests."""
import argparse
import getpass
import hashlib
import http.client
import re
import secrets
import sys
import time
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import voice


class Direct:
    def __init__(self, host='192.168.4.1'):
        self.http = http.client.HTTPConnection(host, 8765, timeout=5)

    def __call__(self, packet):
        self.http.request('POST', '/v1/voice', body=packet,
                          headers={'Content-Type': 'application/octet-stream'})
        r = self.http.getresponse()
        if r.status != 200 or r.length is None or not 17 <= r.length <= 1041:
            raise RuntimeError('session rejected')
        return r.read()


class Declined(RuntimeError):
    pass


class Channel:
    def __init__(self, key, send):
        if len(key) != 16:
            raise ValueError('invalid session key')
        self.aead = AESGCM(key)
        self.send = send
        self.seq = 0
        self.prefix = secrets.token_bytes(7)

    def call(self, payload):
        if not 1 <= len(payload) <= 481 or self.seq >= 1000:
            raise ValueError('request limit')
        self.seq += 1
        number = self.seq.to_bytes(4, 'big')
        tail = self.prefix + number
        packet = number + self.prefix + self.aead.encrypt(b'C'+tail, payload, b'YZV1')
        result = self.aead.decrypt(b'S'+tail, self.send(packet), b'YZV1')
        if result == b'E':
            raise Declined('device declined')
        return result


def receive(channel):
    meta = re.fullmatch(rb'M([0-9]{4,5}):([0-9a-f]{64})', channel.call(b'M'))
    if not meta or not 8044 <= int(meta[1]) <= 80044:
        raise ValueError('bad manifest')
    size = int(meta[1])
    raw = bytearray()
    while len(raw) < size:
        chunk = channel.call(b'D')
        if chunk[:1] != b'D' or len(chunk)-1 != min(1024, size-len(raw)):
            raise ValueError('short chunk')
        raw.extend(chunk[1:])
    try:
        if hashlib.sha256(raw).hexdigest().encode() != meta[2]:
            raise ValueError('wrong digest')
        if int.from_bytes(raw[24:28],'little') != 16000:
            raise ValueError('not a voice question')
        voice.decode(bytes(raw))
    except ValueError:
        channel.call(b'F')
        raise
    return bytes(raw)


def punctuation(text):
    return text.translate(str.maketrans({'“':'"', '”':'"', '‘':"'", '’':"'", '（':'(', '）':')', '—':'-', '…':'...'}))


def run(channel, transcribe, ask, wait=time.sleep, classify=None):
    raw = receive(channel)
    try:
        text = punctuation(transcribe(raw))
        if not text.strip() or not text.isprintable() or len(text.encode()) > 480:
            raise ValueError('bad transcript')
    except Exception:
        channel.call(b'F')
        raise
    if channel.call(b'T'+text.encode()) != b'K':
        raise RuntimeError('transcript rejected')
    # Ask for the grant on the exact displayed string. No replay or auto-retry.
    deadline = time.monotonic()+150
    while time.monotonic() < deadline:
        status = channel.call(b'C'+text.encode())
        if status == b'W':
            wait(0.65)
            continue
        if status != b'Y':
            raise RuntimeError('not granted')
        try:
            smart = False
            if classify is not None:
                try:
                    if channel.call(b'I') != b'I':
                        raise ValueError('invalid capability')
                    smart = True
                except Declined:
                    pass  # P6.4.x: authenticated peer has no drafts.
            result = voice.answer(text, True, classify if smart else ask)
            kind = b'A'
            if smart and len(result)>=2 and result[0] in 'NTA' and result[1] in ':：':
                kind = result[0].encode()
                result = result[2:]
            result = voice.display(punctuation(result))
        except Exception:
            channel.call(b'F')
            raise
        if channel.call(kind+result.encode()) != b'K':
            raise RuntimeError('reply rejected')
        return
    raise TimeoutError('confirmation timed out')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--direct',action='store_true',required=True,help='one explicit Yuzi-Voice session')
    args = ap.parse_args()
    if not args.direct or not sys.stdin.isatty():
        raise SystemExit('Interactive pairing required')
    voice.route()
    model = voice.load_asr()
    print('连接本次 Yuzi-Voice 热点，保留 Mac 的独立互联网出口。仅在鱼籽确认后发送转写文本。')
    key = bytes.fromhex(getpass.getpass('输入鱼籽屏幕上的单次配对码（不回显）：'))
    transport = Direct()
    try:
        run(Channel(key,transport),lambda raw: voice.transcribe(model,raw),voice.astra)
    finally:
        transport.http.close()
    print('回答已送达鱼籽。')


if __name__=='__main__':
    try:
        main()
    except Exception:
        raise SystemExit('会话未完成。按 GO 退出，重新录音配对，不自动重发。')
