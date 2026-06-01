using System;
using System.Globalization;
using UnityEngine;
using UnityEngine.UI;

public sealed class ManualCoarseAlignmentOperatorPanel : MonoBehaviour
{
    [SerializeField]
    private ManualCoarseAlignmentController manualAlignmentController;

    [SerializeField]
    private ManualInitialPoseTcpSender manualInitialPoseSender;

    [SerializeField]
    private InputField operatorIdInput;

    [SerializeField]
    private InputField manualReasonInput;

    [SerializeField]
    private InputField reprojectionErrorInput;

    [SerializeField]
    private Button beginButton;

    [SerializeField]
    private Button captureButton;

    [SerializeField]
    private Button nudgeLeftButton;

    [SerializeField]
    private Button nudgeRightButton;

    [SerializeField]
    private Button nudgeUpButton;

    [SerializeField]
    private Button nudgeDownButton;

    [SerializeField]
    private Button nudgeForwardButton;

    [SerializeField]
    private Button nudgeBackButton;

    [SerializeField]
    private Button yawLeftButton;

    [SerializeField]
    private Button yawRightButton;

    [SerializeField]
    private float translationStepMeters = 0.005f;

    [SerializeField]
    private float rotationStepDegrees = 1.0f;

    public int LastManualInitialPoseBytesSent { get; private set; }

    private void Awake()
    {
        RequireBindings();
        beginButton.onClick.AddListener(BeginManualAlignmentFromInputs);
        captureButton.onClick.AddListener(CaptureAndSendManualInitialPose);
        nudgeLeftButton.onClick.AddListener(NudgeLeft);
        nudgeRightButton.onClick.AddListener(NudgeRight);
        nudgeUpButton.onClick.AddListener(NudgeUp);
        nudgeDownButton.onClick.AddListener(NudgeDown);
        nudgeForwardButton.onClick.AddListener(NudgeForward);
        nudgeBackButton.onClick.AddListener(NudgeBack);
        yawLeftButton.onClick.AddListener(YawLeft);
        yawRightButton.onClick.AddListener(YawRight);
    }

    public void BeginManualAlignmentFromInputs()
    {
        RequireBindings();
        manualAlignmentController.BeginManualAlignment(operatorIdInput.text, manualReasonInput.text);
    }

    public void CaptureAndSendManualInitialPose()
    {
        RequireBindings();
        float reprojectionErrorPx = ParseReprojectionErrorPx();
        string json = manualAlignmentController.CaptureManualInitialPoseJson(
            DateTimeOffset.UtcNow.ToUnixTimeMilliseconds(),
            reprojectionErrorPx);
        LastManualInitialPoseBytesSent = manualInitialPoseSender.SendManualInitialPoseJson(json);
    }

    public void NudgeLeft()
    {
        ApplyTranslation(-translationStepMeters, 0.0f, 0.0f);
    }

    public void NudgeRight()
    {
        ApplyTranslation(translationStepMeters, 0.0f, 0.0f);
    }

    public void NudgeUp()
    {
        ApplyTranslation(0.0f, translationStepMeters, 0.0f);
    }

    public void NudgeDown()
    {
        ApplyTranslation(0.0f, -translationStepMeters, 0.0f);
    }

    public void NudgeForward()
    {
        ApplyTranslation(0.0f, 0.0f, translationStepMeters);
    }

    public void NudgeBack()
    {
        ApplyTranslation(0.0f, 0.0f, -translationStepMeters);
    }

    public void YawLeft()
    {
        ApplyRotation(0.0f, -rotationStepDegrees, 0.0f);
    }

    public void YawRight()
    {
        ApplyRotation(0.0f, rotationStepDegrees, 0.0f);
    }

    private void ApplyTranslation(float x, float y, float z)
    {
        RequirePositiveSteps();
        manualAlignmentController.ApplyTranslationDeltaMeters(new Vector3(x, y, z));
    }

    private void ApplyRotation(float x, float y, float z)
    {
        RequirePositiveSteps();
        manualAlignmentController.ApplyEulerRotationDeltaDegrees(new Vector3(x, y, z));
    }

    private float ParseReprojectionErrorPx()
    {
        string value = reprojectionErrorInput.text;
        float reprojectionErrorPx;
        if (!float.TryParse(value, NumberStyles.Float, CultureInfo.InvariantCulture, out reprojectionErrorPx))
        {
            throw new InvalidOperationException("Manual reprojection error input must be numeric");
        }
        if (float.IsNaN(reprojectionErrorPx) || float.IsInfinity(reprojectionErrorPx) || reprojectionErrorPx < 0.0f)
        {
            throw new InvalidOperationException("Manual reprojection error input must be finite and non-negative");
        }
        return reprojectionErrorPx;
    }

    private void RequireBindings()
    {
        if (manualAlignmentController == null)
        {
            throw new InvalidOperationException("ManualCoarseAlignmentController binding is required");
        }
        if (manualInitialPoseSender == null)
        {
            throw new InvalidOperationException("ManualInitialPoseTcpSender binding is required");
        }
        if (operatorIdInput == null)
        {
            throw new InvalidOperationException("Manual operator id InputField is required");
        }
        if (manualReasonInput == null)
        {
            throw new InvalidOperationException("Manual reason InputField is required");
        }
        if (reprojectionErrorInput == null)
        {
            throw new InvalidOperationException("Manual reprojection error InputField is required");
        }
        RequireButton(beginButton, "Manual begin Button is required");
        RequireButton(captureButton, "Manual capture Button is required");
        RequireButton(nudgeLeftButton, "Manual nudge left Button is required");
        RequireButton(nudgeRightButton, "Manual nudge right Button is required");
        RequireButton(nudgeUpButton, "Manual nudge up Button is required");
        RequireButton(nudgeDownButton, "Manual nudge down Button is required");
        RequireButton(nudgeForwardButton, "Manual nudge forward Button is required");
        RequireButton(nudgeBackButton, "Manual nudge back Button is required");
        RequireButton(yawLeftButton, "Manual yaw left Button is required");
        RequireButton(yawRightButton, "Manual yaw right Button is required");
        RequirePositiveSteps();
    }

    private static void RequireButton(Button button, string message)
    {
        if (button == null)
        {
            throw new InvalidOperationException(message);
        }
    }

    private void RequirePositiveSteps()
    {
        if (float.IsNaN(translationStepMeters) ||
            float.IsInfinity(translationStepMeters) ||
            translationStepMeters <= 0.0f)
        {
            throw new InvalidOperationException("Manual translation step must be positive");
        }
        if (float.IsNaN(rotationStepDegrees) ||
            float.IsInfinity(rotationStepDegrees) ||
            rotationStepDegrees <= 0.0f)
        {
            throw new InvalidOperationException("Manual rotation step must be positive");
        }
    }
}
