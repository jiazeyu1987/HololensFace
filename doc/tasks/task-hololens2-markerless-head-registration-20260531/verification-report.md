# Independent Verification Report: Display Transform Slice

Date: 2026-06-01
Verifier role: Independent QA/TDD gate
Scope: Display-transform slice only.

## Objective

Verify that PC registration control output remains `MODEL -> W_PC CONTROL`, Unity overlay payloads require `MODEL -> W_HL DISPLAY`, and `RegistrationService/unity_display_adapter.py` composes the explicit `W_PC -> W_HL` display mapping with `MODEL -> W_PC` registration output without mock success or silent fallback behavior.

## Commands

- `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py`
  - Result: PASS, 42 tests.
- `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"`
  - Result: PASS, 157 tests.
- `rg -n -i "mock|fake|dummy|sample|placeholder|fallback|graceful|degrade|Matrix4x4\.identity|return true|success|passing\(|failing\(" apps\hololens2-head-registration\RegistrationService apps\hololens2-head-registration\SharedContracts apps\hololens2-head-registration\UnityClient\Assets\Scripts`
  - Result: PASS, no matches.
- `python apps\hololens2-head-registration\Verification\check_prereqs.py --json`
  - Result: EXPECTED FAIL FAST. Missing Unity Editor with UWP/HoloLens Build Support, Visual Studio 2022 UWP/MSBuild tooling, CMake, Conda, Python 3.9.16 conda environment, Open3D, and `apps\hololens2-head-registration\Verification\prereqs.local.json`.
- Manual probe: direct `UnityMessageEncoder.encode(...)` with a `MODEL -> W_HL DISPLAY` transform containing boolean matrix values.
  - Result: FAIL. Payload encoded and booleans were serialized as `1.0` / `0.0`.

## Evidence

- PC pipeline keeps control-space output: `apps/hololens2-head-registration/RegistrationService/registration_pipeline.py` validates initial pose as `MODEL -> W_PC` and forwards ICP `registration_result`.
- Unity contract now requires overlay-space output: `apps/hololens2-head-registration/SharedContracts/contracts.py` validates registered Unity messages as `MODEL -> W_HL DISPLAY`.
- Unity receiver enforces the same display-space requirement before applying the transform: `apps/hololens2-head-registration/UnityClient/Assets/Scripts/RegistrationMessageReceiver.cs`.
- Adapter composes `W_PC -> W_HL` with `MODEL -> W_PC` and emits `MODEL -> W_HL DISPLAY`: `apps/hololens2-head-registration/RegistrationService/unity_display_adapter.py`.

## Findings

- RESOLVED: Direct Unity transport previously accepted boolean transform matrix values outside the adapter path. `SharedContracts/contracts.py` now rejects `isinstance(value, bool)` before accepting numeric matrix evidence, and direct Unity encoder regression coverage proves the payload is rejected before serialization.

## Decision

PASS for the display-transform slice after matrix boolean values were rejected in the shared transform contract and direct Unity encoder path was covered by regression tests.

## Follow-Up Verification

- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py` -> PASS, 24 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 8 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 32 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 44 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 159 tests.
- GREEN: production no-fallback/no-mock scan -> PASS, no matches.
- GREEN: `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> expected fail-fast result; missing Unity/UWP, Visual Studio UWP/MSBuild, CMake, Conda Python 3.9.16 runtime, Open3D, and `prereqs.local.json`.

## Residual Risk To Document

The direct matrix boolean risk is fixed. The broader real-device risk remains: Unity/UWP, conda Python 3.9.16, Open3D, HoloLens Research Mode config, and real outdoor RGB/depth data are not available on this workstation yet.
