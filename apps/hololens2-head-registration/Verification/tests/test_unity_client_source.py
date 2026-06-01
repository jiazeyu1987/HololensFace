from __future__ import annotations

import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
UNITY_SCRIPTS = ROOT / "UnityClient" / "Assets" / "Scripts"
RECEIVER = UNITY_SCRIPTS / "RegistrationMessageReceiver.cs"
STATE = UNITY_SCRIPTS / "RegistrationOverlayState.cs"
LISTENER = UNITY_SCRIPTS / "RegistrationTcpListener.cs"
HUD = UNITY_SCRIPTS / "RegistrationStatusHud.cs"
MODEL_LOADER = UNITY_SCRIPTS / "RegistrationHeadModelLoader.cs"
MANUAL_CONTROLLER = UNITY_SCRIPTS / "ManualCoarseAlignmentController.cs"
MANUAL_SENDER = UNITY_SCRIPTS / "ManualInitialPoseTcpSender.cs"
MANUAL_PANEL = UNITY_SCRIPTS / "ManualCoarseAlignmentOperatorPanel.cs"


class UnityClientSourceTests(unittest.TestCase):
    def test_receiver_and_state_scripts_exist(self) -> None:
        self.assertTrue(RECEIVER.exists(), RECEIVER)
        self.assertTrue(STATE.exists(), STATE)

    def test_receiver_defines_required_overlay_states_and_json_entrypoint(self) -> None:
        text = RECEIVER.read_text(encoding="utf-8")

        for required in (
            "public RegistrationOverlayState ApplyMessageJson(string json)",
            "RegistrationOverlayStatus.Registered",
            "RegistrationOverlayStatus.Warning",
            "RegistrationOverlayStatus.Paused",
            "RegistrationOverlayStatus.Fault",
            "RegistrationOverlayStatus.Disconnected",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_receiver_gates_registered_payload_before_moving_model(self) -> None:
        text = RECEIVER.read_text(encoding="utf-8")

        for required in (
            'result.status != "Registered"',
            'source_frame != "MODEL"',
            'target_frame != "W_HL"',
            'purpose != "DISPLAY"',
            "TransformAgeLimitMs",
            "ApplyDisplayTransform",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_receiver_uses_int64_for_epoch_millisecond_timestamps(self) -> None:
        text = RECEIVER.read_text(encoding="utf-8")

        for required in (
            "public long sent_timestamp_ms;",
            "public long timestamp_ms;",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

        for forbidden in (
            r"public\s+int\s+sent_timestamp_ms\s*;",
            r"public\s+int\s+timestamp_ms\s*;",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertIsNone(re.search(forbidden, text), forbidden)

    def test_receiver_does_not_use_identity_or_empty_payload_as_registered_state(self) -> None:
        combined = "\n".join(path.read_text(encoding="utf-8") for path in (RECEIVER, STATE))

        forbidden_patterns = (
            r"Matrix4x4\.identity",
            r"RegistrationOverlayStatus\.Registered\s*;",
            r"catch\s*\([^)]*\)\s*\{\s*\}",
        )
        for pattern in forbidden_patterns:
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, combined), pattern)

    def test_receiver_exposes_explicit_head_model_binding_api(self) -> None:
        text = RECEIVER.read_text(encoding="utf-8")

        for required in (
            "public void ConfigureHeadModel(GameObject configuredHeadModel)",
            "configuredHeadModel == null",
            "Head model GameObject is required",
            "headModel = configuredHeadModel",
            "headModel.SetActive(false)",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_receiver_exposes_explicit_transform_expiration_api(self) -> None:
        text = RECEIVER.read_text(encoding="utf-8")

        for required in (
            "public RegistrationOverlayState MarkTransformExpired(int sequenceId)",
            "RegistrationOverlayStatus.Paused",
            '"TRANSFORM_EXPIRED"',
            '"PC registration transform expired before a fresh valid update arrived"',
            "headModel.SetActive(false)",
            "CurrentState = expiredState",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_receiver_exposes_explicit_fault_api_that_hides_model(self) -> None:
        text = RECEIVER.read_text(encoding="utf-8")

        for required in (
            "public RegistrationOverlayState MarkFaulted(string code, string message, int sequenceId)",
            "RegistrationOverlayStatus.Fault",
            "FailureCode = code",
            "FailureMessage = message",
            "headModel.SetActive(false)",
            "CurrentState = faultState",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_state_tracks_quality_failure_and_last_sequence(self) -> None:
        text = STATE.read_text(encoding="utf-8")

        for required in (
            "public RegistrationOverlayStatus Status",
            "public int SequenceId",
            "public float RoiConfidence",
            "public int ValidDepthPoints",
            "public float IcpFitness",
            "public float IcpInlierRmseM",
            "public string FailureCode",
            "public string FailureMessage",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_tcp_listener_script_exists_and_uses_line_based_tcp(self) -> None:
        self.assertTrue(LISTENER.exists(), LISTENER)
        text = LISTENER.read_text(encoding="utf-8")

        for required in (
            "TcpListener",
            "AcceptTcpClient",
            "ReadLine",
            "ConcurrentQueue<string>",
            "ConcurrentQueue<RegistrationOverlayState>",
            "RegistrationMessageReceiver",
            "ApplyMessageJson",
            "Update()",
            "OnDestroy()",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_tcp_listener_applies_messages_in_update_body(self) -> None:
        text = LISTENER.read_text(encoding="utf-8")
        update_body = extract_method_body(text, "private void Update()")

        self.assertIn("pendingFaults.TryDequeue", update_body)
        self.assertIn("pendingMessages.TryDequeue", update_body)
        self.assertIn("receiver.ApplyMessageJson(json)", update_body)

    def test_tcp_listener_reports_errors_as_fault_without_empty_catches(self) -> None:
        text = LISTENER.read_text(encoding="utf-8")

        for required in (
            "ReportFault",
            "RegistrationOverlayStatus.Fault",
            "TCP_LISTENER_ERROR",
            "TCP_LISTENER_STOPPED",
            "pendingFaults.Enqueue",
            'receiver.MarkFaulted("TCP_LISTENER_ERROR", ex.Message, LastNetworkState.SequenceId)',
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

        forbidden_patterns = (
            r"catch\s*\([^)]*\)\s*\{\s*\}",
            r"Matrix4x4\.identity",
        )
        for pattern in forbidden_patterns:
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, text), pattern)

    def test_tcp_listener_expires_registered_state_when_messages_stop(self) -> None:
        text = LISTENER.read_text(encoding="utf-8")
        update_body = extract_method_body(text, "private void Update()")

        for required in (
            "private const float TransformTimeoutSeconds = 0.3f",
            "private float lastMessageRealtime",
            "Time.realtimeSinceStartup",
            "LastNetworkState.Status == RegistrationOverlayStatus.Registered",
            "lastMessageRealtime > 0.0f",
            "receiver.MarkTransformExpired(LastNetworkState.SequenceId)",
            "statusHud.UpdateFromState(LastNetworkState)",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

        self.assertIn("ExpireRegisteredStateIfStale()", update_body)

    def test_tcp_listener_invalid_message_fault_hides_receiver_model_and_clears_timeout(self) -> None:
        text = LISTENER.read_text(encoding="utf-8")
        update_body = extract_method_body(text, "private void Update()")

        self.assertIn('receiver.MarkFaulted("TCP_LISTENER_ERROR", ex.Message, LastNetworkState.SequenceId)', update_body)
        self.assertIn("lastMessageRealtime = 0.0f", update_body)

    def test_status_hud_source_renders_status_quality_and_failure_states(self) -> None:
        self.assertTrue(HUD.exists(), HUD)
        text = HUD.read_text(encoding="utf-8")

        for required in (
            "public void UpdateFromState(RegistrationOverlayState state)",
            "RequireBindings()",
            "statusText",
            "qualityText",
            "failureText",
            "FormatQuality",
            "FormatFailure",
            "RoiConfidence",
            "PnpReprojectionErrorPx",
            "IcpInlierRmseM",
            "TransformAgeMs",
            "FailureCode",
            "FailureMessage",
            "CultureInfo.InvariantCulture",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

        forbidden_patterns = (
            r"catch\s*\([^)]*\)\s*\{\s*\}",
            r"Matrix4x4\.identity",
            r"return\s+true\s*;",
        )
        for pattern in forbidden_patterns:
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, text), pattern)

    def test_tcp_listener_requires_and_updates_status_hud(self) -> None:
        text = LISTENER.read_text(encoding="utf-8")
        update_body = extract_method_body(text, "private void Update()")

        for required in (
            "RegistrationStatusHud",
            "statusHud == null",
            "RegistrationStatusHud is required",
            "statusHud.UpdateFromState(LastNetworkState)",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

        self.assertIn("statusHud.UpdateFromState(LastNetworkState)", update_body)

    def test_head_model_loader_instantiates_prefab_and_binds_receiver(self) -> None:
        self.assertTrue(MODEL_LOADER.exists(), MODEL_LOADER)
        text = MODEL_LOADER.read_text(encoding="utf-8")

        for required in (
            "public GameObject LoadedHeadModel",
            "RegistrationMessageReceiver",
            "headModelPrefab",
            "modelRoot",
            "Instantiate(headModelPrefab, modelRoot)",
            "LoadedHeadModel.SetActive(false)",
            "receiver.ConfigureHeadModel(LoadedHeadModel)",
            "manualAlignmentController.ConfigureHeadModel(LoadedHeadModel)",
            "RequireBindings()",
            "Head model prefab is required",
            "Head model root Transform is required",
            "RegistrationMessageReceiver is required",
            "ManualCoarseAlignmentController is required",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

        forbidden_patterns = (
            r"catch\s*\([^)]*\)\s*\{\s*\}",
            r"GameObject\.CreatePrimitive",
            r"new\s+GameObject",
            r"Matrix4x4\.identity",
        )
        for pattern in forbidden_patterns:
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, text), pattern)

    def test_manual_coarse_alignment_controller_exports_explicit_control_pose_evidence(self) -> None:
        self.assertTrue(MANUAL_CONTROLLER.exists(), MANUAL_CONTROLLER)
        text = MANUAL_CONTROLLER.read_text(encoding="utf-8")

        for required in (
            "public sealed class ManualCoarseAlignmentController : MonoBehaviour",
            "public void ConfigureHeadModel(GameObject configuredHeadModel)",
            "public void SetDisplayToControlMapping(Matrix4x4 displayToControlMatrix)",
            "public void BeginManualAlignment(string operatorId, string manualReason)",
            "public void ApplyTranslationDeltaMeters(Vector3 deltaMeters)",
            "public void ApplyEulerRotationDeltaDegrees(Vector3 deltaEulerDegrees)",
            "public string CaptureManualInitialPoseJson(long timestampMs, float reprojectionErrorPx)",
            "ManualCoarseAlignment",
            "MODEL",
            "W_PC",
            "marker_points_used",
            "operator_id",
            "manual_reason",
            "landmark_count",
            "reprojection_error_px",
            "matrix4x4",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_manual_controller_requires_operator_mapping_model_and_finite_quality(self) -> None:
        text = MANUAL_CONTROLLER.read_text(encoding="utf-8")

        for required in (
            "Head model GameObject is required",
            "W_HL to W_PC mapping is required",
            "Operator id is required for ManualCoarseAlignment",
            "Manual alignment reason is required for ManualCoarseAlignment",
            "Manual alignment must be active before capture",
            "timestampMs < 0L",
            "reprojectionErrorPx > MaxManualReprojectionErrorPx",
            "float.IsNaN",
            "float.IsInfinity",
            "manualAlignmentActive = false",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

    def test_manual_controller_composes_display_model_pose_into_pc_control_frame(self) -> None:
        text = MANUAL_CONTROLLER.read_text(encoding="utf-8")

        for required in (
            "Matrix4x4 modelToDisplayMatrix = headModel.transform.localToWorldMatrix",
            "Matrix4x4 modelToControlMatrix = displayToControlMatrix * modelToDisplayMatrix",
            "source_frame",
            "target_frame",
            "MODEL",
            "W_PC",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

        for forbidden in (
            r"target_frame\\\"\\s*:\\s*\\\"W_HL",
            r"Matrix4x4\\.identity",
            r"catch\s*\([^)]*\)\s*\{\s*\}",
            r"return\s+true\s*;",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertIsNone(re.search(forbidden, text), forbidden)

    def test_manual_initial_pose_sender_requires_explicit_pc_endpoint_and_markerless_evidence(self) -> None:
        self.assertTrue(MANUAL_SENDER.exists(), MANUAL_SENDER)
        text = MANUAL_SENDER.read_text(encoding="utf-8")

        for required in (
            "public sealed class ManualInitialPoseTcpSender : MonoBehaviour",
            "public void ConfigureConnection(string host, int port, float timeoutSeconds)",
            "public int SendManualInitialPoseJson(string json)",
            "Manual initial pose PC host is required",
            "Manual initial pose PC port must be in range 1..65535",
            "Manual initial pose connect timeout must be positive",
            '\\"mode\\":\\"ManualCoarseAlignment\\"',
            '\\"source_frame\\":\\"MODEL\\"',
            '\\"target_frame\\":\\"W_PC\\"',
            '\\"marker_points_used\\":false',
            "Manual initial pose JSON must target W_PC",
            "TcpClient",
            "BeginConnect",
            "EndConnect",
            "Encoding.UTF8.GetBytes(json + \"\\n\")",
            "stream.Write(payload, 0, payload.Length)",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

        for forbidden in (
            r"Matrix4x4\.identity",
            r"catch\s*\([^)]*\)\s*\{\s*\}",
            r"return\s+true\s*;",
            r'"target_frame":"W_HL"',
        ):
            with self.subTest(forbidden=forbidden):
                self.assertIsNone(re.search(forbidden, text), forbidden)

    def test_manual_operator_panel_wires_buttons_to_begin_adjust_capture_and_send(self) -> None:
        self.assertTrue(MANUAL_PANEL.exists(), MANUAL_PANEL)
        text = MANUAL_PANEL.read_text(encoding="utf-8")

        for required in (
            "public sealed class ManualCoarseAlignmentOperatorPanel : MonoBehaviour",
            "ManualCoarseAlignmentController",
            "ManualInitialPoseTcpSender",
            "InputField operatorIdInput",
            "InputField manualReasonInput",
            "InputField reprojectionErrorInput",
            "Button beginButton",
            "Button captureButton",
            "beginButton.onClick.AddListener(BeginManualAlignmentFromInputs)",
            "captureButton.onClick.AddListener(CaptureAndSendManualInitialPose)",
            "public void BeginManualAlignmentFromInputs()",
            "public void CaptureAndSendManualInitialPose()",
            "manualAlignmentController.BeginManualAlignment(operatorIdInput.text, manualReasonInput.text)",
            "manualInitialPoseSender.SendManualInitialPoseJson(json)",
            "DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()",
            "float.TryParse",
            "CultureInfo.InvariantCulture",
            "ApplyTranslationDeltaMeters",
            "ApplyEulerRotationDeltaDegrees",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)

        for forbidden in (
            r"catch\s*\([^)]*\)\s*\{\s*\}",
            r"return\s+true\s*;",
            r"Matrix4x4\.identity",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertIsNone(re.search(forbidden, text), forbidden)


def extract_method_body(text: str, signature: str) -> str:
    start = text.find(signature)
    if start < 0:
        raise AssertionError(f"Missing method signature: {signature}")
    brace_start = text.find("{", start)
    if brace_start < 0:
        raise AssertionError(f"Missing opening brace for: {signature}")
    depth = 0
    for index in range(brace_start, len(text)):
        char = text[index]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[brace_start + 1 : index]
    raise AssertionError(f"Unbalanced braces for: {signature}")


if __name__ == "__main__":
    unittest.main()
