"""MQTT payload/discovery and actual HTTP transport, using V32 MQTT mock."""
import json, threading, urllib.request, urllib.error
from datetime import datetime
from test_bridge import bridge
import battery
b=bridge.Bridge({'discovery_prefix':'homeassistant'})
from types import SimpleNamespace
b.on_connect(b.client,None,None,SimpleNamespace(is_failure=False),None)
cfgs={x[0].split('/')[-2]:json.loads(x[1]) for x in b.client.sent if x[0].endswith('/config')}
assert len(cfgs)==22
for key in ('battery','battery_voltage','battery_power','battery_updated'):
    cfg=cfgs['lsc_ipb217_'+key]
    assert cfg['state_topic']==bridge.BASE+'/battery'
    assert cfg['availability_topic']==bridge.BASE+'/bridge'
    assert cfg['device']['identifiers']==['lsc_ipb217_local']
    assert cfg['default_entity_id']=='sensor.lsc_ipb217_'+key
    assert 'expire_after' not in cfg
assert cfgs['lsc_ipb217_battery']['device_class']=='battery'
assert cfgs['lsc_ipb217_battery_voltage']['suggested_display_precision']==3
assert cfgs['lsc_ipb217_battery_updated']['device_class']=='timestamp'
for i,t in enumerate(battery.THRESHOLDS):
    assert battery.percent(t+1)==100-i*5
    assert battery.percent(t)==max(5,95-i*5)
for v in (0,2499,5001):
    try: battery.percent(v)
    except ValueError: pass
    else: raise AssertionError(v)
server=bridge.event_server(b)
threading.Thread(target=server.serve_forever,daemon=True).start()
def req(q):
    try:
        with urllib.request.urlopen('http://127.0.0.1:8560/battery?'+q,timeout=3) as response:return response.status
    except urllib.error.HTTPError as e:return e.code
def updates():return [(json.loads(x[1]),x[2]) for x in b.client.sent if x[0]==bridge.BASE+'/battery']
try:
    q='run=3&uptime=8.56&voltage=4095&flags=3'
    assert not b.stream
    assert req(q)==200 and len(updates())==1
    data,kw=updates()[-1]
    assert data['percent']==100 and data['voltage']==4.095 and data['power_mode']=='discharging'
    assert kw=={'qos':1,'retain':True}
    assert datetime.fromisoformat(data['updated_at']).utcoffset().total_seconds()==0
    assert req(q)==200 and len(updates())==1
    assert req('run=4&uptime=8.13&voltage=4091&flags=3')==200 and len(updates())==2
    assert req('run=5&uptime=9.00&voltage=3985&flags=1')==200 and updates()[-1][0]['power_mode']=='charging'
    assert req('run=6&uptime=9.00&voltage=4000&flags=2')==200 and updates()[-1][0]['power_mode']=='full'
    assert req('run=7&uptime=9.00&voltage=4000&flags=0')==200 and updates()[-1][0]['power_mode']=='unknown'
    for bad in ('run=0&uptime=8&voltage=4095&flags=3',
                'run=1&uptime=nan&voltage=4095&flags=3',
                'run=1&uptime=8&voltage=0&flags=3',
                'run=1&uptime=8&voltage=4095&flags=256',
                q+'&flags=2',q+'&extra=1','run=1&uptime=8&voltage=4000',''):
        assert req(bad)==400,bad
    assert len(updates())==5
    bridge.DEVICE='127.0.0.2'
    assert req(q)==403
    bridge.DEVICE='127.0.0.1'
    b.connected.clear()
    retry='run=8&uptime=8&voltage=3750&flags=3'
    assert req(retry)==503 and len(updates())==5
    b.connected.set()
    assert req(retry)==200 and len(updates())==6
    b.set_stream(True);b.set_stream(False)
    assert len(updates())==6
    b.on_connect(b.client,None,None,SimpleNamespace(is_failure=False),None)
    assert len(updates())==6 # do not replace retained reading on reconnect
    print('PASS: battery threshold boundaries, retained state, 4 discovery entities, retry dedup, sender restriction, validation, no sleep clearing')
finally:
    server.shutdown();server.server_close()
