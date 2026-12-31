import hashlib, tempfile, unittest, wave, io, sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from dataclasses import replace
from bridge import Inbox, Outbox, Event, pump

class Flow(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.tx=Outbox(self.root/'sender')
        self.rx=Inbox(self.root/'mini')
        self.rx.allow('unit')
        self.text='速记：周末整理书架'.encode()
    def add(self,name='one',data=None,kind='note'):
        return self.tx.enqueue('unit',name,kind,self.text if data is None else data)
    def test_resume_after_restart(self):
        a=self.add()
        self.assertEqual(self.rx.put(a,0,self.text[:5]),5)
        self.assertEqual(self.rx.put(a,0,self.text[:5]),5)
        self.assertEqual(self.rx.cursor('unit'),0)
        self.rx=Inbox(self.root/'mini')
        self.tx=Outbox(self.root/'sender')
        self.assertEqual(pump(self.tx,self.rx,'unit'),(1,len(self.text)-5))
        self.assertEqual(pump(self.tx,self.rx,'unit'),(0,0))
        self.assertEqual(self.rx.read('unit',1),self.text)
    def test_gap_duplicate_and_conflict(self):
        a=self.add();b=self.add('two')
        self.rx.put(b,0,self.text)
        self.assertEqual(self.rx.cursor('unit'),0)
        self.rx.put(a,0,self.text)
        self.assertEqual(self.rx.cursor('unit'),2)
        self.assertEqual(pump(self.tx,self.rx,'unit'),(2,0))
        self.assertEqual(self.rx.stats(),(2,1))
        for bad in [replace(a,seq=9),replace(a,key='x'),replace(a,kind='todo')]:
            with self.assertRaises(ValueError):self.rx.put(bad,0,self.text)
        with self.assertRaises(ValueError):self.add(data=b'changed')
    def test_mismatch_and_revocation(self):
        a=self.add()
        with self.assertRaises(ValueError):self.rx.put(a,1,b'x')
        with self.assertRaises(ValueError):self.rx.put(a,0,b'x'*len(self.text))
        self.assertEqual(self.rx.offset(a),0)
        self.rx.revoke('unit')
        with self.assertRaises(PermissionError):pump(self.tx,self.rx,'unit')
        self.rx.allow('unit')
        self.assertEqual(pump(self.tx,self.rx,'unit')[0],1)
    def test_concurrency(self):
        a=self.add()
        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(list(pool.map(lambda _:self.rx.put(a,0,self.text),range(8))),[len(self.text)]*8)
        self.assertEqual(self.rx.stats(),(1,1))
    def test_voice_and_duplicate_ack(self):
        out=io.BytesIO()
        with wave.open(out,'wb') as w:
            w.setparams((1,1,4000,0,'NONE',''));w.writeframes(bytes([128])*80000)
        raw=out.getvalue()
        a=self.add('voice1',raw,'voice')
        self.rx.put(a,0,raw[:1024])
        self.assertEqual(pump(self.tx,self.rx,'unit'),(1,len(raw)-1024))
        self.assertEqual(self.rx.read('unit',1),raw)
        with sqlite3.connect(self.rx.path) as c:c.execute("UPDATE objects SET body=x'00'")
        with self.assertRaises(ValueError):self.rx.offset(a)
    def test_boundaries(self):
        a=self.add()
        for e in [replace(a,device='../fake'),replace(a,seq=True),replace(a,size=0),replace(a,kind='other'),replace(a,sha='invalid')]:
            with self.assertRaises(ValueError):self.rx.offset(e)
        with self.assertRaises(ValueError):self.rx.put(a,0,b'')
        with self.assertRaises(ValueError):self.rx.put(a,0,self.text+b'!')
        with self.assertRaises(ValueError):self.add('bad',b'\xff')
    def test_no_ack_from_byte_count(self):
        e=self.add()
        self.rx.put(e,0,self.text[:3])
        with sqlite3.connect(self.rx.path) as c:c.execute('UPDATE events SET body=?',(self.text,))
        with self.assertRaises(ValueError):pump(self.tx,self.rx,'unit')
        self.assertEqual(self.tx.next('unit')[0],e)
        self.assertEqual(self.rx.stats(),(0,0))
    def test_strict_replay(self):
        e=self.add()
        with self.assertRaises(ValueError):self.tx.confirm(replace(e,seq=True))
        with sqlite3.connect(self.tx.path) as c:c.execute("UPDATE events SET sha=?",('0'*64,))
        with self.assertRaises(ValueError):self.add()
        self.rx.put(e,0,self.text)
        with sqlite3.connect(self.rx.path) as c:c.execute("UPDATE objects SET body=x'ff'")
        with self.assertRaises(ValueError):self.rx.cursor('unit')
    def test_bad_prefix_and_retry(self):
        e=self.add()
        self.rx.put(e,0,b'xxxx')
        with self.assertRaises(ValueError):pump(self.tx,self.rx,'unit')
        self.assertEqual(self.rx.offset(e),0)
        self.assertEqual(pump(self.tx,self.rx,'unit'),(1,len(self.text)))
if __name__=='__main__':unittest.main()
