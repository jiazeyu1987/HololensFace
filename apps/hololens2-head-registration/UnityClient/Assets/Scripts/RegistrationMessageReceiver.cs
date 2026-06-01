using System;
using UnityEngine;

public sealed class RegistrationMessageReceiver : MonoBehaviour
{
    private const int TransformAgeLimitMs = 300;

    [SerializeField]
    private GameObject headModel;

    [SerializeField]
    private bool hideModelOnFailure = true;

    public RegistrationOverlayState CurrentState { get; private set; } = new RegistrationOverlayState
    {
        Status = RegistrationOverlayStatus.Disconnected,
        FailureCode = "DISCONNECTED",
        FailureMessage = "No PC registration message has been received"
    };

    public void ConfigureHeadModel(GameObject configuredHeadModel)
    {
        if (configuredHeadModel == null)
        {
            throw new InvalidOperationException("Head model GameObject is required");
        }

        headModel = configuredHeadModel;
        headModel.SetActive(false);
    }

    public RegistrationOverlayState MarkTransformExpired(int sequenceId)
    {
        if (sequenceId < 0)
        {
            throw new InvalidOperationException("Expired transform sequence id must be non-negative");
        }

        RegistrationOverlayState expiredState = new RegistrationOverlayState
        {
            Status = RegistrationOverlayStatus.Paused,
            SequenceId = sequenceId,
            FailureCode = "TRANSFORM_EXPIRED",
            FailureMessage = "PC registration transform expired before a fresh valid update arrived"
        };
        if (hideModelOnFailure && headModel != null)
        {
            headModel.SetActive(false);
        }
        CurrentState = expiredState;
        return CurrentState;
    }

    public RegistrationOverlayState MarkFaulted(string code, string message, int sequenceId)
    {
        if (string.IsNullOrWhiteSpace(code))
        {
            throw new InvalidOperationException("Fault code is required");
        }
        if (string.IsNullOrWhiteSpace(message))
        {
            throw new InvalidOperationException("Fault message is required");
        }
        if (sequenceId < 0)
        {
            throw new InvalidOperationException("Fault sequence id must be non-negative");
        }

        RegistrationOverlayState faultState = new RegistrationOverlayState
        {
            Status = RegistrationOverlayStatus.Fault,
            SequenceId = sequenceId,
            FailureCode = code,
            FailureMessage = message
        };
        if (hideModelOnFailure && headModel != null)
        {
            headModel.SetActive(false);
        }
        CurrentState = faultState;
        return CurrentState;
    }

    public RegistrationOverlayState ApplyMessageJson(string json)
    {
        if (string.IsNullOrWhiteSpace(json))
        {
            throw new InvalidOperationException("Unity registration message JSON is required");
        }

        UnityDisplayMessageDto message = JsonUtility.FromJson<UnityDisplayMessageDto>(json);
        if (message == null || message.result == null)
        {
            throw new InvalidOperationException("Unity registration message result is required");
        }

        if (message.message_type != "RegistrationResult")
        {
            throw new InvalidOperationException("Unity message_type must be RegistrationResult");
        }

        if (message.sequence_id < 0 || message.sent_timestamp_ms < 0L)
        {
            throw new InvalidOperationException("Unity message sequence and timestamp must be non-negative");
        }

        RegistrationResultDto result = message.result;
        if (result.status != "Registered")
        {
            CurrentState = BuildFailureState(result, message.sequence_id);
            if (hideModelOnFailure && headModel != null)
            {
                headModel.SetActive(false);
            }
            return CurrentState;
        }

        TransformDto transform = result.transform;
        if (transform == null)
        {
            throw new InvalidOperationException("Registered Unity overlay requires a transform");
        }

        if (transform.source_frame != "MODEL" || transform.target_frame != "W_HL" || transform.purpose != "DISPLAY")
        {
            throw new InvalidOperationException("Registered Unity overlay requires a MODEL to W_HL DISPLAY transform");
        }

        QualityMetricsDto quality = RequireQuality(result.quality);
        ValidateQuality(quality);
        Matrix4x4 displayTransform = ParseMatrix(transform.matrix4x4);
        ApplyDisplayTransform(displayTransform);

        CurrentState = BuildRegisteredState(message.sequence_id, quality, displayTransform);
        return CurrentState;
    }

    private void ApplyDisplayTransform(Matrix4x4 displayTransform)
    {
        if (headModel == null)
        {
            throw new InvalidOperationException("Head model GameObject is required");
        }

        Vector3 position = new Vector3(displayTransform.m03, displayTransform.m13, displayTransform.m23);
        Quaternion rotation = displayTransform.rotation;
        headModel.transform.SetPositionAndRotation(position, rotation);
        headModel.SetActive(true);
    }

    private static RegistrationOverlayState BuildRegisteredState(int sequenceId, QualityMetricsDto quality, Matrix4x4 transform)
    {
        return new RegistrationOverlayState
        {
            Status = RegistrationOverlayStatus.Registered,
            SequenceId = sequenceId,
            RoiConfidence = quality.roi_confidence,
            ValidDepthPoints = quality.valid_depth_points,
            PnpReprojectionErrorPx = quality.pnp_reprojection_error_px,
            IcpFitness = quality.icp_fitness,
            IcpInlierRmseM = quality.icp_inlier_rmse_m,
            TransformAgeMs = quality.transform_age_ms,
            ConsecutivePassFrames = quality.consecutive_pass_frames,
            FailureCode = "",
            FailureMessage = "",
            LastDisplayTransform = transform
        };
    }

    private static RegistrationOverlayState BuildFailureState(RegistrationResultDto result, int sequenceId)
    {
        if (result.failure == null)
        {
            throw new InvalidOperationException("FailureState is required for Unity non-registered overlay states");
        }

        RegistrationOverlayStatus status;
        switch (result.status)
        {
            case "Warning":
                status = RegistrationOverlayStatus.Warning;
                break;
            case "Paused":
                status = RegistrationOverlayStatus.Paused;
                break;
            case "Fault":
                status = RegistrationOverlayStatus.Fault;
                break;
            default:
                throw new InvalidOperationException("Unknown Unity registration status");
        }

        return new RegistrationOverlayState
        {
            Status = status,
            SequenceId = sequenceId,
            FailureCode = result.failure.code,
            FailureMessage = result.failure.message
        };
    }

    private static QualityMetricsDto RequireQuality(QualityMetricsDto quality)
    {
        if (quality == null)
        {
            throw new InvalidOperationException("Unity registration quality metrics are required");
        }
        return quality;
    }

    private static void ValidateQuality(QualityMetricsDto quality)
    {
        if (quality.roi_confidence < 0.75f)
        {
            throw new InvalidOperationException("Unity overlay rejected low ROI confidence");
        }
        if (quality.valid_depth_points < 1500)
        {
            throw new InvalidOperationException("Unity overlay rejected insufficient depth points");
        }
        if (quality.pnp_reprojection_error_px > 8.0f)
        {
            throw new InvalidOperationException("Unity overlay rejected high PnP reprojection error");
        }
        if (quality.icp_fitness < 0.45f)
        {
            throw new InvalidOperationException("Unity overlay rejected low ICP fitness");
        }
        if (quality.icp_inlier_rmse_m > 0.02f)
        {
            throw new InvalidOperationException("Unity overlay rejected high ICP RMSE");
        }
        if (quality.transform_age_ms > TransformAgeLimitMs)
        {
            throw new InvalidOperationException("Unity overlay rejected stale transform");
        }
        if (quality.consecutive_pass_frames < 3)
        {
            throw new InvalidOperationException("Unity overlay rejected insufficient consecutive passing frames");
        }
    }

    private static Matrix4x4 ParseMatrix(float[] values)
    {
        if (values == null || values.Length != 16)
        {
            throw new InvalidOperationException("Unity overlay matrix4x4 must contain 16 values");
        }

        Matrix4x4 matrix = new Matrix4x4();
        matrix.m00 = values[0];
        matrix.m01 = values[1];
        matrix.m02 = values[2];
        matrix.m03 = values[3];
        matrix.m10 = values[4];
        matrix.m11 = values[5];
        matrix.m12 = values[6];
        matrix.m13 = values[7];
        matrix.m20 = values[8];
        matrix.m21 = values[9];
        matrix.m22 = values[10];
        matrix.m23 = values[11];
        matrix.m30 = values[12];
        matrix.m31 = values[13];
        matrix.m32 = values[14];
        matrix.m33 = values[15];
        return matrix;
    }

    [Serializable]
    private sealed class UnityDisplayMessageDto
    {
        public string message_type;
        public int sequence_id;
        public long sent_timestamp_ms;
        public RegistrationResultDto result;
    }

    [Serializable]
    private sealed class RegistrationResultDto
    {
        public string status;
        public TransformDto transform;
        public QualityMetricsDto quality;
        public FailureDto failure;
    }

    [Serializable]
    private sealed class TransformDto
    {
        public string source_frame;
        public string target_frame;
        public string purpose;
        public float[] matrix4x4;
        public long timestamp_ms;
        public QualityMetricsDto quality;
    }

    [Serializable]
    private sealed class QualityMetricsDto
    {
        public float roi_confidence;
        public int valid_depth_points;
        public float pnp_reprojection_error_px;
        public float icp_fitness;
        public float icp_inlier_rmse_m;
        public int transform_age_ms;
        public int consecutive_pass_frames;
    }

    [Serializable]
    private sealed class FailureDto
    {
        public string code;
        public string severity;
        public string message;
        public long timestamp_ms;
    }
}
