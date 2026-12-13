from pathlib import Path
import sys, threading, time
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'template/HAOS/lsc_doorbell'))
import snapshot
# Distinct early and late images; no physical waiting required.
clock=[100.0]
sent=[]; logs=[]; decoded=[]
class Store:
    def save(self,jpeg,stamp,ring_id):
        return "/media/local/"+ring_id+".jpg"
def decode(frame):
    decoded.append(frame)
    return b'jpeg'
def publish(t,p,r=False):
    sent.append((t,p,r))
def settled():
    end=time.monotonic()+2
    with m.cv:
        while m.jobs and time.monotonic()<end:m.cv.wait(.1)
        assert not m.jobs
m=snapshot.Manager("test",publish,Store(),logger=lambda *x:logs.append(x),
                   decoder=decode,clock=lambda:clock[0])
def row(run,seq=1,kind="boot"):
    return dict(run=run,seq=seq,type=kind,cause=2,uptime=10)
config=(b'\x67sps',b'\x68pps')
early=b'\x00\x00\x01\x65early'
late=b'\x00\x00\x01\x65late'
m.on_boot(row(1));s=m.start_session();m.request(row(1))
clock[0]=100.5;m.observe(s,early,config)
assert not decoded
with m.cv:
    j=next(iter(m.jobs.values()));assert j.fallback_frame and not j.frame
clock[0]=104.2;m.observe(s,late,config);settled()
assert decoded[-1].endswith(b'late')
assert any(x[:2]==("SNAPSHOT selected","settled") for x in logs)
# Already-awake ring needs no delay.
clock[0]=105;m.request(row(1,2,"ring_edge"));m.observe(s,late,config);settled()
assert decoded[-1].endswith(b'late')
# If the doorbell sleeps too soon, use the early same-ring fallback.
m.end_session(s);clock[0]=120;m.on_boot(row(2));s=m.start_session();m.request(row(2))
clock[0]=120.5;m.observe(s,early,config);m.end_session(s);settled()
assert decoded[-1].endswith(b'early')
assert any(x[:2]==("SNAPSHOT selected","early_fallback") for x in logs)
# Deadline without later IDR also uses the early frame, not a stale wake.
clock[0]=140;m.on_boot(row(3));s=m.start_session();m.request(row(3))
clock[0]=140.2;m.observe(s,early,config)
clock[0]=149
with m.cv:m.cv.notify_all()
settled();assert decoded[-1].endswith(b'early')
# No cross-wake image, still text-only if an old connection offers an IDR.
clock[0]=160;m.on_boot(row(4));m.request(row(4))
clock[0]=165;m.observe(s,late,config)
clock[0]=169
with m.cv:m.cv.notify_all()
settled();assert sent[-1][1]["status"]=="no_frame"
m.close()
print("PASS: cold wake prefers delayed IDR, awake ring immediate, early fallback bounded, no cross-wake frame")
