"""C++ mbedTLS <-> Python AESGCM, with a pipe replacing only the radio."""
from pathlib import Path
import io, wave, hashlib, secrets, subprocess, tempfile, unittest
import link

root=Path(__file__).resolve().parents[2]
tls=Path('/opt/homebrew/opt/mbedtls@3')

def build(folder):
    exe=Path(folder)/'peer'
    subprocess.run(['c++','-std=c++17','-Wall','-Werror','-I',root/'main','-I',tls/'include',
                    root/'tests/voice_link_peer.cpp','-L',tls/'lib','-lmbedcrypto','-o',exe],check=True)
    return exe

def fixture(n=80000,rate=16000):
    data=io.BytesIO()
    with wave.open(data,'wb') as w:
        w.setparams((1,1,rate,0,'NONE',''));w.writeframes((bytes([100,150])*40000)[:n])
    return data.getvalue()

class Peer:
    def __init__(self,exe,raw,wrong=False):
        self.p=subprocess.Popen([exe],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.key=secrets.token_bytes(16)
        digest=hashlib.sha256(raw if not wrong else b'wrong').hexdigest()
        self.p.stdin.write(f'{digest}\n{len(raw)}\n'.encode()+raw+self.key)
        self.channel=link.Channel(self.key,self.send)
    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=5)
        self.p.stdout.close()
        assert self.p.returncode==0
    def cmd(self,s):
        self.p.stdin.write(s.encode()+b'\n');self.p.stdin.flush()
        return self.p.stdout.readline().decode().rstrip('\n')
    def send(self,data):
        self.last=data
        return bytes.fromhex(self.cmd(data.hex()))

class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.exe=build(cls.tmp.name)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def peer(self,*args):
        p=Peer(self.exe,*args);self.addCleanup(p.close);return p
    def test_roundtrip(self):
        for n in (8000,8001,80000):
            raw=fixture(n);p=self.peer(raw);calls=[]
            def approve(_):
                self.assertEqual(calls,[])
                self.assertEqual(p.cmd('text'),'今天'*40)
                self.assertEqual(p.cmd('confirm'),'1')
            def ask(text):
                calls.append(text);return '明天'*80
            link.run(p.channel,lambda data:'今天'*40 if data==raw else '',ask,approve)
            self.assertEqual(calls,['今天'*40])
            self.assertEqual(p.cmd('text'),'明天'*80)
    def test_classified_drafts(self):
        for prefix,kind in [('A:', 'A'), ('N：','N'), ('T:', 'T'), ('X:', 'A')]:
            p=self.peer(fixture());calls=[]
            def approve(_):
                self.assertFalse(calls)
                self.assertEqual(p.cmd('confirm'),'1')
            link.run(p.channel,lambda _: '记录',lambda _: self.fail('fallback'),approve,
                     classify=lambda q:calls.append(q) or prefix+'开会')
            self.assertEqual(calls,['记录'])
            self.assertEqual(p.cmd('kind'),kind)
            self.assertEqual(p.cmd('text'),('X:' if prefix=='X:' else '')+'开会')

    def test_replay(self):
        p=self.peer(fixture())
        with self.assertRaises(ValueError):link.Channel(secrets.token_bytes(16),p.send).call(b'M')
        self.assertTrue(p.channel.call(b'M').startswith(b'M'))
        with self.assertRaises(ValueError):p.send(p.last)
    def test_abort_and_invalid(self):
        for args in [(fixture(),True),(fixture(7999),),(fixture(12000,4000),)]:
            p=self.peer(*args)
            with self.assertRaises(ValueError):link.receive(p.channel)
        for value in ('你好','🚀'):
            p=self.peer(fixture())
            with self.assertRaises(RuntimeError):
                link.run(p.channel,lambda _:value,lambda _:self.fail('unexpected LLM'),lambda _:p.cmd('cancel'))
    def test_fresh_client_and_failures(self):
        p=self.peer(fixture())
        p.channel.call(b'M')
        other=link.Channel(p.key,p.send)
        other.seq=1
        with self.assertRaises(ValueError):other.call(b'D')
        self.assertEqual(p.channel.call(b'D')[0:1],b'D')
        for fail in ('asr','model'):
            peer=self.peer(fixture())
            def error(_):raise RuntimeError('failed')
            with self.assertRaisesRegex(RuntimeError,'failed'):
                link.run(peer.channel,error if fail=='asr' else lambda _:'你好',error,lambda _:peer.cmd('confirm'))
            self.assertIn('失败' if fail=='asr' else '未返回',peer.cmd('text'))

    def test_single_grant(self):
        p=self.peer(fixture())
        link.receive(p.channel)
        self.assertEqual(p.channel.call(b'Thello'),b'K')
        self.assertEqual(p.channel.call(b'Chello'),b'W')
        self.assertEqual(p.cmd('confirm'),'1')
        with self.assertRaises(RuntimeError):p.channel.call(b'Cchanged')
        self.assertEqual(p.channel.call(b'Chello'),b'Y')
        with self.assertRaises(RuntimeError):p.channel.call(b'Chello')

if __name__=='__main__':unittest.main()
