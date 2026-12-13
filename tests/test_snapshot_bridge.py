"""Exercise actual bridge.event + AV wire reader with H264 and G711."""
from test_bridge import bridge
from pathlib import Path
import socket, subprocess, tempfile, struct, threading, json, time
import snapshot, recording
opts={"discovery_prefix":"homeassistant"}
with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
    folder=Path(tmp); media=folder/"media"; media.mkdir()
    b=bridge.Bridge(opts,pir_path=folder/"pir.json",capture_path=folder/"capture.json",visual_path=folder/"visual.json")
    b.snapshots.store=snapshot.Store(media,lambda:True,0)
    b.recordings=recording.Store(enabled=False)
    b.connected.set()
    b.discovery()
    configs=[json.loads(x[1]) for x in b.client.sent if x[0].endswith('/config')]
    img=next(x for x in configs if x["unique_id"]=="lsc_ipb217_ring_snapshot")
    assert img["image_topic"]=="lsc/ipb217/snapshot/jpeg" and img["content_type"]=="image/jpeg"
    assert img["encoding"]=="" and img["default_entity_id"]=="image.lsc_ipb217_ring_snapshot"
    assert "availability_topic" not in img
    assert all(x["availability_topic"]=="lsc/ipb217/bridge" for x in configs if x is not img)
    assert any(topic.endswith("/image/lsc_ipb217_ring_snapshot/config") and kw.get("retain")
               for topic,pay,kw in b.client.sent)

    def row(run,seq,kind,cause):
        return dict(run=run,seq=seq,type=kind,cause=cause,uptime=6.5+seq)
    assert b.event(row(21,1,"boot",2))
    assert b.event(row(21,1,"boot",2))  # duplicate USB/HTTP retry
    assert b.event(row(21,2,"ring_initial",2))  # suppressed native button-wake duplicate
    data=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-f","lavfi",
        "-i","testsrc2=size=640x360:rate=15","-frames:v","1","-c:v","libx264",
        "-threads","1","-preset","ultrafast","-f","h264","pipe:1"])
    # Real native AV framing, FFmpeg live route isolated to a local null mux.
    old=bridge.ffmpeg_command
    bridge.ffmpeg_command=lambda *a,**k:["ffmpeg","-nostdin","-v","error","-f","flv","-i","pipe:0","-f","null","-"]
    try:
        a,c=socket.socketpair()
        t=threading.Thread(target=bridge.av_session,args=(a,b))
        t.start()
        with c:
            c.sendall(struct.pack("<III",len(data),0,0)+data)
            c.sendall(struct.pack("<III",256,1,0)+b"\xd5"*256)
        t.join(8);assert not t.is_alive()
        a.close()
        deadline=time.monotonic()+6
        with b.snapshots.cv:
            while b.snapshots.jobs and time.monotonic()<deadline:b.snapshots.cv.wait(.1)
        events=[json.loads(pay) for topic,pay,kw in b.client.sent if topic.endswith("/ring_snapshot")]
        assert len(events)==1 and events[0]["status"]=="ready",events
        assert len(list(media.rglob("*.jpg")))==1
        assert not b.stream
        assert b.event(row(22,1,"boot",147))
        assert b.event(row(23,1,"boot",0))
        assert len([1 for topic,pay,kw in b.client.sent if topic.endswith("/ring_snapshot")])==1
    finally:
        bridge.ffmpeg_command=old
        b.snapshots.close()
print("PASS: verified ring -> real AV socket -> JPEG, duplicate ring suppressed, PIR & power wake silent, AV finishes normally")
