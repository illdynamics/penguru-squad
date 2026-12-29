"""Private, verified local model store and bounded llama.cpp interface."""
import ctypes
import hashlib
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time

# Same sizes and digests as LocalGguf.java. Never use an uploaded filename.
MODELS = {
    'small': (105454432, '2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d'),
    'ChatBird': (2778282752, '8827d0e2850e47cb78fe13bdb583618be9c07dab1f20149c0918e5c399a3733c'),
    'CodeBird': (2783446304, 'dec96e8cf2e11b613bb46513dec485377f9ca5a351e71712ee0e244f287c6790')
}
ROOT = Path.home()/'.penguru-squad'/'models'
LIB = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent)) / {
    'darwin':'libpenguru.dylib', 'linux':'libpenguru.so', 'win32':'penguru.dll'
}.get(sys.platform, 'libpenguru.so')
if not LIB.is_file() and not getattr(sys, 'frozen', False) and (LIB.parent/'build.py').exists():
    LIB = LIB.parent.parent/'dist/native'/LIB.name
lock = threading.Lock()
active = None

def path(key):
    return ROOT/(MODELS[key][1]+'.gguf')

def install(key, length, stream, cancelled=None):
    size, digest = MODELS[key]
    if length != size:
        raise ValueError('Wrong file size')
    if not lock.acquire(False):
        raise ValueError('Busy')
    try:
        ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
        if ROOT.is_symlink() or shutil.disk_usage(ROOT).free < size + 256*1024**2:
            raise ValueError('Check storage and free space')
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            temp = Path(folder)/'weights'
            sha = hashlib.sha256()
            deadline = time.monotonic()+1800
            with temp.open('xb') as f:
                remaining = size
                while remaining:
                    chunk = stream.read(min(remaining, 1024**2))
                    if not chunk or time.monotonic() > deadline or (cancelled and cancelled.is_set()):
                        raise ValueError('Interrupted import')
                    remaining -= len(chunk)
                    sha.update(chunk)
                    f.write(chunk)
                if sha.hexdigest() != digest:
                    raise ValueError('Checksum mismatch')
                f.flush()
                os.fsync(f.fileno())
            if cancelled and cancelled.is_set(): raise ValueError("Cancelled")
            os.replace(temp, path(key))
            try:
                directory = os.open(ROOT, os.O_RDONLY)
            except OSError:
                directory = None
            if directory is not None:
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
    finally:
        lock.release()

def cancel(ticket):
    stop_transfer(ticket)
    request = active
    if request and request[0] == ticket:
        request[2].set()
        request[1].pg_cancel()

def generate(key, prompt, ticket):
    global active
    if not lock.acquire(False):
        raise ValueError('Busy')
    try:
        file = path(key)
        if file.is_symlink() or not file.is_file():
            raise ValueError('Import the matching verified model first')
        if not LIB.is_file():
            raise ValueError('Bundled runtime missing. Run portable/native/build.py first.')
        lib = ctypes.CDLL(str(LIB))
        lib.pg_generate.argtypes = [ctypes.c_char_p,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_int]
        lib.pg_generate.restype = ctypes.c_int
        lib.pg_cancel.argtypes = []
        lib.pg_cancel.restype = None
        cancelled = threading.Event()
        active = (ticket,lib,cancelled)
        digest = hashlib.sha256()
        with file.open('rb') as f:
            while chunk := f.read(1024**2):
                if cancelled.is_set(): raise ValueError("Cancelled")
                digest.update(chunk)
        if digest.hexdigest() != MODELS[key][1]:
            raise ValueError('Model checksum mismatch')
        output = ctypes.create_string_buffer(65536)
        timer = threading.Timer(180,cancel,args=(ticket,))
        timer.start()
        try:
            n = lib.pg_generate(str(file).encode(),prompt.encode(),int(key=='ChatBird'),output,len(output))
        finally:
            timer.cancel()
        if cancelled.is_set(): raise ValueError("Cancelled")
        if n == -5:
            raise ValueError('Shorten the prompt for the 2048-token context')
        if n <= 0 or n >= len(output):
            raise ValueError('Local generation interrupted or failed')
        return output.raw[:n].decode('utf-8')
    finally:
        active = None
        lock.release()

SOURCES = {
    'small': 'bartowski/SmolLM2-135M-Instruct-GGUF/resolve/09816acd5d99df7be770d85ea30822623dab342c/SmolLM2-135M-Instruct-Q4_K_M.gguf',
    'ChatBird': 'SicariusSicariiStuff/Impish_LLAMA_4B_Abliterated_GGUF/resolve/084c0f4eee820a4e2052de264d3bb60de14555b7/Impish_LLAMA_4B_Abliterated-Q4_K_M.gguf',
    'CodeBird': 'empero-ai/Qwen3.8-4B-Distill-GGUF/resolve/391fc7d103e3942a408def3e4f51c2f85d464417/Qwen3.8-4B-Q4_K_M.gguf'
}
transfers = {}
transfer_lock = threading.Lock()

def stop_transfer(ticket):
    with transfer_lock:
        token = transfers.get(ticket)
        if token:
            token.set()

def download(slot, revision, accepted, ticket):
    import urllib.request
    if slot not in SOURCES or accepted is not True or revision != SOURCES[slot].split('/')[3]:
        raise ValueError('Confirm the exact model license and revision')
    if not isinstance(ticket,str) or not 1 <= len(ticket) <= 100:
        raise ValueError('Invalid request ID')
    with transfer_lock:
        if transfers:
            raise ValueError('Download in progress')
        token = transfers[ticket] = threading.Event()
    class SecureRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if not newurl.startswith('https://'):
                raise ValueError('Insecure redirect')
            return super().redirect_request(req,fp,code,msg,headers,newurl)
    try:
        opener = urllib.request.build_opener(SecureRedirect())
        with opener.open('https://huggingface.co/'+SOURCES[slot],timeout=45) as stream:
            install(slot, MODELS[slot][0], stream, token)
    finally:
        with transfer_lock:
            transfers.pop(ticket,None)
