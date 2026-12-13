import json,threading,urllib.request,urllib.error,tempfile,time
from pathlib import Path
from types import SimpleNamespace
from test_bridge import bridge
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/"capture.json"
 b=bridge.Bridge({"discovery_prefix":"homeassistant"},capture_path=p,pir_path=Path(tmp)/"pir.json")
 b.on_connect(b.client,None,None,SimpleNamespace(is_failure=False),None)
 cfgs={x[0].split("/")[-2]:json.loads(x[1]) for x in b.client.sent if x[0].endswith("/config")}
 assert len(cfgs)==22
 c=cfgs["lsc_ipb217_capture_window"]
 assert c["options"]==["25","30","45","60","90"] and not c["optimistic"] and not c["retain"]
 server=bridge.event_server(b)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 def req(path="/capture",run=1,up="10",extra=""):
  try:
   with urllib.request.urlopen(f"http://127.0.0.1:8560{path}?run={run}&uptime={up}{extra}",timeout=3) as r:return r.status,r.read()
  except urllib.error.HTTPError as e:return e.code,e.read()
 def command(v,retain=False):
  b.on_message(None,None,SimpleNamespace(topic=bridge.BASE+"/capture/set",retain=retain,payload=v))
 def state():return json.loads([x[1] for x in b.client.sent if x[0]==bridge.BASE+"/capture/state"][-1])
 def boot(run,cause=147):
  b.boot=(run,cause,10,time.monotonic());b.stream=True;b.last_record=time.monotonic()
 try:
  assert state()["desired"]==25 and state()["applied"] is None
  assert req()==(200,b"DENY\n")
  for v in (b"15",b"120",b"45\n"):command(v)
  command(b"60",True);assert not p.exists()
  boot(1,2);assert req()==(200,b"DENY\n")
  boot(1);assert req()==(200,b"25\n")
  assert req("/capture_result",extra="&limit=25&result=default")== (200,b"OK\n")
  assert state()["applied"]==25
  command(b"45");assert state()["desired"]==45 and state()["applied"]==25
  assert req()==(200,b"25\n") # same physical boot frozen
  boot(2);assert req(run=2)==(200,b"45\n")
  assert req("/capture_result",run=2,extra="&limit=60&result=applied")== (200,b"DENY\n")
  assert req("/capture_result",run=2,extra="&limit=45&result=applied")== (200,b"OK\n")
  assert state()["applied"]==45 and state()["status"]=="Window committed"
  command(b"90");assert state()["status"]=="Queued for next PIR wake"
  boot(3);assert req(run=3)==(200,b"90\n")
  assert req("/capture_result",run=3,extra="&limit=100&result=covered")== (200,b"OK\n")
  assert state()["applied"]==100
  boot(4);assert req(run=4,up="24")== (200,b"DENY\n")
  assert req(run=4,up="1")== (200,b"90\n") # within existing 10s event/AV tolerance
  assert req("/capture_result",run=4,extra="&limit=25&result=failed")== (200,b"OK\n") and state()["applied"] is None
  for up in ("nan","-1","120","9&run=4"):assert req(run=4,up=up)[0]==400
  bridge.DEVICE="127.0.0.2";assert req(run=4)[0]==403;bridge.DEVICE="127.0.0.1"
  b.connected.clear();assert req(run=4)==(200,b"DENY\n");b.connected.set()
  b.last_record=time.monotonic()-3;assert req(run=4)==(200,b"DENY\n")
  b2=bridge.Bridge({"discovery_prefix":"homeassistant"},capture_path=p,pir_path=Path(tmp)/"pir.json")
  assert b2.capture.desired==90 and b2.capture.applied is None
  print("PASS: discovery, persistence, default, frozen same boot, results, priority coverage, late/invalid/stale/non-PIR denial, sender restriction")
 finally:server.shutdown();server.server_close()
