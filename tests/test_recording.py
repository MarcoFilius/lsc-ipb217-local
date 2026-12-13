"""Real FFmpeg tee regression, persistent-file naming and storage safeguards."""
from test_bridge import bridge
import recording
from pathlib import Path
import tempfile,socket,subprocess,time,json,shutil,types
root=Path(__file__).resolve().parent
def validate_mp4(path):
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))
    assert {(s['codec_type'],s['codec_name']) for s in info['streams']}=={('video','h264'),('audio','aac')}
    assert float(info['format']['duration'])>2
    assert subprocess.run(['ffmpeg','-v','error','-i',str(path),'-f','null','-']).returncode==0
def new_port():
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));return sock.getsockname()[1]
def rtsp_sink(url,out):
    return subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','warning','-y','-rtsp_flags','listen','-rtsp_transport','tcp','-i',url,'-map','0','-c','copy',str(out)],stderr=subprocess.PIPE)
with tempfile.TemporaryDirectory(dir=root) as tmp:
    d=Path(tmp);media=d/'media';media.mkdir()
    store=recording.Store(media=media,mounted=lambda:True,min_free_mb=0)
    assert recording.Store(media=media,mounted=lambda:False).prepare() is None
    assert recording.Store(media=media,mounted=lambda:True,min_free_mb=10**9).prepare() is None
    assert recording.Store(media=media,mounted=lambda:True,enabled=False).prepare() is None
    inp=d/'input.flv'
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','lavfi','-i',
            'testsrc2=size=640x360:rate=15','-f','lavfi','-i','sine=frequency=440:sample_rate=8000',
            '-t','3','-c:v','libx264','-profile:v','baseline','-tune','zerolatency','-g','15',
            '-pix_fmt','yuv420p','-c:a','pcm_alaw','-ar','8000','-f','flv',str(inp)],check=True)
    def run(kind):
        ports=[new_port() for _ in range(3)]
        outs=[d/f'{kind}-{i}.mkv' for i in range(3)]
        n=3 if kind in ('normal','file_fail') else 0
        ps=[rtsp_sink(f'rtsp://127.0.0.1:{port}/doorbell',out) for port,out in zip(ports[:n],outs[:n])]
        time.sleep(.35)
        rec=store.prepare();assert rec and not rec.final.exists()
        if kind=='file_fail':
            # Output fails independently; change only generated destination,
            # to a missing parent directory (rather than risking actual disk).
            rec=recording.Recording(d/'not-a-folder'/'test.mp4',rec.final)
        cmd=bridge.ffmpeg_command(ports[0],intentional_view=True,record=rec)
        cmd[cmd.index('pipe:0')]=str(inp)
        cmd[-1]=cmd[-1].replace(f':{ports[0]}/doorbell-live',f':{ports[1]}/doorbell').replace(f':{ports[0]}/doorbell-hold',f':{ports[2]}/doorbell')
        try:
            result=subprocess.run(cmd,capture_output=True,timeout=20)
            assert result.returncode==0,result.stderr.decode()
            for proc,out,codec in zip(ps,outs,['aac','opus','opus']):
                proc.communicate(timeout=10)
                info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(out)]))
                assert {(s['codec_type'],s['codec_name']) for s in info['streams']}=={('video','h264'),('audio',codec)}
            if kind!='file_fail':
                store.finish(rec,result.returncode,2.9)
                assert rec.final.exists() and not rec.pending.exists()
                validate_mp4(rec.final)
            else:assert not rec.final.exists()
            print('PASS:',kind, 'RTSP outputs healthy' if n else 'all RTSP listeners absent, archive still saved')
            return rec
        finally:
            for proc in ps:
                if proc.poll() is None:proc.kill();proc.wait()
    normal=run('normal')
    independent=run('record_only')
    assert normal.final!=independent.final
    run('file_fail')
    # Partial and invalid files remain distinct; previous recording untouched.
    rec=store.prepare();shutil.copyfile(normal.final,rec.pending)
    store.finish(rec,1,4)
    partial=rec.final.with_name(rec.final.stem+'_partial.mp4')
    assert partial.exists();validate_mp4(partial)
    rec=store.prepare();rec.pending.write_bytes(b'not a media file')
    store.finish(rec,1,0);assert rec.final.with_suffix('.incomplete').read_bytes()==b'not a media file'
    rec=store.prepare();store.finish(rec,0,0);assert not rec.pending.exists()
    assert normal.final.exists()
    print('PASS: unique archive, reserve guard, incomplete file preservation and no old recording deletion')

    # Recover interrupted own file; leave unrelated file untouched.
    rec=store.prepare();shutil.copyfile(normal.final,rec.pending)
    unrelated=rec.pending.with_name(".unrelated.recording.mp4");unrelated.write_bytes(b"keep")
    store.recover()
    assert rec.final.with_name(rec.final.stem+"_partial.mp4").exists()
    assert unrelated.read_bytes()==b"keep"
    # Network filesystem fallback preserves data and refuses collisions.
    rec=store.prepare();rec.pending.write_bytes(b"test link fallback")
    original=recording.os.link
    import errno
    def no_link(*a):raise OSError(errno.EOPNOTSUPP,"unsupported")
    recording.os.link=no_link
    try:
        store.promote(rec.pending,rec.final)
        assert rec.final.read_bytes()==b"test link fallback" and not rec.pending.exists()
        rec.pending.write_bytes(b"new")
        try:store.promote(rec.pending,rec.final)
        except FileExistsError:pass
        else:raise AssertionError("overwrote existing media")
        assert rec.final.read_bytes()==b"test link fallback" and rec.pending.read_bytes()==b"new"
    finally:recording.os.link=original
    print("PASS: recovery of interrupted file, unrelated media left intact, no-overwrite filesystem fallback")

    # Exercise the actual AV listener with the same record protocol as the
    # doorbell. No viewer and no RTSP listener. Two consecutive wake streams.
    import struct,threading
    source=inp.read_bytes()
    pos=13; records=[]; config=b''
    while pos+15<=len(source):
        kind=source[pos];n=int.from_bytes(source[pos+1:pos+4],'big')
        ts=int.from_bytes(source[pos+4:pos+7],'big')+(source[pos+7]<<24)
        payload=source[pos+11:pos+11+n];pos+=15+n
        if kind==9 and payload[1]==0:
            avcc=payload[5:];i=6;ns=[]
            for _ in range(avcc[5]&31):
                size=int.from_bytes(avcc[i:i+2],'big');i+=2;ns.append(avcc[i:i+size]);i+=size
            count=avcc[i];i+=1
            for _ in range(count):
                size=int.from_bytes(avcc[i:i+2],'big');i+=2;ns.append(avcc[i:i+size]);i+=size
            config=b''.join(b'\x00\x00\x00\x01'+n for n in ns)
        elif kind==9 and payload[1]==1:
            i=5;raw=config if payload[0]>>4==1 else b''
            while i<len(payload):
                size=int.from_bytes(payload[i:i+4],'big');i+=4
                raw+=b'\x00\x00\x00\x01'+payload[i:i+size];i+=size
            records.append((0,ts,raw))
        elif kind==8:
            data=payload[1:]
            for i in range(0,len(data)-255,256):
                records.append((1,ts+i//8,data[i:i+256]))
    b=bridge.Bridge({'discovery_prefix':'homeassistant'})
    b.viewer_api_enabled=True;b.rtsp_port=new_port()
    b.recordings=recording.Store(media=media/'network',mounted=lambda:True,min_free_mb=0)
    b.recordings.media.mkdir()
    server=socket.socket();server.bind(('127.0.0.1',0));server.listen()
    worker=threading.Thread(target=bridge.av_loop,args=(server,b),daemon=True);worker.start()
    def send(rows):
        with socket.create_connection(server.getsockname()) as c:
            start=time.monotonic()
            for k,ts,data in rows:
                time.sleep(max(0,start+ts/2000-time.monotonic()))
                c.sendall(struct.pack('<III',len(data),k,ts)+data)
            c.shutdown(socket.SHUT_WR);c.settimeout(10)
            assert c.recv(1)==b''
    try:
        send(records[:1])
        assert not list(b.recordings.media.rglob('*.mp4'))
        send(records);send(records)
        files=list(b.recordings.media.rglob('*.mp4'))
        assert len(files)==2 and all(not p.name.startswith('.') and '_partial' not in p.name for p in files),files
        for f in files:validate_mp4(f)
        assert worker.is_alive() and not b.stream and not b.views.active()
        print('PASS: real doorbell-protocol TCP listener, two separate complete recordings, no viewer or RTSP needed')
    finally:
        bridge.STOP.set();worker.join(2);server.close()
