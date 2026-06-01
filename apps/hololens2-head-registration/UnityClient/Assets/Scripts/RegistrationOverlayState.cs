using UnityEngine;

public enum RegistrationOverlayStatus
{
    Disconnected,
    Registered,
    Warning,
    Paused,
    Fault
}

public sealed class RegistrationOverlayState
{
    public RegistrationOverlayStatus Status;
    public int SequenceId;
    public float RoiConfidence;
    public int ValidDepthPoints;
    public float PnpReprojectionErrorPx;
    public float IcpFitness;
    public float IcpInlierRmseM;
    public int TransformAgeMs;
    public int ConsecutivePassFrames;
    public string FailureCode;
    public string FailureMessage;
    public Matrix4x4 LastDisplayTransform;
}
