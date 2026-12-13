"""Run standalone: python tests/test_configure.py"""
import hashlib
import ipaddress
from pathlib import Path
import sys
import tempfile
import struct
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import configure as c
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    for n, (ha, dev) in enumerate((("10.42.7.18","10.42.7.99"),
          ("172.16.1.2","172.16.1.254"),("192.168.50.20","192.168.50.10"),
          ("192.168.50.10","192.168.50.20"))):
        p=c.generate(ha,dev,f"http://{ha}:8123","cet",d/str(n))
        sd=p/"SD"; addon=p/"HAOS/lsc_doorbell"
        assert (sd/"receiver_ip.txt").read_text().strip()==ha
        assert (sd/"v271_timezone.txt").read_text().strip()==c.TZ["cet"]
        for name in c.RECEIVERS:
            raw=(c.TEMPLATE/"SD"/name).read_bytes()
            b=(sd/name).read_bytes()
            for offset,word,octet in zip(c.COMPARES,c.WORDS,ipaddress.ip_address(ha).packed):
                assert struct.unpack_from("<I",b,offset)[0]==word&~255|octet
            assert all(i in c.COMPARES for i,(a,z) in enumerate(zip(raw,b)) if a!=z)
        assert f'HOST = "{ha}"' in (addon/"bridge.py").read_text()
        assert f'DEVICE = "{dev}"' in (addon/"bridge.py").read_text()
        assert f'http://{ha}:28889' in (p/"home-assistant/dashboard.yaml").read_text()
        prefix=ha.rsplit(".",1)[0]+"."
        for name in ("v26_events.sh","v34_battery.sh","v352_pir.sh","v371_visual.sh"):
            assert prefix+"*" in (sd/name).read_text()
        for name in ("v271_clock.sh","v30_hold.sh"):
            assert f'= {ha} ]' in (sd/name).read_text()
        assert f'{prefix}0/24' in (addon/"mediamtx.yml").read_text()
        assert f'{prefix}0/24' in (addon/"viewer.py").read_text()
        assert 'mqtt_password: ""' in (addon/"config.yaml").read_text()
    for ha,dev,origin in (("8.8.8.8","8.8.8.9","http://homeassistant.local"),
          ("192.168.1.0","192.168.1.2","http://homeassistant.local"),
          ("192.168.1.1","192.168.2.2","http://homeassistant.local"),
          ("192.168.1.1","192.168.1.1","http://homeassistant.local"),
          ("192.168.1.1","192.168.1.2","http://user:secret@example.com"),
          ("192.168.1.1","192.168.1.2","http://example.com/path")):
        try: c.validate(ha,dev,origin)
        except ValueError: pass
        else: raise AssertionError("invalid profile accepted")
    try: c.generate("192.168.1.1","192.168.1.2",c.EXAMPLE_ORIGIN,"utc",d/"0")
    except ValueError: pass
    else: raise AssertionError("overwrite accepted")
    try: c.patch_receiver(b"corrupt","receiver_arm",ipaddress.ip_address("10.1.1.1"))
    except ValueError: pass
    else: raise AssertionError("unverified binary accepted")
print("PASS: validated private LAN profiles, swapped IPs, synchronized text config, exact ARM compares, no overwrite, invalid profiles rejected")
