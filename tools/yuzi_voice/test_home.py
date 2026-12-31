"""No network: home pairing and STA wire over a process pipe."""
import hashlib
from pathlib import Path
import secrets
import subprocess
import tempfile
import unittest

import home
import link
from test_link import fixture, root, tls

class Home(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.exe=Path(cls.tmp.name)/'home'
        subprocess.run(['c++','-std=c++17','-Wall','-Werror','-I',root/'main','-I',tls/'include',
                        root/'tests/home_peer.cpp','-L',tls/'lib','-lmbedcrypto','-o',cls.exe],check=True)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.d=tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.store=home.Store(Path(self.d.name)/'pair')
        self.secret=secrets.token_bytes(32)
    def peer(self):
        p=subprocess.Popen([self.exe],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        def close():
            p.stdin.close();p.wait(timeout=4);p.stdout.close()
            self.assertEqual(p.returncode,0)
        self.addCleanup(close)
        a=fixture(8000)
        p.stdin.write(self.secret+secrets.token_bytes(32)+hashlib.sha256(a).hexdigest().encode()+a)
        def send(packet):
            p.stdin.write(packet.hex().encode()+b'\n');p.stdin.flush()
            return bytes.fromhex(p.stdout.readline().decode())
        return send

    def test_discovery(self):
        import hmac, ipaddress, login_agent, plistlib
        host='192.168.1.7'
        data=b'YZD1'+ipaddress.IPv4Address(host).packed+secrets.token_bytes(32)
        packet=data+hmac.digest(self.secret,data,'sha256')
        self.assertEqual(home.discover(packet,host,self.secret),host)
        for forged in [packet[:-1],packet+b'x',packet[::-1],bytes(72)]:
            with self.assertRaises(ValueError):home.discover(forged,host,self.secret)
        with self.assertRaises(ValueError):home.discover(packet,'192.168.1.8',self.secret)
        with self.assertRaises(ValueError):home.discover(packet,host,bytes(32))
        config=login_agent.config('/usr/bin/python','/tmp/app.py','/usr/bin/codex')
        self.assertEqual(plistlib.loads(plistlib.dumps(config))['ProgramArguments'][-1],'auto')
        self.assertTrue(config['RunAtLoad'])

    def test_install(self):
        from unittest.mock import patch
        import login_agent, plistlib
        with tempfile.TemporaryDirectory() as d, patch.object(Path,'home',return_value=Path(d)), \
             patch.object(home.Store,'read',return_value=self.secret), patch.object(home.voice,'route'), \
             patch.object(home.voice,'load_asr'), patch.object(login_agent.shutil,'which',side_effect=lambda n:'/test/'+n+'/'+n):
            login_agent.install()
            path=Path(d)/'Library/LaunchAgents/local.yuzi.voice.plist'
            self.assertEqual(path.stat().st_mode&0o777,0o600)
            self.assertIn('/test/node',plistlib.loads(path.read_bytes())['EnvironmentVariables']['PATH'])
            with self.assertRaises(FileExistsError):login_agent.install()

    def test_store(self):
        self.store.create(self.secret)
        self.assertEqual(self.store.read(),self.secret)
        with self.assertRaises(FileExistsError):self.store.create(self.secret)
        self.store.remove()
        with self.assertRaises(FileNotFoundError):self.store.read()
    def test_confirm(self):
        self.store.create(self.secret)
        s=self.peer()
        ch=home.connect(s,self.secret)
        calls=[]
        def wait(_):
            self.assertFalse(calls)
            s(b'confirm')
        link.run(ch,lambda _:'你好',home.guard(self.store,self.secret,lambda q:calls.append(q) or '收到'),wait)
        self.assertEqual(calls,['你好'])
    def test_mismatch(self):
        with self.assertRaises(ValueError):home.connect(self.peer(),secrets.token_bytes(32))
        first=self.peer()
        home.connect(first,self.secret)
        second=self.peer()
        with self.assertRaises(Exception):link.Channel(self.secret[:16],second).call(b'M')
        calls=[]
        self.store.create(self.secret)
        guarded=home.guard(self.store,self.secret,lambda q:calls.append(q))
        self.store.remove()
        with self.assertRaises(Exception):guarded('你好')
        self.assertFalse(calls)
    def test_validate(self):
        for host in ('127.0.0.1','8.8.8.8','localhost','192.168.1.2:80','169.254.1.2'):
            with self.assertRaises(ValueError):home.address(host)
        self.assertEqual(home.address('192.168.10.7'),'192.168.10.7')
if __name__=='__main__':unittest.main()
