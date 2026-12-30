import tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from ingest import Path, digest, receive

class ImportTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)/'objects'
        self.src = Path(temp.name)/'鱼籽.md'
        self.src.write_text('中文离线笔记', encoding='utf8')
    def send(self):
        return receive(self.src,self.root,digest(self.src),self.src.stat().st_size)
    def test_unicode_and_replay(self):
        with ThreadPoolExecutor(4) as p:
            copies = list(p.map(lambda _: self.send(), range(10)))
        self.assertEqual(len(set(copies)),1)
        self.assertEqual(list(self.root.iterdir()), [copies[0]])
        self.assertEqual(self.src.read_bytes(),copies[0].read_bytes())
    def test_versions(self):
        old = self.send()
        self.src.write_text('修订', encoding='utf8')
        self.assertNotEqual(old,self.send())
        self.assertEqual(old.read_text(encoding='utf8'),'中文离线笔记')
    def test_corruption(self):
        self.send().write_bytes(b'bad')
        with self.assertRaises(ValueError): self.send()
    def test_reject(self):
        for h,n in [('x',self.src.stat().st_size),(digest(self.src),9)]:
            with self.assertRaises(ValueError): receive(self.src,self.root,h,n)
        self.src = self.src.rename(self.src.with_suffix('.part'))
        with self.assertRaises(ValueError): self.send()
        self.assertFalse(list(self.root.iterdir()))
