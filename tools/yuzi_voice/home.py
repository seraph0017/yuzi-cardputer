"""Explicit provisioning and foreground, one-peer Mac worker. Authenticated local discovery only."""
import argparse
import getpass
import hmac
import http.client
import ipaddress
import os
from pathlib import Path
import secrets
import socket
import stat
import subprocess
import sys
import tempfile
import time
from cryptography.exceptions import InvalidTag
import link
import voice


class Store:
    """A single Mac pairing; fail closed on changed ownership or permissions."""
    def __init__(self, folder):
        self.folder = Path(folder)
        self.path = self.folder/'device.key'

    def check(self):
        st = self.folder.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise ValueError('unsafe profile directory')

    def create(self, secret):
        if len(secret) != 32 or not any(secret):
            raise ValueError('invalid key')
        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.check()
        with tempfile.NamedTemporaryFile(dir=self.folder) as f:
            f.write(secret)
            f.flush()
            os.fsync(f.fileno())
            os.link(f.name, self.path)

    def read(self):
        self.check()
        with open(self.path, 'rb', opener=lambda p, flags: os.open(p, flags | os.O_NOFOLLOW | os.O_NONBLOCK)) as f:
            st = os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_uid != os.getuid() or st.st_mode & 0o077:
                raise ValueError('unsafe pairing file')
            data = f.read(33)
        if len(data) != 32 or not any(data):
            raise ValueError('invalid key')
        return data

    def remove(self):
        self.check()
        self.path.unlink()


def address(host):
    ip = ipaddress.IPv4Address(host)
    if not any(ip in ipaddress.ip_network(x) for x in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
        raise ValueError('not a private IPv4 address')
    return str(ip)


def connect(send, secret):
    nonce = send(b'YZH1')
    if len(nonce)!=32 or len(secret)!=32:
        raise ValueError('bad challenge')
    client = secrets.token_bytes(32)
    def mac(tag):
        return hmac.digest(secret,b'YZH1'+tag+nonce+client,'sha256')
    proof = send(b'YZH1'+client+mac(b'C'))
    if not hmac.compare_digest(proof,mac(b'S')):
        raise ValueError('unpaired')
    return link.Channel(mac(b'K')[:16],send)


def guard(store, secret, action):
    def checked(value):
        if not hmac.compare_digest(secret,store.read()):
            raise PermissionError('pairing changed')
        return action(value)
    return checked


def pair(store, host):
    if not sys.stdin.isatty():
        raise ValueError('interactive pairing required')
    if os.path.lexists(store.path):
        raise FileExistsError('forget existing device first')
    secret=secrets.token_bytes(32)
    print('请在鱼籽按 H，选择家庭 Wi-Fi 并连接。两端需在同一内网。')
    code=bytes.fromhex(getpass.getpass('屏幕单次配对码：'))
    transport=link.Direct(address(host))
    try:
        ch=link.Channel(code,transport)
        if ch.call(b'P'+secret)!=b'P':
            raise ValueError('provisioning declined')
        print('请在 ADV 核对以下指纹再回车保存：',hashlib_sha(secret),flush=True)
        if input('仅在 ADV 显示保存成功后输入 YES：')!='YES':
            raise ValueError('not confirmed')
        store.create(secret)
        print('Mac 已保存配对。使用 serve 和设备内网地址启动服务。')
    finally:
        transport.http.close()


def hashlib_sha(secret):
    import hashlib
    return hashlib.sha256(secret).hexdigest()[:12]


def discover(packet, source, secret):
    if (len(packet)!=72 or packet[:4]!=b'YZD1' or
            not hmac.compare_digest(packet[40:],hmac.digest(secret,packet[:40],'sha256'))):
        raise ValueError('invalid announcement')
    if str(ipaddress.IPv4Address(packet[4:8]))!=source:
        raise ValueError('address mismatch')
    return address(source)


def serve(store, host=None, pause=time.sleep, automatic=False):
    fallback=address(host) if host else None
    if not automatic and not fallback:
        raise ValueError('no target')
    secret=store.read()
    voice.route()
    model=voice.load_asr()
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as listener:
        if automatic:
            listener.bind(('',8766))
            listener.settimeout(1)
        print('鱼籽家庭服务就绪；仅处理已配对设备。',flush=True)
        next_poll=0
        while True:
            if not hmac.compare_digest(secret,store.read()):
                raise PermissionError('pairing changed')
            target=None
            if automatic:
                try:
                    packet,peer=listener.recvfrom(73)
                    target=discover(packet,peer[0],secret)
                except (socket.timeout,ValueError):
                    pass
            packet_verified=target is not None
            if not target:
                if not fallback or time.monotonic()<next_poll:
                    continue
                target=fallback
            next_poll=time.monotonic()+4
            transport=link.Direct(target)
            try:
                send=guard(store,secret,transport)
                channel=connect(send,secret)
                if packet_verified:
                    fallback=None  # retire legacy polling after a verified discovery
                link.run(channel,lambda raw:voice.transcribe(model,raw),guard(store,secret,voice.astra),
                         classify=guard(store,secret,lambda text:voice.astra(text,classify=True)))
                print('本次回答已送达。',flush=True)
            except (OSError,http.client.HTTPException,ValueError,RuntimeError,InvalidTag,subprocess.TimeoutExpired):
                pass
            finally:
                transport.http.close()
            if not automatic:
                pause(4)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('pair').add_argument('address',type=address)
    sub.add_parser('auto').add_argument('address',nargs='?',type=address)
    sub.add_parser('forget')
    sub.add_parser('serve').add_argument('address',type=address)
    args=parser.parse_args()
    store=Store(Path.home()/'Library/Application Support/YuziBridge')
    if args.command=='forget':
        store.remove()
        print('本机已解除配对。请在 ADV 上另行清除。')
    elif args.command=='pair':
        pair(store,args.address)
    else:
        serve(store,args.address,automatic=args.command=='auto')


if __name__=='__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("已停止。若仅设备保存成功，请在设备上解除配对。")
    except Exception:
        raise SystemExit('未完成。若仅设备保存成功，请先在设备解除配对。')
