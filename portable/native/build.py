"""Compile one pinned CPU-only llama.cpp for the current host or iOS."""
import shutil
import subprocess as sp
import sys
import tempfile
from pathlib import Path

pin = 'de32b268c4ad55d45f3b7b16c029f4e077f4ba74'
ios = '--ios' in sys.argv
dest = Path('dist/native')
dest.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as work:
    src = Path(work)/'llama'
    build = Path(work)/'build'
    sp.check_call(['git','init',src])
    sp.check_call(['git','fetch','--depth','1','https://github.com/ggml-org/llama.cpp.git',pin],cwd=src)
    sp.check_call(['git','checkout','--detach','FETCH_HEAD'],cwd=src)
    assert sp.check_output(['git','rev-parse','HEAD'],cwd=src,text=True).strip() == pin
    flags = ['-DCMAKE_SYSTEM_NAME=iOS','-DCMAKE_OSX_ARCHITECTURES=arm64',
             '-DCMAKE_OSX_SYSROOT=iphoneos','-DCMAKE_OSX_DEPLOYMENT_TARGET=16.0'] if ios else []
    sp.check_call(['cmake','-S','portable/native','-B',build,'-DCMAKE_BUILD_TYPE=Release',
                   '-DLLAMA_SOURCE='+src.as_posix(),*flags])
    sp.check_call(['cmake','--build',build,'--config','Release','--target','penguru','-j','4'])
    if ios:
        libs = [p for p in build.rglob('*.a') if p.name.startswith(('libggml','libllama','libpenguru'))]
        assert any(p.name == 'libpenguru.a' for p in libs)
        sp.check_call(['xcrun','libtool','-static','-o',dest/'libpenguru.a',*libs])
    else:
        name = {'win32':'penguru.dll','darwin':'libpenguru.dylib','linux':'libpenguru.so'}[sys.platform]
        source, = build.rglob(name)
        shutil.copyfile(source, dest/name)
    shutil.copyfile(src/'LICENSE', dest/'llama-LICENSE')
if not ios:
    import ctypes
    engine = ctypes.CDLL(str((dest/name).resolve()))
    engine.pg_cancel()
    assert engine.pg_generate(None,None,0,None,0) == -1
    print('Local runtime load and input validation PASS')
