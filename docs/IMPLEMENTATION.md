# Technical implementation

## End-to-end architecture

```mermaid
flowchart LR
  subgraph Bell["Battery doorbell (unchanged native firmware)"]
    B["app_boot / native MCU wake & power"]
    M["app_media / sensor, microphone, speaker"]
    SD["SD test_shell/diagnostic.sh"]
    E["Guarded ARM probes + event workers"]
    A["AV extractor"]
    R["Speaker receiver"]
    B --> SD
    B --> E
    M -->|"Native loopback TCP 5002"| A
    R -->|"Native loopback UDP 5002"| M
    SD --> E
    SD --> A
    SD --> R
  end
  subgraph HA["Home Assistant OS"]
    P["Python bridge"]
    F["FFmpeg (FLV input)"]
    X["MediaMTX"]
    Q["Mosquitto / MQTT"]
    D["HA dashboard & automation"]
    S["Persistent /media"]
    P --> F
    F --> X
    F --> S
    P -->|"Retained latest JPEG + event"| Q
    P -->|"Unique JPEG"| S
    Q --> D
    X -->|"WebRTC video/audio"| D
    D -->|"MQTT speaker/test"| Q
    Q --> P
  end
  E -->|"HTTP TCP 8560"| P
  A -->|"TCP 8556 H264 + G711"| P
  P -->|"UDP 8557 G711"| R
  E -->|"HTTP Date TCP 28889"| X
```

The stock applications, camera sensor, Wi-Fi configuration, native sleeping
and native chime remain in control. The SD diagnostic entry is invoked by
the stock test hook (not an OTA update). Each natural wake starts a separate
set of bounded helpers, which stop on native sleep or their limits.
The SD files are not a replacement firmware.

## Native AV extraction

The camera's internal transport uses native messages on loopback TCP 5002.
The project ARM extractor opens a packet socket restricted to the loopback
interface/native stream, parses native fragment framing (0x68 0x68 magic,
16-byte fragment header and individual fragment sizes) and reassembles
complete media messages. It filters the selected stream, tracks sequence
gaps, buffers H.264 SPS/PPS, and restarts output on a decodable IDR after
loss or reconnect. It captures G.711 A-law microphone frames separately.

The extractor pushes records to HA via TCP 8556. Wire format is little
endian, 12-byte header followed by payload:

| Offset | Length | Field |
| --- | --- | --- |
| 0 | 4 | Payload length |
| 4 | 4 | Kind: 0 video, 1 audio |
| 8 | 4 | Native timestamp in milliseconds |
| 12 | Variable | Annex-B H.264 access unit or A-law audio |

Video and audio use native timing, normalized to the first decodable video
frame. The host parser bounds lengths and input, waits for video+audio
before starting FFmpeg, and supplies FLV tags through a bounded writer.
The native TCP helper has a bounded nonblocking queue; after disconnect it
drops old frames and waits for a fresh keyframe. V30 raises media helper
caps to approximately 135s to accommodate the 120s native monitor cap.
The bridge does not continuously poll/wake a sleeping device.

FFmpeg remuxes H.264 without transcoding video and converts microphone
audio to AAC for RTSP and MP4 and normally Opus for WebRTC (G.711 fallback
if configured/available). MediaMTX provides LAN RTSP and WebRTC paths.
The passive dashboard subscribes to the live path; it is not a lease.
Browser autoplay permissions may require unmuting manually.

## Native wake cause and ring events

The specific app_boot memory layout was identified by prior static
analysis and observed hardware runs. Read-only probes sample boot cause
at 0x2bdc1c and native ding-dong worker flag at 0x21df28.
Observed causes: 0x00 power-on, 0x93 PIR, 0x02 button-from-sleep.
The flag transitions from zero to one identify ring edges when already
awake. A native initial ring flag on a button wake is suppressed, because
the boot cause already identifies the same real ring.

The SD script sends HTTP events with run number, sequence, uptime, kind and
boot cause; boot events use bounded delivery retries, while edges are
single sends. The bridge checks source IP, validates fields, de-duplicates
run/sequence retries and publishes MQTT events. It associates media with
the current boot. The sampled native worker may coalesce extremely rapid
rings, and QoS1 is not an exactly-once guarantee across process restart.
Ping is not itself a ring/PIR signal.

## Battery, PIR and visual state

- Battery: read-only fixed-size native cache at 0x2bdc30, secondary word and
  flag word. Report voltage and power mode to HA once per wake (bounded
  retry). Percent uses the vendor voltage thresholds, not a coulomb
  counter; it is approximate and last-known during sleep.
- PIR: read eight native bytes using the precise firmware layout. HA's
  requested sensitivity is saved in /data/pir_selection.json. One guarded
  command can change only the known sensitivity byte after the next
  natural wake, if other bytes match the confirmed baseline. Low=2,
  Medium=1, High=0. Unknown configuration, failed request, mismatched
  mappings or late wake means no write. Stock persistence may retain
  sensitivity; the MCU threshold is not measured directly.
- Motion window: HA selection 25/30/45/60/90 seconds is stored in
  /data/capture_window.json. Ordinary PIR wake has a native monitor limit
  of 25 seconds. The guarded V30 helper checks the exact running process,
  native monitor stack signature/PC/flags/old timeout/monotonic deadline
  before changing a single saved timeout RAM word. A ring while PIR-awake
  reserves approximately 90 seconds from the ring (capped to boot +120s).
  Other boot causes use native timing. No sleeping shutdown bypass or flash
  write. Actual video duration can differ from the monitor limit.
- Optional viewer: an explicit Start viewing action on /view plus a current
  WebRTC reader on doorbell-hold and fresh AV can renew a short bounded
  awake reservation during a PIR wake. Closing/hiding view, heartbeat
  loss or stopping the viewer stops renewals. Absolute boot cap 120s.
  Removed from the default dashboard at owner's preference.
- Clock: independent SD worker after successful event ACK and transmitted
  AV fetches MediaMTX's HTTP Date header (GET HTML, no media-reader
  creation) on TCP 28889; parses UTC using shell builtins because the
  factory BusyBox lacks awk. Sets Linux wall clock once when offset >2s;
  writes timezone only on demonstrably RAM-backed /etc/TZ. Allowed years
  2025–2037, allowed timezone UTC0 or Central European rule only.
- Watermark: Native/On/Off request stored in /data/visual_selection.json;
  verified app_media/boot fingerprint, mapping, ownership of local UDP
  port and readback gates. Sends a fixed native loopback OSD request
  only when needed on a natural wake; no camera process code patch.
  First frames can show the original preference before application.
- Status LED / anti-flicker / manual night vision: not exposed in the
  default dashboard. LED experiment omitted; native auto IR stays intact.
  Existing read-only native visual telemetry still has MQTT entities.

The runtime RAM writes are narrow but are not risk-free; a changed build,
unexpected scheduling or hardware differences can invalidate assumptions.
Never bypass guards. The original firmware is never copied to the SD.

## Speaker / reverse audio

A HA test button publishes a local MQTT PRESS command. The bridge sends
320-byte A-law chunks paced at 40ms intervals from the HA IP to the
doorbell UDP 8557, only when there is fresh AV. The ARM receiver accepts
only that single source IP, wraps the audio into native loopback UDP 5002
messages and stops on native sleep/timeout. This supports audio playback
as physically verified with speech and tones. The bundled test.alaw is
a generated three-tone sample (approximately 440/660/880 Hz), not
recorded speech. HA microphone capture and general duplex talk-back are
not implemented in the published bridge.

## HA records and ring snapshots

When enabled, each received AV session goes to both live output and a
persistent fragmented MP4 in /media/lsc_doorbell/YYYY-MM-DD/ (UTC date).
Output uses a unique hidden in-progress file and promotes it on validation
with ffprobe; partial or incomplete recordings may be retained.
The bridge attempts recovery of interrupted files on restart. Free-space
reserve and mount/path checks protect against writing to container root.
No automatic deletion or retention age policy.

On a true ring, a bounded independent snapshot worker selects a decodable
IDR from the matching run. For a cold wake it prefers a frame >=4s after
boot event receipt to give the clock time to settle; an early frame is
fallback if no later one is available before the eight-second deadline.
The 960px-wide JPEG is stored under
/media/lsc_doorbell/snapshots/YYYY-MM-DD/ with a unique filename. It does
not trigger new streams or camera wakes. A retained raw JPEG is published
to lsc/ipb217/snapshot/jpeg; a separate non-retained ring_snapshot result
contains a ring ID and media link/status. MQTT image discovery intentionally
has no bridge availability topic: a last-known still remains valid after
stream disconnect. Other entities retain bridge availability semantics.
HA's persistent notification links to the last-ring image entity and the
media directory. No publicly served /www photo or mobile push.

## Ports and local data

| Port | Direction / purpose |
| --- | --- |
| 8556 TCP | Doorbell -> HA, AV records |
| 8560 TCP | Doorbell -> HA, local events/telemetry/readback/lease; optional browser view |
| 8557 UDP | HA -> doorbell, speaker playback |
| 28554 TCP | HA / LAN player, RTSP/TCP (configurable) |
| 28889 TCP | LAN browser and doorbell -> HA, WebRTC HTML/WHEP and clock HTTP Date |
| 28189 UDP | LAN browser <-> HA, WebRTC ICE/media |
| 29997 TCP | HA loopback only, MediaMTX API |
| 1883 TCP | HA bridge -> MQTT broker, authenticated local MQTT (configurable) |

MQTT base is lsc/ipb217. Discovery publishes 22 entity configs under
homeassistant by default. Commands ignore retained messages. Status,
requested settings and latest JPEG are retained; ring/wake events and
snapshot result are not. MQTT authentication is configured privately
in HA. Device HTTP/AV filtering is by configured address; MediaMTX
reads allowed from localhost/private configured /24, publisher localhost.

The publication config generator patches those exact literal addresses,
the LAN /24 filters, dashboard URLs and the checked ARM source-IP guard.
The V38.3 integration configurator does not provision Wi-Fi. The optional,
separate [factory-reset local enrollment](LOCAL_ENROLLMENT.md) uses the
guarded native PARAM save and scoped SDK database changes to persist
direct-connect WLAN state in stock firmware. A multi-device discovery
mechanism is not implemented. No third-party vendor executable is shipped.
