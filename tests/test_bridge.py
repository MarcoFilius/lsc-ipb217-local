import sys,types,json,threading,urllib.request,urllib.error
from pathlib import Path
sys.path.insert(0,str((Path(__file__).resolve().parent.parent/'template/HAOS/lsc_doorbell')))
# Minimal MQTT API double: verifies exact payloads and acknowledges publishes.
class Info:
 def wait_for_publish(self,timeout=None): pass
 def is_published(self): return True
class Client:
 def __init__(self,*a,**k): self.sent=[]
 def will_set(self,*a,**k): pass
 def publish(self,topic,payload,**kw): self.sent.append((topic,payload,kw));return Info()
 def subscribe(self,*a,**kw): pass
p=types.ModuleType('paho');m=types.ModuleType('paho.mqtt');c=types.ModuleType('paho.mqtt.client')
c.Client=Client;c.CallbackAPIVersion=types.SimpleNamespace(VERSION2=2)
p.mqtt=m;m.client=c;sys.modules.update({'paho':p,'paho.mqtt':m,'paho.mqtt.client':c})
import bridge
bridge.HOST=bridge.DEVICE='127.0.0.1'
b=bridge.Bridge({'discovery_prefix':'homeassistant'})
b.on_connect(b.client,None,None,types.SimpleNamespace(is_failure=False),None)
assert len([x for x in b.client.sent if x[0].endswith('/config')])==22
server=bridge.event_server(b)
threading.Thread(target=server.serve_forever,daemon=True).start()
def request(run,seq,kind,cause):
 url=f'http://127.0.0.1:8560/event?run={run}&seq={seq}&type={kind}&uptime=6.7&cause={cause}'
 try:
  return urllib.request.urlopen(url,timeout=3).status
 except urllib.error.HTTPError as e: return e.code
assert request(1,1,'boot',0)==200
assert request(2,1,'boot',147)==200
assert request(2,2,'ring_edge',147)==200
assert request(2,2,'ring_edge',147)==200
assert request(3,1,'boot',2)==200
assert request(3,2,'ring_initial',2)==200
b.connected.clear()
assert request(4,1,'boot',147)==503
b.connected.set()
assert request(4,1,'boot',147)==200
assert request(4,2,'fake',147)==400
events=[(t,json.loads(payload),kw) for t,payload,kw in b.client.sent if t in (bridge.BASE+'/ring',bridge.BASE+'/wake')]
assert [v['event_type'] for _,v,_ in events]==['power_on','motion','button','button','motion']
assert all(not kw['retain'] for _,_,kw in events)
b.set_stream(True);b.set_stream(False)
assert [x for x in b.client.sent if x[0]==bridge.BASE+'/stream'][-1][1]=='OFF'
# Existing passive dashboard has no lease; only the hold path counts.
import viewer,time
from urllib.request import Request,urlopen
def http(path,body=None,origin=None):
    headers={} if origin is None else {"Origin":origin}
    try:
        with urlopen(Request("http://127.0.0.1:8560"+path,data=body,headers=headers),timeout=3) as r:
            return r.status,r.read()
    except urllib.error.HTTPError as e:return e.code,e.read()
origin="http://127.0.0.1:8560"
def lease(run=4,uptime=7):
    return http(f"/lease?run={run}&uptime={uptime}")[1]
assert lease()==b"DENY\n"
assert http("/view")[0]==503 and http("/view/ha")[0]==503
b.viewer_api_enabled=True
assert b.boot[0]==4 and b.boot[1]==147
assert http("/view")[0]==200 and b"doorbell-hold" in http("/view")[1]
with urlopen("http://127.0.0.1:8560/view") as r:
    assert r.headers["X-Frame-Options"]=="DENY"
    assert r.headers.get("Content-Security-Policy") is None
with urlopen("http://127.0.0.1:8560/view/ha") as r:
    assert r.headers.get("X-Frame-Options") is None
    assert r.headers["Content-Security-Policy"]=="frame-ancestors http://homeassistant.local"
    assert b"IntersectionObserver" in r.read()
assert not b.views.active()  # loading either page never starts a lease
assert http("/view/start",b"","http://homeassistant.local")[0]==403 # no cross-origin direct POST
print("PASS: restricted HA frame policy, standalone still denied framing, no automatic lease and unchanged origin checks")
assert http("/view/start",b"","http://malicious.example")[0]==403
assert http("/view/start",b"")[0]==403
status,token=http("/view/start",b"",origin)
assert status==200 and len(token)==32
old_api=viewer.api_get
def fake_api(path):
    assert path=="/v3/paths/get/doorbell-hold"
    return {"name":"doorbell-hold","online":True,"readers":[{"type":"webRTCSession","id":"x"}]}
viewer.api_get=fake_api
assert lease()==b"DENY\n" # no AV
b.set_stream(True)
assert lease()==b"ALLOW\n"
assert lease(5)==b"DENY\n" and lease(uptime=120)==b"DENY\n" and lease(uptime=80)==b"DENY\n"
assert http("/lease?run=4&uptime=nan")[1]==b"DENY\n"
assert http("/lease?run=4&run=4&uptime=7")[1]==b"DENY\n"
for item in [
    {"name":"doorbell-live","online":True,"readers":[{"type":"webRTCSession","id":"x"}]},
    {"name":"doorbell-hold","online":False,"ready":True,"readers":[{"type":"webRTCSession","id":"x"}]},
    {"name":"doorbell-hold","online":True,"readers":[{"type":"rtspSession","id":"x"}]},
    {"name":"doorbell-hold","online":True,"readers":[]},
    {"name":"doorbell-hold","online":True,"readers":[{"type":"webRTCSession"}]},
]:
    viewer.api_get=lambda path,item=item:item
    assert lease()==b"DENY\n"
viewer.api_get=fake_api
assert http("/view/heartbeat",token,origin)[0]==200
assert http("/view/stop",token,origin)[0]==200
assert lease()==b"DENY\n"
assert http("/view/heartbeat",token,origin)[0]==410
status,token=http("/view/start",b"",origin)
assert status==200
b.set_stream(True)
b.last_record=time.monotonic()-3
assert lease()==b"DENY\n"
b.set_stream(True)
def failed_api(path):raise OSError("offline")
viewer.api_get=failed_api
assert lease()==b"DENY\n"
viewer.api_get=fake_api
assert request(5,1,'boot',2)==200
assert lease(5)==b"DENY\n"
viewer.api_get=old_api
# Registry expiration, peer checks and absolute page lifetime.
t=[0.0]; reg=viewer.ViewRegistry(clock=lambda:t[0])
k=reg.start("192.168.50.54");assert reg.active()
assert not reg.heartbeat("192.168.50.55",k)
assert not reg.stop("192.168.50.55",k)
t[0]=6;assert not reg.active()
k=reg.start("192.168.50.54")
for i in range(8,136,2):
    t[0]=i;assert reg.heartbeat("192.168.50.54",k)
t[0]=136;assert not reg.active()
print("PASS: intentional viewer, API actual-reader filter, expiry, origin, no stale AV/boot, failure closed")
server.shutdown();server.server_close()
print('PASS: discovery, HTTP validation, retries, edge/wake de-duplication, MQTT payload and media state')
import socket,subprocess,os
with socket.socket() as occupied:
 occupied.bind(('0.0.0.0',0)); occupied.listen(1)
 try: bridge.check_rtsp_port(occupied.getsockname()[1])
 except RuntimeError as e: assert 'unavailable' in str(e)
 else: raise AssertionError('existing listener accepted')
with socket.socket() as free:
 free.bind(('0.0.0.0',0)); port=free.getsockname()[1]
original=subprocess.Popen
# Fake MediaMTX subprocess, emits the startup log expected from v1.21.4.
def fake(*args,**kwargs):
 return original([sys.executable,'-u','-c',f'import time; print("INF [RTSP] started with listeners on :{port} (TCP/RTSP)", flush=True); time.sleep(30)'],**kwargs)
bridge.subprocess.Popen=fake
p=bridge.start_media(port,Path(__file__).with_name("mediamtx_runtime.yml"))
assert p.poll() is None; bridge.stop_media(p)
# Child exits without the readiness line; must fail even if unrelated output exists.
def bad(*args,**kwargs):
 return original([sys.executable,'-u','-c','print("ERR bind address already in use"); raise SystemExit(1)'],**kwargs)
bridge.subprocess.Popen=bad
try: bridge.start_media(port,Path(__file__).with_name("mediamtx_runtime.yml"))
except RuntimeError as e: assert 'exited' in str(e)
else: raise AssertionError('failed child reported ready')
bridge.subprocess.Popen=original
print('PASS: occupied port refusal, child startup success and child exit rejection')
