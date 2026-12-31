import io, unittest, wave
import voice

def fixture(rate=4000,silence=False):
    out=io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setparams((1,1,rate,0,'NONE',''))
        w.writeframes(bytes([128,128] if silence else [100,144])*2000)
    return out.getvalue()

class Tests(unittest.TestCase):
    def test_format(self):
        self.assertEqual(len(voice.decode(fixture())),16000)
        for data in (fixture(8000),fixture(silence=True),fixture()[:-2],fixture()+b'x',b'bad'):
            with self.assertRaises(ValueError):voice.decode(data)

    def test_confirm(self):
        calls=[]
        def ask(text):
            calls.append(text)
            return '十五'
        self.assertEqual(voice.answer('十二加三',False,ask),'')
        self.assertEqual(calls,[])
        self.assertEqual(voice.answer('十二加三',True,ask),'十五')
        self.assertEqual(calls,['十二加三'])
        for text in ('','  ','abc\x00','你'*161):
            with self.assertRaises(ValueError):voice.answer(text,True,ask)
        self.assertEqual(len(calls),1)

    def test_limit(self):
        self.assertEqual(voice.display('中\n文'), '中 文')
        self.assertLessEqual(len(voice.display('中'*1000).encode()),480)

    def test_header(self):
        for i in (20,28,32,34):
            x=bytearray(fixture());x[i]=3
            with self.assertRaises(ValueError):voice.decode(bytes(x))

    def test_reply(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        msg='{"type":"item.completed","item":{"type":"agent_message","text":"收到"}}'
        with patch.object(voice,'route',return_value=[]),patch.object(voice.subprocess,'run') as run:
            for end in ['turn.failed','error','turn.started','turn.completed']:
                run.return_value=SimpleNamespace(returncode=0,stdout=msg+'\n'+voice.json.dumps(dict(type=end)))
                if end=='turn.completed':self.assertEqual(voice.astra('你好'),'收到')
                else:
                    with self.assertRaises(RuntimeError):voice.astra('你好')

if __name__=='__main__':unittest.main()
