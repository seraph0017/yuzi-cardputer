"""Synthetic-only cross-language integration; no sockets, credentials or model calls."""
from pathlib import Path
import subprocess
import tempfile
import wave
import link
import voice
from test_link import Peer, build

with tempfile.TemporaryDirectory() as folder:
    d=Path(folder)
    src=d/'speech.aiff'
    subprocess.run(['say','-v','Tingting','-r','172','-o',src,'你好，今天我想学习中文，请给我一个建议。'],check=True)
    pcm=subprocess.check_output(['ffmpeg','-loglevel','error','-i',src,'-ac','1','-ar','16000','-f','u8','-'])
    wav=d/'question.wav'
    with wave.open(str(wav),'wb') as w:
        w.setparams((1,1,16000,0,'NONE',''));w.writeframes(pcm)
    peer=Peer(build(folder),wav.read_bytes())
    try:
        model=voice.load_asr()
        approved=[]
        def confirm(_):
            msg=peer.cmd('text')
            assert '学习中文' in msg
            assert peer.cmd('confirm')=='1'
            approved.append(msg)
        def fixture(text):
            assert approved==[text]
            return '建议每天选一段一分钟的中文对话，先听两遍，再跟着读，最后试着用自己的话复述。每天坚持练习，记录自己的进步。'
        link.run(peer.channel,lambda raw:voice.transcribe(model,raw),fixture,confirm)
        assert peer.cmd('text')==fixture(approved[0])
        print('PASS local Whisper:',approved[0])
        print('PASS confirmed text -> fixture answer -> C++ device buffer; encrypted exchanges:',peer.channel.seq)
    finally:
        peer.close()
