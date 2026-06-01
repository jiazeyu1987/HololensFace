using System;
using System.Globalization;
using UnityEngine;
using UnityEngine.UI;

public sealed class RegistrationStatusHud : MonoBehaviour
{
    [SerializeField]
    private Text statusText;

    [SerializeField]
    private Text qualityText;

    [SerializeField]
    private Text failureText;

    [SerializeField]
    private Color registeredColor = new Color(0.0f, 0.75f, 0.35f, 1.0f);

    [SerializeField]
    private Color warningColor = new Color(1.0f, 0.82f, 0.0f, 1.0f);

    [SerializeField]
    private Color pausedColor = new Color(0.35f, 0.65f, 1.0f, 1.0f);

    [SerializeField]
    private Color faultColor = new Color(1.0f, 0.18f, 0.12f, 1.0f);

    [SerializeField]
    private Color disconnectedColor = new Color(0.62f, 0.62f, 0.62f, 1.0f);

    public RegistrationOverlayState LastRenderedState { get; private set; }

    private void Awake()
    {
        RequireBindings();
    }

    public void UpdateFromState(RegistrationOverlayState state)
    {
        if (state == null)
        {
            throw new InvalidOperationException("RegistrationOverlayState is required");
        }

        RequireBindings();
        LastRenderedState = state;
        statusText.text = FormatStatus(state);
        statusText.color = ColorForStatus(state.Status);

        if (state.Status == RegistrationOverlayStatus.Registered)
        {
            qualityText.text = FormatQuality(state);
            failureText.text = string.Empty;
            return;
        }

        qualityText.text = string.Empty;
        failureText.text = FormatFailure(state);
    }

    private void RequireBindings()
    {
        if (statusText == null)
        {
            throw new InvalidOperationException("Registration status Text binding is required");
        }
        if (qualityText == null)
        {
            throw new InvalidOperationException("Registration quality Text binding is required");
        }
        if (failureText == null)
        {
            throw new InvalidOperationException("Registration failure Text binding is required");
        }
    }

    private static string FormatStatus(RegistrationOverlayState state)
    {
        return string.Format(
            CultureInfo.InvariantCulture,
            "Status {0} | Seq {1}",
            state.Status,
            state.SequenceId);
    }

    private static string FormatQuality(RegistrationOverlayState state)
    {
        return string.Format(
            CultureInfo.InvariantCulture,
            "ROI {0:0.00} | Depth {1} | PnP {2:0.00}px | ICP {3:0.00} | RMSE {4:0.000}m | Age {5}ms | Frames {6}",
            state.RoiConfidence,
            state.ValidDepthPoints,
            state.PnpReprojectionErrorPx,
            state.IcpFitness,
            state.IcpInlierRmseM,
            state.TransformAgeMs,
            state.ConsecutivePassFrames);
    }

    private static string FormatFailure(RegistrationOverlayState state)
    {
        if (string.IsNullOrWhiteSpace(state.FailureCode))
        {
            throw new InvalidOperationException("Registration failure code is required for HUD rendering");
        }
        if (string.IsNullOrWhiteSpace(state.FailureMessage))
        {
            throw new InvalidOperationException("Registration failure message is required for HUD rendering");
        }

        return string.Format(
            CultureInfo.InvariantCulture,
            "{0}: {1}",
            state.FailureCode,
            state.FailureMessage);
    }

    private Color ColorForStatus(RegistrationOverlayStatus status)
    {
        switch (status)
        {
            case RegistrationOverlayStatus.Registered:
                return registeredColor;
            case RegistrationOverlayStatus.Warning:
                return warningColor;
            case RegistrationOverlayStatus.Paused:
                return pausedColor;
            case RegistrationOverlayStatus.Fault:
                return faultColor;
            case RegistrationOverlayStatus.Disconnected:
                return disconnectedColor;
            default:
                throw new InvalidOperationException("Unknown registration overlay status");
        }
    }
}
