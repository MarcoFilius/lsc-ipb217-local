import json,threading,urllib.request,urllib.error,tempfile
from pathlib import Path
from types import SimpleNamespace
from test_bridge import bridge
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/"desired.json"
 b=bridge.Bridge({"discovery_prefix":"homeassistant"},pir_path=p)
 b.on_connect(b.client,None,None,SimpleNamespace(is_failure=False),None)
 configs={x[0].split("/")[-2]:json.loads(x[1]) for x in b.client.sent if x[0].endswith("/config")}
 assert len(configs)==22
 c=configs["lsc_ipb217_pir_sensitivity"]
 assert c["options"]==["Low","Medium","High"] and not c["optimistic"] and not c["retain"]
 server=bridge.event_server(b)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 def req(path="/pir",run=1,up="9.4",native="1,15,0,3,0,1,1,0"):
  try:
   with urllib.request.urlopen(f"http://127.0.0.1:8560{path}?run={run}&uptime={up}&bytes={native}",timeout=3) as r:return r.status,r.read()
  except urllib.error.HTTPError as e:return e.code,e.read()
 def command(v,retain=False):
  b.on_message(None,None,SimpleNamespace(topic=bridge.BASE+"/pir/set",retain=retain,payload=v))
 def state():
  return json.loads([x for x in b.client.sent if x[0]==bridge.BASE+"/pir/state"][-1][1])
 try:
  assert req()==(200,b"KEEP\n") and state()["reported"]=="Medium" and state()["desired"] is None
  command(b"High",True);command(b"Off");assert not p.exists()
  command(b"High");assert json.loads(p.read_text())=={"desired":"High"}
  assert state()["reported"]=="Medium" and state()["status"]=="Queued for next wake"
  assert req(run=2)==(200,b"0\n") and state()["reported"]=="Medium"
  assert req("/pir_result",run=2,native="1,15,0,3,0,0,1,0")== (200,b"KEEP\n")
  assert state()["reported"]=="High" and state()["status"]=="RAM verified; next wake checks"
  assert req(run=3,native="1,15,0,3,0,0,1,0")== (200,b"KEEP\n") and state()["status"]=="Matches on wake"
  command(b"Low")
  assert req(run=4,native="1,15,0,3,0,0,1,0")== (200,b"2\n")
  assert req(run=4,up="16",native="1,15,0,3,0,0,1,0")== (200,b"KEEP\n")
  assert req(run=5,native="1,30,0,3,0,0,1,0")== (200,b"KEEP\n") and "Unexpected" in state()["status"]
  assert req(run=6,native="0,15,0,3,0,0,1,0")== (200,b"KEEP\n")
  for native in ("1,15,0,3,0,256,1,0","1,2","evil","1,15,0,3,0,2,1,0&extra=1"):
   assert req(native=native)[0]==400
  bridge.DEVICE="127.0.0.2";assert req()[0]==403;bridge.DEVICE="127.0.0.1"
  b.connected.clear();assert req()[0]==503;b.connected.set()
  b2=bridge.Bridge({"discovery_prefix":"homeassistant"},pir_path=p)
  assert b2.pir.desired=="Low" and b2.pir.reported is None
  assert b2.pir.observe(8,10,(1,15,0,3,0,0,1,0))==b"2\n"
  print("PASS: discovery, nonoptimistic selection, persistent choice, ignore retained and invalid commands, correct request/result, no late/unsafe writes, sender restriction")
 finally:
  server.shutdown();server.server_close()
