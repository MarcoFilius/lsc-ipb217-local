# Release notes and publication checklist

## Candidate v0.38.3

Physical reference unit: single LSC IPB217, 6.9.46 / build 2026-08-03.
V38.3 reference bridge fixed retained historical snapshot availability;
user verified new JPEG after ring from standby, correct timestamp, visible
dashboard card. The stable SD combination is V36.1 full SD with V37.1
timestamp worker and V27.2 corrected time sync. Prior confirmed behavior:
live video/audio, native sleep/wake, ring edge/boot distinction, HA storage,
battery telemetry, PIR selection, timed motion window and speaker test.
This is the tested reference baseline, not a certification for other units.

Publication-only changes:
- Combined the SD and HA sources into a single clean template.
- Replaced specific development network addresses with illustrative private
  addresses and introduced offline configurable private-/24 generation.
- Added read-only compatibility SD and top-level app_media fingerprint check.
- Removed unused V35/V35.1 legacy workers and V29.1 fallback hold experiment;
  baseline media helpers remain for V30-disabled fallback.
- Defaulted the public template clock timezone to UTC; CET remains optional.
- MIT license selected for project-created materials; third-party rights excluded.
- Added metadata-free owner-supplied retail box photos and labelled specifications.
- No new device functionality. Dashboard remains the clean HA-only version.

## Validation

The configuration generator was tested with private address profiles from all
three RFC1918 ranges, swapped sample IPs, malformed/unusable networks,
existing output refusal and exact four-word ARM compare mutation. Text
network config, LAN filters and dashboard URLs are checked.
The original bridge regression scripts were run with mocked MQTT, loopback
HTTP, real FFmpeg/ffprobe media conversion, AV wire parsing and snapshot tests.
Nineteen generated/derived project ARM helpers were rebuilt and compared
byte-for-byte. Shell syntax checks passed. The synthetic tone file was
verified as a three-tone test sample, not recorded speech.

Only one physical doorbell is available to the developer. No second
factory-state unit is available to validate a fresh onboarding. Not tested
here: new Docker build on standalone HAOS, first onboarding on a different
unit, physical networking after the new generator/custom profile, fresh
install with the combined publication SD, or unsupported firmware.
The owner should repeat the acceptance checklist on the reference unit
with a newly generated install before declaring the publication stable.
Do not claim universal compatibility or a proven completely cloud-free
factory onboarding.

## Before making the repository public

1. Review the README and MIT LICENSE, copyright attribution and
   third-party notices before making the repository public.
2. Use this clean tree as a **new** repository (don't push the old
   development workspace or its history). Do not include install/,
   private backups, recordings, logs, actual router setup, credentials,
   app screenshots, or vendor firmware. Only the two reviewed owner-supplied
   retail packaging photos are intentional public image assets.
3. Check the SHA256SUMS inventory, inspect the staged file list and
   run a credential scan before making any commit public.
   .gitignore is a precaution, not a credential sanitizer.
4. On GitHub create a repository with your chosen name, e.g.
   lsc-ipb217-local. Upload the contents of this directory (README at root)
   or initialize Git from this directory and use your own authenticated
   Git remote. Keep the initial repository private until reviewed.
   Suggested release tag: v0.38.3. Label as experimental, single-build
   compatibility. Attach only a clean archive of this tree, not a generated
   owner-specific installation or the original flash dump.
5. Ask contributors to report the two native executable fingerprints and
   sanitized symptoms, not full dumps, device identities or recordings.
6. Optional next milestones (not completed): broader firmware support,
   factory-state local Wi-Fi onboarding, full HA talkback, automatic
   storage retention.

The archive was prepared for the owner's review. Nothing was published,
pushed to a Git remote or posted publicly by the assistant.

## Unified bridge beta (planned successor)

The new project will use a single Home Assistant bridge with independent IPB217
and IPC271 model support. The reference combined test used one physical device
of each model with independent recording durations, local media and events.
Additional physical solar units and the new repository's clean installation
remain to be validated. The existing standalone app version is unchanged.

See [the planned unified repository](https://github.com/MarcoFilius/lsc-camera-local).
Keep the legacy bridge and releases available for rollback, and stop the old
bridge before starting the unified app. Do not copy private device artifacts
into either repository. See [PUBLICATION_PRIVACY.md](PUBLICATION_PRIVACY.md).
