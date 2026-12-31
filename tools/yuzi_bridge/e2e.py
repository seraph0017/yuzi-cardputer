"""Real C++ encoder -> local simulator -> verified Python reader, without sockets."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from bridge import Inbox, decode_snapshot

here = Path(__file__).resolve().parent
main = here.parents[1]/'main'
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    subprocess.run(['c++','-std=c++17','-Wall','-Werror','-I',main,here/'fixture.cpp',
                    main/'pocket_log.cpp','-o','fixture'],cwd=folder,check=True)
    subprocess.run(['./fixture'],cwd=folder,check=True)
    def cli(*args):
        cmd = [sys.executable,'-B',here/'cli.py','--root','test-root','--device','fixture',*args]
        return json.loads(subprocess.check_output(cmd,cwd=folder))
    cli('allow')
    for i,slot in enumerate(('YZA.DAT','YZB.DAT'),1):
        result=cli('enqueue','pocket','snapshot-'+str(i),slot)
        assert result['snapshot_generation']==i and result['pending']
    print('First delivery:',cli('deliver'))
    replay=cli('deliver')
    assert replay['verified_through']==2 and replay['bytes_sent']==0 and not replay['pending']
    print('Second delivery:',replay)
    rx=Inbox(folder/'test-root')
    for i,slot in enumerate(('YZA.DAT','YZB.DAT'),1):
        raw=rx.read('fixture',i)
        assert raw==(folder/slot).read_bytes()
        generation,items=decode_snapshot(raw)
        assert generation==i and items[0]['done']==(i==2) and items[1]['text']=='鱼籽速记'
        for pos in range(len(raw)):
            try:
                decode_snapshot(raw[:pos])
            except ValueError:
                continue
            raise AssertionError('truncated snapshot accepted')
    print('PASS two real YZQ1 generations, Unicode, task changes, truncated inputs, no source deletion')
