# Verification Tools

This directory contains the hard gates and evidence exporters for the HoloLens 2 markerless head-registration prototype.

## Tools

- `check_prereqs.py`: validates local tools, HoloLens 2 setup, upstream fork lock, head model metadata, and real outdoor RGB/depth prerequisites.
- `run_field_acceptance.py`: runs the real acceptance sequence: prerequisite gate, UnityClient preparation, Unity UWP build, PC FieldSession, report export, and media evidence references.
- `recording_manifest.py`: validates that field recording manifests describe real HoloLens 2 RGB/depth/pose data and that referenced files exist.
- `session_report.py`: builds a field-session report only when transform, latency, failure-event, recording, and media evidence files are present and contract-valid.

## Required Local Config

Create `prereqs.local.json` from `prereqs.example.json` on the test machine. Do not commit device IPs, certificates, subject assets, or field recording paths.

## Expected Commands

```powershell
python apps\hololens2-head-registration\Verification\check_prereqs.py --json
python apps\hololens2-head-registration\Verification\run_field_acceptance.py --unity-editor C:\Path\To\Unity.exe --config apps\hololens2-head-registration\Verification\prereqs.local.json --finish-at 2026-06-01T12:00:00+08:00 --report-output D:\ProjectPackage\Dr.Ma\data\hololens_sessions\outdoor-001\field-report.json --screenshot D:\ProjectPackage\Dr.Ma\data\hololens_sessions\outdoor-001\media\overlay.png
python apps\hololens2-head-registration\Verification\session_report.py <session.json> <report.json>
```

The prerequisite command must exit non-zero while required tools, device setup, head model files, or real recording data are absent.
