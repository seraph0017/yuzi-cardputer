"""Generate a user LaunchAgent. Never change existing jobs or store secrets."""
import os
from pathlib import Path
import plistlib
import shutil
import sys

LABEL='local.yuzi.voice'


def config(python,script,codex,host=None,node=None):
    args=[str(python),'-B','-u',str(script),'auto']
    if host:
        from home import address
        args.append(address(host))
    return dict(Label=LABEL,ProgramArguments=args,RunAtLoad=True,
                KeepAlive=dict(SuccessfulExit=False),ThrottleInterval=60,
                ProcessType='Background',
                EnvironmentVariables=dict(PATH=str(Path(codex).parent)+':'+str(Path(node or codex).parent)+':/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin',
                                          HF_HUB_OFFLINE='1'))


def install(host=None):
    from home import Store
    import voice
    home=Path.home()
    Store(home/'Library/Application Support/YuziBridge').read()
    voice.route()
    voice.load_asr()
    codex=shutil.which('codex')
    node=shutil.which('node')
    if not codex or not node:
        raise RuntimeError('Codex runtime missing')
    folder=home/'Library/LaunchAgents'
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    if folder.is_symlink() or folder.stat().st_uid!=os.getuid() or folder.stat().st_mode&0o022:
        raise PermissionError('unsafe LaunchAgents directory')
    data=plistlib.dumps(config(sys.executable,Path(__file__).resolve().with_name('home.py'),codex,host,node))
    path=folder/(LABEL+'.plist')
    with open(path,'xb',opener=lambda p,f:os.open(p,f,0o600)) as stream:
        stream.write(data)
    print('LaunchAgent 已生成，尚需 bootstrap。')


if __name__=='__main__':
    if len(sys.argv)>2:
        raise SystemExit('usage: login_agent.py [legacy-address]')
    install(*sys.argv[1:])
