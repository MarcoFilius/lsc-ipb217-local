# Operation, network security and troubleshooting

The camera sleeps on battery. No ping, no active stream and no fresh
battery reading are normal during standby. The snapshot is historical
and should remain visible. Use a ring or PIR movement for a new session.

## Normal use

- Live tab: displays the WebRTC path while Media receiving is on; short
  initialization delay is normal. Direct browser URL:
  http://<HA-IP>:28889/doorbell-live?muted=false&controls=true
- VLC: RTSP over TCP at rtsp://<HA-IP>:28554/doorbell.
- Optional extended-view page: http://<HA-IP>:8560/view. Start explicitly
  while a natural wake is taking place, stop when finished. It cannot
  remotely wake a sleeping doorbell and must not be left running.
- Ring snapshot: persistent image card and separate archive in HA Media.
  Allow brief time for clock settling/snapshot conversion.
- Settings are queued and checked on later natural wakes. "Requested"
  does not necessarily mean physically applied; check reported/result.
- Audio test: only press when live. The test transmits three brief tones.
- Battery is a voltage-derived estimate updated on wake, not realtime.
  Frequent waking, longer capture or weak Wi-Fi can reduce battery life.
- Keep track of HA's disk. Manually manage recordings/snapshots under
  Media > Local media > lsc_doorbell as needed. Reserve threshold defaults
  to 2048 MiB and is checked at capture start, not a hard disk quota.
  SD diagnostics also accumulate. Power off before removing the card and
  regularly back up/delete old v26_run_* folders if needed. Do not reset
  numbering while the same bridge process is running (dedup uses run IDs).
  Restart the bridge after installing a fresh SD.

## Problems and checks

| Symptom | Checks |
| --- | --- |
| No compatibility report | Ensure FAT32, exact root test_shell folder, LF script, enough boot time. Stop if hook not present. |
| Hash mismatch | Unsupported firmware. Power off, remove SD. Do not bypass checks. |
| No ping even during wake | Confirm native Wi-Fi enrollment, 2.4 GHz WPA2, antenna, AP client list and DHCP reservation. For local enrollment require both commit success logs and cold boot without enrollment SD. |
| Bridge won't start | Check local app build logs, MQTT credentials in HA configuration, HA IP and port conflicts. |
| MQTT authentication failure after reinstall | Open app Configuration; explicitly re-enter/check `mqtt_username` and `mqtt_password` (may not prompt during reinstall), broker host/port, save/restart, verify MQTT connection/discovery. Do not reset doorbell. |
| Local enrollment refusal or incomplete write | Retain private recovery/backup; share only sanitized status lines. Do not bypass checks, rerun commit cards or restore raw MTD blindly. See [local enrollment](LOCAL_ENROLLMENT.md). |
| Events only, no AV | Verify TCP 8556 device->HA, stream files, native socket and media_status.txt; avoid captive or guest isolation. |
| AV but no events | Check TCP 8560, source IP reservation, MQTT connection, event_status.txt and send_1.txt. |
| RTC overlay says 1970 | Check WebRTC enabled and port 28889, successful event/AV, HA wall time, v271_clock.txt / v271_time_sync.txt. First frames may be early fallback. |
| Live video delayed | Try direct WebRTC or VLC while awake; HA page loading and keyframe interval add startup delay. HLS can be slower than the wake window. |
| VLC audio works, dashboard silent | Unmute direct WebRTC/player; browser autoplay restrictions and unsupported codec can matter. |
| Speaker has no audible output | Test while stream active; confirm configured receiver IP matched both binaries via configure.py, UDP8557 is allowed, native audio volume. |
| Snapshot saved, entity unavailable | Confirm bridge 0.38.3, MQTT discovery image ID, broker retain, refreshed dashboard. Check SNAPSHOT image published/result ready. New still only on a true ring. |
| Notification but no photo | See SNAPSHOT result; no-frame/storage/worker failure intentionally yields text-only. HA panel links to latest still rather than embedding it. |
| No new MP4 | Check recording_enabled, writable persistent /media mount, free space, bridge logs. A partial/incomplete clip may be retained. |
| PIR setting rejected | Stock PIR baseline differs or wake too late. Do not patch the guard; leave native setting. |
| Unexpected sleep behavior | Disable optional markers (while powered off), restore original card or remove SD. |

In the original hardware testing, Windows occasionally reported an SD card
as RAW after removal. The cause was not established; it is not proof of
anti-modification behavior. Always power off before removing and safely
eject from the PC. If Windows asks to format, do not accept if important
data is on the card. Make a read-only recovery image or use competent
recovery tools; formatting destroys data. If only reinstall files are
needed, use a spare known-good FAT32 card and keep the old one untouched.
Do not apply raw disk offsets or flash another device's image.

## Privacy / LAN controls

Isolate the doorbell and trusted HA host; allow only the documented
directions/ports and DHCP as needed. Restrict trusted viewers and management
clients. No Internet port forwards. The HTTP control, RTSP, and native
speaker transports are not encrypted/authenticated as Internet services;
source-IP checks do not protect against a hostile LAN. Keep router/firewall,
HAOS and broker properly maintained. The public sample does not add remote
access or expose /media via a public static route. For HTTPS/mixed content
use an appropriate trusted local deployment; do not turn off browser
protections.

MQTT credentials are entered in HA add-on configuration on first install
and checked on reinstall. The separate local enrollment uses a private
Wi-Fi file and owner-specific backup; never share either. Use a dedicated
account and restrict broker access; the MQTT latest JPEG is retained on
the broker and recordings contain private video/audio. Manage permissions,
disk backups, and applicable privacy requirements. Don't upload files from
/media, MQTT broker persistence, HA backups, SD run logs or any flash dump
to a public issue. Redact MACs, addresses, cloud identifiers and credentials
from anything shared. Prefer minimal sanitized log lines to entire archives.

## Removing the project

Power off and remove SD; the native firmware is still installed.
Stop the bridge and automation. Keep or delete your own recordings as
desired. MQTT discovery and latest JPEG are retained; when permanently
removing, delete the appropriate retained discovery/image topics using
authorized broker tooling, and clean up HA device/entities if needed.
Do not clear unrelated MQTT topics. Removing the project does not
automatically undo preferences or Wi-Fi enrollment persisted by stock firmware.
