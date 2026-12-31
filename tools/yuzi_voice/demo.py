"""Run an isolated synthetic test only. Nothing from a microphone or user file."""
import argparse
from pathlib import Path
import subprocess
import tempfile
import wave
import voice


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--ask',action='store_true',help='submit the checked synthetic transcript to the configured model')
    args=ap.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        source=Path(folder)/'synth.aiff'
        subprocess.run(['say','-v','Tingting','-r','172','-o',source,'你好，今天我想学习中文，请给我一个建议。'],check=True)
        pcm=subprocess.check_output(['ffmpeg','-loglevel','error','-i',source,'-ac','1','-ar','16000','-f','u8','-'])
        if len(pcm)>80000:
            raise ValueError('synthetic sample exceeds 5 seconds')
        path=Path(folder)/'synth.wav'
        with wave.open(str(path),'wb') as w:
            w.setparams((1,1,16000,0,'NONE',''));w.writeframes(pcm)
        text=voice.transcribe(voice.load_asr(),path.read_bytes())
        print('ASR:',text,flush=True)
        if args.ask:
            if text!='你好,今天我想学习中文,请给我一个建议。':
                raise ValueError('unexpected synthetic transcript')
            print(voice.MODEL,voice.answer(text,True))


if __name__=='__main__':
    main()
