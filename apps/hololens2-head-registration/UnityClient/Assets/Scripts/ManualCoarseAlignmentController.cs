using System;
using System.Globalization;
using System.Text;
using UnityEngine;

public sealed class ManualCoarseAlignmentController : MonoBehaviour
{
    private const float MaxManualReprojectionErrorPx = 8.0f;

    private GameObject headModel;
    private bool hasDisplayToControlMapping;
    private Matrix4x4 displayToControlMatrix;
    private bool manualAlignmentActive;
    private string activeOperatorId;
    private string activeManualReason;

    public void ConfigureHeadModel(GameObject configuredHeadModel)
    {
        if (configuredHeadModel == null)
        {
            throw new InvalidOperationException("Head model GameObject is required");
        }

        headModel = configuredHeadModel;
    }

    public void SetDisplayToControlMapping(Matrix4x4 displayToControlMatrix)
    {
        ValidateMatrix4x4(displayToControlMatrix, "W_HL to W_PC mapping is required");
        this.displayToControlMatrix = displayToControlMatrix;
        hasDisplayToControlMapping = true;
    }

    public void BeginManualAlignment(string operatorId, string manualReason)
    {
        RequireHeadModel();
        activeOperatorId = RequireText(operatorId, "Operator id is required for ManualCoarseAlignment");
        activeManualReason = RequireText(manualReason, "Manual alignment reason is required for ManualCoarseAlignment");
        manualAlignmentActive = true;
        headModel.SetActive(true);
    }

    public void ApplyTranslationDeltaMeters(Vector3 deltaMeters)
    {
        RequireManualAlignmentActive();
        RequireFiniteVector(deltaMeters, "Manual translation delta must be finite");
        headModel.transform.position += deltaMeters;
    }

    public void ApplyEulerRotationDeltaDegrees(Vector3 deltaEulerDegrees)
    {
        RequireManualAlignmentActive();
        RequireFiniteVector(deltaEulerDegrees, "Manual rotation delta must be finite");
        headModel.transform.rotation = Quaternion.Euler(deltaEulerDegrees) * headModel.transform.rotation;
    }

    public string CaptureManualInitialPoseJson(long timestampMs, float reprojectionErrorPx)
    {
        RequireManualAlignmentActive();
        if (!hasDisplayToControlMapping)
        {
            throw new InvalidOperationException("W_HL to W_PC mapping is required");
        }
        if (timestampMs < 0L)
        {
            throw new InvalidOperationException("Manual initial pose timestamp must be non-negative");
        }
        if (float.IsNaN(reprojectionErrorPx) ||
            float.IsInfinity(reprojectionErrorPx) ||
            reprojectionErrorPx < 0.0f ||
            reprojectionErrorPx > MaxManualReprojectionErrorPx)
        {
            throw new InvalidOperationException("Manual initial pose reprojection error is outside the accepted range");
        }

        Matrix4x4 modelToDisplayMatrix = headModel.transform.localToWorldMatrix;
        Matrix4x4 modelToControlMatrix = displayToControlMatrix * modelToDisplayMatrix;
        ValidateMatrix4x4(modelToControlMatrix, "Manual initial pose MODEL to W_PC matrix is required");

        string json = BuildManualInitialPoseJson(modelToControlMatrix, timestampMs, reprojectionErrorPx);
        manualAlignmentActive = false;
        return json;
    }

    private string BuildManualInitialPoseJson(Matrix4x4 modelToControlMatrix, long timestampMs, float reprojectionErrorPx)
    {
        StringBuilder builder = new StringBuilder();
        builder.Append('{');
        AppendJsonStringField(builder, "mode", "ManualCoarseAlignment");
        builder.Append(',');
        AppendJsonStringField(builder, "source_frame", "MODEL");
        builder.Append(',');
        AppendJsonStringField(builder, "target_frame", "W_PC");
        builder.Append(',');
        builder.Append("\"matrix4x4\":");
        AppendMatrix4x4(builder, modelToControlMatrix);
        builder.Append(',');
        builder.Append("\"timestamp_ms\":");
        builder.Append(timestampMs.ToString(CultureInfo.InvariantCulture));
        builder.Append(',');
        builder.Append("\"landmark_count\":0");
        builder.Append(',');
        builder.Append("\"reprojection_error_px\":");
        builder.Append(reprojectionErrorPx.ToString("R", CultureInfo.InvariantCulture));
        builder.Append(',');
        builder.Append("\"marker_points_used\":false");
        builder.Append(',');
        AppendJsonStringField(builder, "operator_id", activeOperatorId);
        builder.Append(',');
        AppendJsonStringField(builder, "manual_reason", activeManualReason);
        builder.Append('}');
        return builder.ToString();
    }

    private static void AppendJsonStringField(StringBuilder builder, string name, string value)
    {
        builder.Append('"');
        builder.Append(EscapeJson(value: name));
        builder.Append("\":\"");
        builder.Append(EscapeJson(value));
        builder.Append('"');
    }

    private static void AppendMatrix4x4(StringBuilder builder, Matrix4x4 matrix)
    {
        builder.Append('[');
        AppendMatrixRow(builder, matrix.m00, matrix.m01, matrix.m02, matrix.m03);
        builder.Append(',');
        AppendMatrixRow(builder, matrix.m10, matrix.m11, matrix.m12, matrix.m13);
        builder.Append(',');
        AppendMatrixRow(builder, matrix.m20, matrix.m21, matrix.m22, matrix.m23);
        builder.Append(',');
        AppendMatrixRow(builder, matrix.m30, matrix.m31, matrix.m32, matrix.m33);
        builder.Append(']');
    }

    private static void AppendMatrixRow(StringBuilder builder, float c0, float c1, float c2, float c3)
    {
        builder.Append('[');
        AppendFloat(builder, c0);
        builder.Append(',');
        AppendFloat(builder, c1);
        builder.Append(',');
        AppendFloat(builder, c2);
        builder.Append(',');
        AppendFloat(builder, c3);
        builder.Append(']');
    }

    private static void AppendFloat(StringBuilder builder, float value)
    {
        builder.Append(value.ToString("R", CultureInfo.InvariantCulture));
    }

    private static string EscapeJson(string value)
    {
        if (value == null)
        {
            throw new InvalidOperationException("JSON string value is required");
        }

        StringBuilder builder = new StringBuilder();
        foreach (char character in value)
        {
            switch (character)
            {
                case '"':
                    builder.Append("\\\"");
                    break;
                case '\\':
                    builder.Append("\\\\");
                    break;
                case '\b':
                    builder.Append("\\b");
                    break;
                case '\f':
                    builder.Append("\\f");
                    break;
                case '\n':
                    builder.Append("\\n");
                    break;
                case '\r':
                    builder.Append("\\r");
                    break;
                case '\t':
                    builder.Append("\\t");
                    break;
                default:
                    if (character < ' ')
                    {
                        builder.Append("\\u");
                        builder.Append(((int)character).ToString("x4", CultureInfo.InvariantCulture));
                    }
                    else
                    {
                        builder.Append(character);
                    }
                    break;
            }
        }
        return builder.ToString();
    }

    private void RequireManualAlignmentActive()
    {
        RequireHeadModel();
        if (!manualAlignmentActive)
        {
            throw new InvalidOperationException("Manual alignment must be active before capture");
        }
    }

    private void RequireHeadModel()
    {
        if (headModel == null)
        {
            throw new InvalidOperationException("Head model GameObject is required");
        }
    }

    private static string RequireText(string value, string message)
    {
        if (string.IsNullOrWhiteSpace(value))
        {
            throw new InvalidOperationException(message);
        }
        return value.Trim();
    }

    private static void RequireFiniteVector(Vector3 vector, string message)
    {
        if (!IsFinite(vector.x) || !IsFinite(vector.y) || !IsFinite(vector.z))
        {
            throw new InvalidOperationException(message);
        }
    }

    private static void ValidateMatrix4x4(Matrix4x4 matrix, string message)
    {
        if (!IsFinite(matrix.m00) || !IsFinite(matrix.m01) || !IsFinite(matrix.m02) || !IsFinite(matrix.m03) ||
            !IsFinite(matrix.m10) || !IsFinite(matrix.m11) || !IsFinite(matrix.m12) || !IsFinite(matrix.m13) ||
            !IsFinite(matrix.m20) || !IsFinite(matrix.m21) || !IsFinite(matrix.m22) || !IsFinite(matrix.m23) ||
            !IsFinite(matrix.m30) || !IsFinite(matrix.m31) || !IsFinite(matrix.m32) || !IsFinite(matrix.m33) ||
            matrix.m30 != 0.0f || matrix.m31 != 0.0f || matrix.m32 != 0.0f || matrix.m33 != 1.0f)
        {
            throw new InvalidOperationException(message);
        }
    }

    private static bool IsFinite(float value)
    {
        return !float.IsNaN(value) && !float.IsInfinity(value);
    }
}
