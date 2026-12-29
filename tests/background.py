from unittest.mock import patch
import sys
sys.path.insert(0, "services/nuxel-penguru")
from voice import background as bg

calls = []
def rpc(verb, **params):
    calls.append((verb, params))
    return {"get_beak":{"config":{"continuous_listening_enabled":True,"talkback_enabled":True}},
            "transcribe":{"text":heard}, "submit":{"request_id":"one"},
            "get":{"request":{"status":"done","output":"ok"}}, "speak":{"audio_base64":"UklGRg=="}}[verb]

with patch.object(bg,"rpc",rpc), patch.object(bg,"capture",return_value="audio") as capture, \
     patch.object(bg,"state"), patch.object(bg.time,"sleep"), patch.object(bg.subprocess,"run") as playback:
    with patch.object(bg,"permitted",return_value=False):
        assert not bg.turn()
        capture.assert_not_called()
    for heard in ["background speech", "random Penguru chat hi", "Penguru", "Penguru [music]", "Penguru (silence)", "Penguru noise"]:
        assert bg.turn()
    assert not any(v=="submit" for v,_ in calls)
    heard="Penguru code sort this"
    assert bg.turn()
    assert [p for v,p in calls if v=="submit"]==[dict(text="sort this",route_override="CODE")]
    playback.assert_called_once()
    for heard, mode in [("Penguru ChatBird hello", "CHAT"), ("Hey Penguru Code Bird, hello", "CODE")]:
        assert bg.turn()
        assert [p for v,p in calls if v=="submit"][-1] == dict(text="hello", route_override=mode)
    heard="Penguru stop"
    assert not bg.turn()
    with patch.object(bg,"permitted",side_effect=[True,False]):
        assert not bg.turn()
print("Background consent, revocation, wake, routing, playback and stop fixtures PASS")
