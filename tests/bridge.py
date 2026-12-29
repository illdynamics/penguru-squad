from unittest.mock import patch
import sys
sys.path.insert(0,'services/nuxel-bridge/src')
import penguru_api as api
app='org.nuxel.PenGuru'
with patch.object(api,'unit') as run, patch.object(api,'ipc') as ipc:
    token=dict(issuer='nuxel-launcher',app_id=app)
    for t,op,args in [(None,'status',{}),({},'submit',{}),(dict(token,issuer='web'),'status',{}),
                      (dict(token,app_id='nuxel-settings'),'status',{}),(token,'execute',{}),
                      (token,'set_enabled',{'enabled':'false'})]:
        assert api.handle(app,t,op,args)['ok'] is False
    run.assert_not_called()
    ipc.assert_not_called()
    run.return_value.returncode=0
    ipc.return_value={'ok':True}
    assert api.handle(app,token,'status',{})['ok']
    ipc.assert_called_once()
print('Launcher identity, verb and boolean validation PASS')
