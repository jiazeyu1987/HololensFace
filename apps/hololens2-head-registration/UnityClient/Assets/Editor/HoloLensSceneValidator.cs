#if UNITY_EDITOR
using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class HoloLensSceneValidator
{
    public static void ValidateEnabledScenes(string[] scenes)
    {
        if (scenes == null || scenes.Length == 0)
        {
            throw new InvalidOperationException("Enabled HoloLens scene list is required");
        }

        foreach (string scenePath in scenes)
        {
            ValidateScenePath(scenePath);
            Scene scene = EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
            if (!scene.IsValid())
            {
                throw new InvalidOperationException("HoloLens scene could not be opened: " + scenePath);
            }
            ValidateOpenScene(scenePath);
        }
    }

    private static void ValidateScenePath(string scenePath)
    {
        if (string.IsNullOrWhiteSpace(scenePath))
        {
            throw new InvalidOperationException("Enabled HoloLens scene path is required");
        }
        if (!File.Exists(scenePath))
        {
            throw new InvalidOperationException("Enabled HoloLens scene file is required: " + scenePath);
        }
    }

    private static void ValidateOpenScene(string scenePath)
    {
        RegistrationTcpListener listener = RequireSceneComponent<RegistrationTcpListener>(scenePath);
        RequireSceneComponent<RegistrationMessageReceiver>(scenePath);
        RegistrationStatusHud hud = RequireSceneComponent<RegistrationStatusHud>(scenePath);
        RegistrationHeadModelLoader loader = RequireSceneComponent<RegistrationHeadModelLoader>(scenePath);
        RequireSceneComponent<ManualCoarseAlignmentController>(scenePath);
        ManualInitialPoseTcpSender manualInitialPoseSender = RequireSceneComponent<ManualInitialPoseTcpSender>(scenePath);
        ManualCoarseAlignmentOperatorPanel operatorPanel = RequireSceneComponent<ManualCoarseAlignmentOperatorPanel>(scenePath);

        RequireSerializedObjectReference(listener, "receiver", scenePath);
        RequireSerializedObjectReference(listener, "statusHud", scenePath);
        RequireSerializedObjectReference(loader, "headModelPrefab", scenePath);
        RequireSerializedObjectReference(loader, "modelRoot", scenePath);
        RequireSerializedObjectReference(loader, "receiver", scenePath);
        RequireSerializedObjectReference(loader, "manualAlignmentController", scenePath);
        RequireSerializedStringValue(manualInitialPoseSender, "pcHost", scenePath);
        RequireSerializedIntegerRange(manualInitialPoseSender, "pcPort", scenePath, 1, 65535);
        RequireSerializedPositiveFloat(manualInitialPoseSender, "connectTimeoutSeconds", scenePath);
        RequireSerializedObjectReference(operatorPanel, "manualAlignmentController", scenePath);
        RequireSerializedObjectReference(operatorPanel, "manualInitialPoseSender", scenePath);
        RequireSerializedObjectReference(operatorPanel, "operatorIdInput", scenePath);
        RequireSerializedObjectReference(operatorPanel, "manualReasonInput", scenePath);
        RequireSerializedObjectReference(operatorPanel, "reprojectionErrorInput", scenePath);
        RequireSerializedObjectReference(operatorPanel, "beginButton", scenePath);
        RequireSerializedObjectReference(operatorPanel, "captureButton", scenePath);
        RequireSerializedObjectReference(operatorPanel, "nudgeLeftButton", scenePath);
        RequireSerializedObjectReference(operatorPanel, "nudgeRightButton", scenePath);
        RequireSerializedObjectReference(operatorPanel, "nudgeUpButton", scenePath);
        RequireSerializedObjectReference(operatorPanel, "nudgeDownButton", scenePath);
        RequireSerializedObjectReference(operatorPanel, "nudgeForwardButton", scenePath);
        RequireSerializedObjectReference(operatorPanel, "nudgeBackButton", scenePath);
        RequireSerializedObjectReference(operatorPanel, "yawLeftButton", scenePath);
        RequireSerializedObjectReference(operatorPanel, "yawRightButton", scenePath);
        RequireSerializedObjectReference(hud, "statusText", scenePath);
        RequireSerializedObjectReference(hud, "qualityText", scenePath);
        RequireSerializedObjectReference(hud, "failureText", scenePath);
    }

    private static T RequireSceneComponent<T>(string scenePath) where T : UnityEngine.Object
    {
        T component = UnityEngine.Object.FindObjectOfType<T>();
        if (component == null)
        {
            throw new InvalidOperationException(typeof(T).Name + " is required in HoloLens scene: " + scenePath);
        }
        return component;
    }

    private static void RequireSerializedObjectReference(UnityEngine.Object target, string propertyName, string scenePath)
    {
        SerializedObject serializedObject = new SerializedObject(target);
        SerializedProperty property = serializedObject.FindProperty(propertyName);
        if (property == null)
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " serialized binding is required in scene: " + scenePath);
        }
        if (property.propertyType != SerializedPropertyType.ObjectReference)
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " must be an object reference in scene: " + scenePath);
        }
        if (property.objectReferenceValue == null)
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " object reference is required in scene: " + scenePath);
        }
    }

    private static void RequireSerializedStringValue(UnityEngine.Object target, string propertyName, string scenePath)
    {
        SerializedProperty property = RequireSerializedProperty(target, propertyName, SerializedPropertyType.String, scenePath);
        if (string.IsNullOrWhiteSpace(property.stringValue))
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " string value is required in scene: " + scenePath);
        }
    }

    private static void RequireSerializedIntegerRange(UnityEngine.Object target, string propertyName, string scenePath, int minValue, int maxValue)
    {
        SerializedProperty property = RequireSerializedProperty(target, propertyName, SerializedPropertyType.Integer, scenePath);
        if (property.intValue < minValue || property.intValue > maxValue)
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " must be in range " + minValue + ".." + maxValue + " in scene: " + scenePath);
        }
    }

    private static void RequireSerializedPositiveFloat(UnityEngine.Object target, string propertyName, string scenePath)
    {
        SerializedProperty property = RequireSerializedProperty(target, propertyName, SerializedPropertyType.Float, scenePath);
        if (float.IsNaN(property.floatValue) || float.IsInfinity(property.floatValue) || property.floatValue <= 0.0f)
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " must be positive in scene: " + scenePath);
        }
    }

    private static SerializedProperty RequireSerializedProperty(
        UnityEngine.Object target,
        string propertyName,
        SerializedPropertyType propertyType,
        string scenePath)
    {
        SerializedObject serializedObject = new SerializedObject(target);
        SerializedProperty property = serializedObject.FindProperty(propertyName);
        if (property == null)
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " serialized binding is required in scene: " + scenePath);
        }
        if (property.propertyType != propertyType)
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " serialized value has invalid type in scene: " + scenePath);
        }
        return property;
    }
}
#endif
