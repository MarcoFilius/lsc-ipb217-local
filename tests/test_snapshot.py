import datetime as dt
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'template/HAOS/lsc_doorbell'))
import snapshot
snapshot.CLOCK_SETTLE=0
from av import Mux,nals

def capture_source():
    return subprocess.check_output(["ffmpeg","-nostdin","-v","error","-f","lavfi",
        "-i","testsrc2=size=2304x1296:rate=10","-frames:v","1","-c:v","libx264",
        "-threads","1","-preset","ultrafast","-tune","zerolatency","-f","h264","pipe:1"])
data=capture_source()
mux=Mux(io.BytesIO())
mux.record(0,0,data)
assert mux.count[0]==1
assert any(x[0]&31==5 for x in nals(data))

def event(run=1,seq=1,cause=2,kind="boot"):
    return dict(run=run,seq=seq,cause=cause,type=kind,uptime=7.0)
def wait_jobs(m):
    deadline=time.monotonic()+6
    with m.cv:
        while m.jobs and time.monotonic()<deadline:
            m.cv.wait(.1)
        assert not m.jobs
def results(sent):return [x[1] for x in sent if x[0].endswith("/ring_snapshot")]
with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
    d=Path(d);media=d/"media";media.mkdir()
    store=snapshot.Store(media,lambda:True,0)
    sent=[]
    def publish(topic,payload,retain=False):
        sent.append((topic,payload,retain))
    m=snapshot.Manager("lsc/ipb217",publish,store)
    # Power/motion on its own produces no notification or picture.
    m.on_boot(event(cause=147))
    s=m.start_session()
    m.observe(s,data,mux.config)
    assert not sent and not list(media.rglob("*.jpg"))
    # Ring while already awake.
    m.request(event(seq=2,cause=147,kind="ring_edge"))
    m.observe(s,data,mux.config);wait_jobs(m)
    r=results(sent)[-1];assert r["status"]=="ready" and r["image"].startswith("/media/local/lsc_doorbell/snapshots/")
    path=media/r["image"].removeprefix("/media/local/")
    assert path.is_file() and path.read_bytes().startswith(b"\xff\xd8")
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(path)]))
    assert info["streams"][0]["width"]==960 and info["streams"][0]["height"]==540
    assert sent[-2][0].endswith("/snapshot/jpeg") and sent[-2][2] is True
    assert not sent[-1][2]
    # Button wake new stream, stale predecessor must not feed the new capture.
    m.on_boot(event(2));m.request(event(2))
    m.observe(s,data,mux.config)
    assert len(results(sent))==1
    m.end_session(s);s2=m.start_session()
    m.observe(s2,data,mux.config);wait_jobs(m)
    r2=results(sent)[-1];assert r2["status"]=="ready" and r2["image"]!=r["image"]
    assert len(list(media.rglob("*.jpg")))==2 and path.is_file()
    # No previous frame and missing media => text-only results.
    snapshot.WAIT=.12
    m.request(event(2,2,kind="ring_edge"));wait_jobs(m)
    assert results(sent)[-1]["status"]=="no_frame" and not results(sent)[-1]["image"]
    # New connection before boot is associated when event arrives.
    m2=snapshot.Manager("lsc/ipb217",publish,store)
    s3=m2.start_session();m2.on_boot(event(3));m2.request(event(3))
    m2.observe(s3,data,mux.config);wait_jobs(m2)
    assert results(sent)[-1]["status"]=="ready"
    m3=snapshot.Manager("lsc/ipb217",publish,snapshot.Store(media,lambda:False,0))
    m3.on_boot(event(4));s4=m3.start_session();m3.request(event(4))
    m3.observe(s4,data,mux.config);wait_jobs(m3)
    assert results(sent)[-1]["status"]=="capture_failed"
    # Ring without boot association still gets text.
    m3.request(event(9));wait_jobs(m3);assert results(sent)[-1]["status"]=="no_frame"
    # Unusable frame never overwrites a previous file.
    try: snapshot.encode(b"not h264")
    except (subprocess.SubprocessError,ValueError): pass
    else: raise AssertionError("invalid frame accepted")
    # Explicit protection against writing through a directory symlink.
    other=d/"outside";other.mkdir();bad=d/"bad";bad.mkdir();(bad/"lsc_doorbell").symlink_to(other,target_is_directory=True)
    try: snapshot.Store(bad,lambda:True,0).save(path.read_bytes(),dt.datetime.now(dt.timezone.utc),"test")
    except OSError:pass
    else:raise AssertionError("symlink accepted")
    assert not list(other.rglob("*"))
    for mgr in (m,m2,m3):mgr.close()
print("PASS: real 2304x1296 H264 -> 960x540 JPEG, same-run only, unique files, motion silent, no frame and storage fallback, symlink refusal")
