import sys
sys.path.insert(0,'services/nuxel-penguru')
from voice.speech import clean_transcript, _WAKE
for s in ('[BLANK_AUDIO]', '(music playing)', '...','[SOUND EFFECT]','noise','♪','(silence)'):
    assert not clean_transcript(s)
assert clean_transcript('[music] Penguru code hi (laughter)')=='Penguru code hi'
for s in ('Penguru','Pen Guru','Pinguru','Penguro','Panguru'):
    assert _WAKE.search(s)
assert not _WAKE.search('pengurus')
print('ASR sanitization PASS')
