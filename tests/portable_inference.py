"""Use an isolated temporary store. No model or transcript is uploaded."""
from pathlib import Path
import tempfile
import sys
sys.path.insert(0,'portable')
import models

with tempfile.TemporaryDirectory() as root:
    models.ROOT = Path(root)
    models.download('small','09816acd5d99df7be770d85ea30822623dab342c',True,'smoke')
    for i in range(2):
        result = models.generate('small','What is the capital of France? Give a short answer.',str(i))
        assert result.strip() and len(result.encode()) < 65536
        print('Verified local inference',i+1,'output bytes',len(result.encode()))
    assert not models.lock.locked() and models.active is None
