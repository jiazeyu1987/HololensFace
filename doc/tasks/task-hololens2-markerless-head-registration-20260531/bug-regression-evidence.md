# Bug Regression Evidence: Boolean Matrix Values In Unity Display Payloads

## Bug Summary

Independent QA found that direct Unity display encoding could accept Python boolean values inside `TransformRecord.matrix4x4`. Because Python booleans satisfy `isinstance(value, int)`, the shared matrix contract accepted `True` and `False`; the Unity transport then converted them to `1.0` and `0.0` while flattening the matrix.

## Expected Behavior

Any boolean value in a transform matrix must fail SharedContracts validation before a transform can become a `Registered` result or Unity overlay payload. Direct Unity encoder callers and adapter callers must share the same rejection path.

## Reproduction

RED: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> FAIL, boolean matrix values were accepted by `TransformRecord.validate()` and `UnityMessageEncoder.encode()`.

## Root Cause

`SharedContracts/contracts.py` checked matrix values with `isinstance(value, (int, float))`. In Python, `bool` is a subclass of `int`, so boolean transform evidence passed the numeric check and was later serialized by the transport as floats.

## Regression Tests

- `test_transform_matrix_rejects_boolean_values`
- `test_encoder_rejects_boolean_display_matrix_values`

## Fix

`_validate_matrix4x4()` now rejects `isinstance(value, bool)` before accepting numeric matrix evidence. The fix is centralized in SharedContracts so both `TransformRecord.validate()` and direct `UnityMessageEncoder.encode()` reject the same invalid input.

## GREEN Evidence

- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py` -> PASS, 24 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 8 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py` -> PASS, 32 tests.
- GREEN: `python -m unittest apps\hololens2-head-registration\Verification\tests\test_shared_contracts.py apps\hololens2-head-registration\Verification\tests\test_unity_transport.py apps\hololens2-head-registration\Verification\tests\test_unity_client_source.py apps\hololens2-head-registration\Verification\tests\test_unity_display_adapter.py` -> PASS, 44 tests.
- GREEN: `python -m unittest discover -s apps\hololens2-head-registration\Verification\tests -p "test_*.py"` -> PASS, 159 tests.
- GREEN: production no-fallback/no-mock audit -> PASS, no matches.
- GREEN: `python apps\hololens2-head-registration\Verification\check_prereqs.py --json` -> PASS fail-fast behavior, command exits non-zero and reports the expected missing local prerequisites.

## Risk And Scope

Scope is limited to transform matrix validation in SharedContracts and direct Unity display encoding. Real Unity compile/runtime, HoloLens deployment, Open3D runtime execution, and outdoor E2E remain blocked by missing prerequisites.

## Blockers And Follow-Up

No remaining blocker for this regression after the SharedContracts fix. Real-device validation still requires Unity/UWP tooling, Visual Studio UWP/MSBuild, CMake, Conda Python 3.9.16 environment, Open3D, local prerequisite config, HoloLens 2 Research Mode access, head model assets, and real outdoor RGB/depth/pose data.
