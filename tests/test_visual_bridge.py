import json,threading,urllib.request,urllib.error,tempfile,time
from pathlib import Path
from types import SimpleNamespace
from test_bridge import bridge
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/"visual.json"
 b=bridge.Bridge({"discovery_prefix":"homeassistant"},capture_path=Path(tmp)/"capture.json",pir_path=Path(tmp)/"pir.json",visual_path=p)
 b.on_connect(b.client,None,None,SimpleNamespace(is_failure=False),None)
 cfgs={x[0].split("/")[-2]:json.loads(x[1]) for x in b.client.sent if x[0].endswith("/config")}
 assert len(cfgs)==22
 c=cfgs["lsc_ipb217_watermark_mode"]
 assert c["options"]==["Native","On","Off"] and not c["optimistic"] and not c["retain"]
 server=bridge.event_server(b)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 def req(path="/visual",run=1,up="10",extra="&values=1,1,1,0,1,0,47,1"):
  try:
   with urllib.request.urlopen(f"http://127.0.0.1:8560{path}?run={run}&uptime={up}{extra}",timeout=3) as r:return r.status,r.read()
  except urllib.error.HTTPError as e:return e.code,e.read()
 def command(v,retain=False):
  b.on_message(None,None,SimpleNamespace(topic=bridge.BASE+"/visual/set",retain=retain,payload=v))
 def state():return json.loads([x[1] for x in b.client.sent if x[0]==bridge.BASE+"/visual/state"][-1])
 def boot(run,cause=147):
  b.boot=(run,cause,10,time.monotonic());b.stream=True;b.last_record=time.monotonic()
 try:
  assert state()["desired"]=="Native" and state()["watermark"]=="Unknown"
  assert req()==(200,b"KEEP\n")
  boot(1,0);assert req()==(200,b"KEEP\n")
  assert state()["status_led"]=="On" and state()["ir_state"]=="Day"
  command(b"Off",True);command(b"bad");assert not p.exists()
  command(b"Off");assert state()["desired"]=="Off" and state()["watermark"]=="On"
  assert req()==(200,b"KEEP\n") # no repeat for same boot
  boot(2);assert req(run=2)==(200,b"0\n")
  assert req(run=2)==(200,b"KEEP\n")
  assert req("/visual_result",2,extra="&actual=1&outcome=verified")== (200,b"KEEP\n")
  assert req("/visual_result",2,extra="&actual=0&outcome=verified")== (200,b"OK\n")
  assert state()["watermark"]=="Off" and state()["watermark_preference"]=="On"
  boot(3,2);assert req(run=3,extra="&values=1,1,1,0,1,1,22,2")== (200,b"KEEP\n")
  assert state()["watermark"]=="Unknown" and state()["ir_state"]=="Infrared night"
  command(b"On");boot(4);assert req(run=4,extra="&values=1,1,1,0,1,0,47,0")== (200,b"1\n")
  assert req("/visual_result",4,extra="&actual=2&outcome=failed")== (200,b"OK\n")
  command(b"Native");boot(5);assert req(run=5)==(200,b"KEEP\n")
  assert state()["desired"]=="Native"
  for up in ("nan","-1","120","9&run=5"):assert req(run=5,up=up)[0]==400
  assert req(run=5,extra="&values=1,1,1,0,1,0,47,3")[0]==400
  assert req(run=5,extra="&values=1,1,1,0,1,0,47,1,2")[0]==400
  command(b"Off")
  boot(6);assert req(run=6,up="21")== (200,b"KEEP\n")
  b.connected.clear();assert req(run=6)==(200,b"KEEP\n");b.connected.set()
  bridge.DEVICE="127.0.0.2";assert req(run=6)[0]==403;bridge.DEVICE="127.0.0.1"
  b2=bridge.Bridge({"discovery_prefix":"homeassistant"},visual_path=p)
  assert b2.visual.desired=="Off" and b2.visual.actual==2
  print("PASS: visual discovery, passive default, explicit persistent request, one grant per boot, readback validation, stale/invalid/unavailable denied, sender restricted")
 finally:server.shutdown();server.server_close()
