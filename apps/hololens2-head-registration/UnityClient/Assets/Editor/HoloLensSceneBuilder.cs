#if UNITY_EDITOR
using System;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

public static class HoloLensSceneBuilder
{
    private const string ScenePathArg = "--scene-path";
    private const string HeadModelAssetArg = "--head-model-asset";
    private const string ManualPoseHostArg = "--manual-pose-host";
    private const string ManualPosePortArg = "--manual-pose-port";
    private const string ManualPoseTimeoutArg = "--manual-pose-timeout-s";

    public static void CreateRegistrationScene()
    {
        string scenePath = RequireAssetPath(ScenePathArg, ".unity");
        string headModelAssetPath = RequireAssetPath(HeadModelAssetArg, null);
        string manualPoseHost = RequireArgument(ManualPoseHostArg);
        int manualPosePort = RequireIntegerArgument(ManualPosePortArg, 1, 65535);
        float manualPoseTimeoutSeconds = RequirePositiveFloatArgument(ManualPoseTimeoutArg);
        GameObject headModelAsset = RequireUnityAsset<GameObject>(headModelAssetPath);

        EnsureAssetDirectory(scenePath);
        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

        GameObject root = new GameObject("MarkerlessHeadRegistration");
        RegistrationMessageReceiver receiver = root.AddComponent<RegistrationMessageReceiver>();
        RegistrationTcpListener listener = root.AddComponent<RegistrationTcpListener>();
        RegistrationStatusHud hud = root.AddComponent<RegistrationStatusHud>();
        RegistrationHeadModelLoader loader = root.AddComponent<RegistrationHeadModelLoader>();
        ManualCoarseAlignmentController manualAlignmentController = root.AddComponent<ManualCoarseAlignmentController>();
        ManualInitialPoseTcpSender manualInitialPoseSender = root.AddComponent<ManualInitialPoseTcpSender>();
        ManualCoarseAlignmentOperatorPanel operatorPanel = root.AddComponent<ManualCoarseAlignmentOperatorPanel>();

        GameObject modelRoot = new GameObject("HeadModelRoot");
        modelRoot.transform.SetParent(root.transform, false);

        GameObject hudRoot = CreateHudRoot(root.transform);
        Text statusText = CreateHudText("RegistrationStatusText", hudRoot.transform, new Vector3(0.0f, 0.08f, 0.0f));
        Text qualityText = CreateHudText("RegistrationQualityText", hudRoot.transform, new Vector3(0.0f, 0.0f, 0.0f));
        Text failureText = CreateHudText("RegistrationFailureText", hudRoot.transform, new Vector3(0.0f, -0.08f, 0.0f));
        GameObject manualPanelRoot = CreateManualAlignmentPanel("ManualAlignmentPanel", root.transform);
        InputField operatorIdInput = CreateInputField("ManualOperatorIdInput", manualPanelRoot.transform, new Vector3(-0.22f, 0.08f, 0.0f));
        InputField manualReasonInput = CreateInputField("ManualReasonInput", manualPanelRoot.transform, new Vector3(0.22f, 0.08f, 0.0f));
        InputField reprojectionErrorInput = CreateInputField("ManualReprojectionErrorInput", manualPanelRoot.transform, new Vector3(-0.22f, 0.0f, 0.0f));
        Button beginButton = CreateButton("ManualBeginButton", manualPanelRoot.transform, new Vector3(0.22f, 0.0f, 0.0f), "Begin");
        Button captureButton = CreateButton("ManualCaptureButton", manualPanelRoot.transform, new Vector3(-0.22f, -0.08f, 0.0f), "Capture");
        Button nudgeLeftButton = CreateButton("ManualNudgeLeftButton", manualPanelRoot.transform, new Vector3(0.08f, -0.08f, 0.0f), "X-");
        Button nudgeRightButton = CreateButton("ManualNudgeRightButton", manualPanelRoot.transform, new Vector3(0.18f, -0.08f, 0.0f), "X+");
        Button nudgeUpButton = CreateButton("ManualNudgeUpButton", manualPanelRoot.transform, new Vector3(0.28f, -0.08f, 0.0f), "Y+");
        Button nudgeDownButton = CreateButton("ManualNudgeDownButton", manualPanelRoot.transform, new Vector3(0.38f, -0.08f, 0.0f), "Y-");
        Button nudgeForwardButton = CreateButton("ManualNudgeForwardButton", manualPanelRoot.transform, new Vector3(0.48f, -0.08f, 0.0f), "Z+");
        Button nudgeBackButton = CreateButton("ManualNudgeBackButton", manualPanelRoot.transform, new Vector3(0.58f, -0.08f, 0.0f), "Z-");
        Button yawLeftButton = CreateButton("ManualYawLeftButton", manualPanelRoot.transform, new Vector3(0.68f, -0.08f, 0.0f), "Yaw-");
        Button yawRightButton = CreateButton("ManualYawRightButton", manualPanelRoot.transform, new Vector3(0.78f, -0.08f, 0.0f), "Yaw+");

        AssignObjectReference(listener, "receiver", receiver);
        AssignObjectReference(listener, "statusHud", hud);
        AssignObjectReference(loader, "headModelPrefab", headModelAsset);
        AssignObjectReference(loader, "modelRoot", modelRoot.transform);
        AssignObjectReference(loader, "receiver", receiver);
        AssignObjectReference(loader, "manualAlignmentController", manualAlignmentController);
        AssignStringValue(manualInitialPoseSender, "pcHost", manualPoseHost);
        AssignIntegerValue(manualInitialPoseSender, "pcPort", manualPosePort);
        AssignFloatValue(manualInitialPoseSender, "connectTimeoutSeconds", manualPoseTimeoutSeconds);
        AssignObjectReference(operatorPanel, "manualAlignmentController", manualAlignmentController);
        AssignObjectReference(operatorPanel, "manualInitialPoseSender", manualInitialPoseSender);
        AssignObjectReference(operatorPanel, "operatorIdInput", operatorIdInput);
        AssignObjectReference(operatorPanel, "manualReasonInput", manualReasonInput);
        AssignObjectReference(operatorPanel, "reprojectionErrorInput", reprojectionErrorInput);
        AssignObjectReference(operatorPanel, "beginButton", beginButton);
        AssignObjectReference(operatorPanel, "captureButton", captureButton);
        AssignObjectReference(operatorPanel, "nudgeLeftButton", nudgeLeftButton);
        AssignObjectReference(operatorPanel, "nudgeRightButton", nudgeRightButton);
        AssignObjectReference(operatorPanel, "nudgeUpButton", nudgeUpButton);
        AssignObjectReference(operatorPanel, "nudgeDownButton", nudgeDownButton);
        AssignObjectReference(operatorPanel, "nudgeForwardButton", nudgeForwardButton);
        AssignObjectReference(operatorPanel, "nudgeBackButton", nudgeBackButton);
        AssignObjectReference(operatorPanel, "yawLeftButton", yawLeftButton);
        AssignObjectReference(operatorPanel, "yawRightButton", yawRightButton);
        AssignObjectReference(hud, "statusText", statusText);
        AssignObjectReference(hud, "qualityText", qualityText);
        AssignObjectReference(hud, "failureText", failureText);

        if (!EditorSceneManager.SaveScene(scene, scenePath))
        {
            throw new InvalidOperationException("Unity registration scene could not be saved: " + scenePath);
        }

        EditorBuildSettings.scenes = new[]
        {
            new EditorBuildSettingsScene(scenePath, true)
        };
        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh();
        HoloLensSceneValidator.ValidateEnabledScenes(new[] { scenePath });
    }

    private static GameObject CreateHudRoot(Transform root)
    {
        GameObject hudRoot = new GameObject("RegistrationStatusHudRoot");
        hudRoot.transform.SetParent(root, false);
        Canvas canvas = hudRoot.AddComponent<Canvas>();
        canvas.renderMode = RenderMode.WorldSpace;
        canvas.worldCamera = Camera.main;
        hudRoot.AddComponent<CanvasScaler>();
        hudRoot.AddComponent<GraphicRaycaster>();
        RectTransform rect = hudRoot.GetComponent<RectTransform>();
        rect.sizeDelta = new Vector2(0.8f, 0.24f);
        rect.localPosition = new Vector3(0.0f, 0.25f, 1.5f);
        rect.localScale = new Vector3(0.002f, 0.002f, 0.002f);
        return hudRoot;
    }

    private static Text CreateHudText(string name, Transform parent, Vector3 localPosition)
    {
        GameObject textObject = new GameObject(name);
        textObject.transform.SetParent(parent, false);
        Text text = textObject.AddComponent<Text>();
        text.font = Resources.GetBuiltinResource<Font>("Arial.ttf");
        if (text.font == null)
        {
            throw new InvalidOperationException("Unity built-in font is required for registration HUD");
        }
        text.text = name;
        text.color = Color.white;
        text.alignment = TextAnchor.MiddleLeft;
        RectTransform rect = textObject.GetComponent<RectTransform>();
        rect.sizeDelta = new Vector2(360.0f, 36.0f);
        rect.localPosition = localPosition;
        return text;
    }

    private static GameObject CreateManualAlignmentPanel(string name, Transform root)
    {
        GameObject panelRoot = new GameObject(name);
        panelRoot.transform.SetParent(root, false);
        Canvas canvas = panelRoot.AddComponent<Canvas>();
        canvas.renderMode = RenderMode.WorldSpace;
        canvas.worldCamera = Camera.main;
        panelRoot.AddComponent<CanvasScaler>();
        panelRoot.AddComponent<GraphicRaycaster>();
        RectTransform rect = panelRoot.GetComponent<RectTransform>();
        rect.sizeDelta = new Vector2(1.3f, 0.32f);
        rect.localPosition = new Vector3(0.0f, -0.18f, 1.5f);
        rect.localScale = new Vector3(0.002f, 0.002f, 0.002f);
        return panelRoot;
    }

    private static InputField CreateInputField(string name, Transform parent, Vector3 localPosition)
    {
        GameObject inputObject = new GameObject(name);
        inputObject.transform.SetParent(parent, false);
        Image image = inputObject.AddComponent<Image>();
        image.color = new Color(0.05f, 0.05f, 0.05f, 0.92f);
        InputField input = inputObject.AddComponent<InputField>();
        Text text = CreateChildText(name + "Text", inputObject.transform, Color.white);
        input.textComponent = text;
        RectTransform rect = inputObject.GetComponent<RectTransform>();
        rect.sizeDelta = new Vector2(200.0f, 32.0f);
        rect.localPosition = localPosition;
        return input;
    }

    private static Button CreateButton(string name, Transform parent, Vector3 localPosition, string label)
    {
        GameObject buttonObject = new GameObject(name);
        buttonObject.transform.SetParent(parent, false);
        Image image = buttonObject.AddComponent<Image>();
        image.color = new Color(0.12f, 0.2f, 0.28f, 0.95f);
        Button button = buttonObject.AddComponent<Button>();
        Text text = CreateChildText(name + "Text", buttonObject.transform, Color.white);
        text.text = label;
        text.alignment = TextAnchor.MiddleCenter;
        RectTransform rect = buttonObject.GetComponent<RectTransform>();
        rect.sizeDelta = new Vector2(82.0f, 32.0f);
        rect.localPosition = localPosition;
        return button;
    }

    private static Text CreateChildText(string name, Transform parent, Color color)
    {
        GameObject textObject = new GameObject(name);
        textObject.transform.SetParent(parent, false);
        Text text = textObject.AddComponent<Text>();
        text.font = Resources.GetBuiltinResource<Font>("Arial.ttf");
        if (text.font == null)
        {
            throw new InvalidOperationException("Unity built-in font is required for manual alignment UI");
        }
        text.color = color;
        text.alignment = TextAnchor.MiddleLeft;
        RectTransform rect = textObject.GetComponent<RectTransform>();
        rect.anchorMin = new Vector2(0.0f, 0.0f);
        rect.anchorMax = new Vector2(1.0f, 1.0f);
        rect.offsetMin = new Vector2(4.0f, 0.0f);
        rect.offsetMax = new Vector2(-4.0f, 0.0f);
        return text;
    }

    private static T RequireUnityAsset<T>(string assetPath) where T : UnityEngine.Object
    {
        T asset = AssetDatabase.LoadAssetAtPath<T>(assetPath);
        if (asset == null)
        {
            throw new InvalidOperationException(typeof(T).Name + " asset is required: " + assetPath);
        }
        return asset;
    }

    private static string RequireAssetPath(string argName, string requiredSuffix)
    {
        string value = RequireArgument(argName);
        if (!value.StartsWith("Assets/", StringComparison.Ordinal) || value.Contains("\\"))
        {
            throw new InvalidOperationException(argName + " must be a Unity asset path under Assets/: " + value);
        }
        if (value.Contains(":"))
        {
            throw new InvalidOperationException(argName + " contains an unsafe Unity asset path character");
        }
        foreach (string part in value.Split('/'))
        {
            if (string.IsNullOrWhiteSpace(part) || part == "..")
            {
                throw new InvalidOperationException(argName + " must be a Unity asset path under Assets/: " + value);
            }
        }
        if (!string.IsNullOrEmpty(requiredSuffix) && !value.EndsWith(requiredSuffix, StringComparison.OrdinalIgnoreCase))
        {
            throw new InvalidOperationException(argName + " must end with " + requiredSuffix + ": " + value);
        }
        return value;
    }

    private static string RequireArgument(string argName)
    {
        string[] args = Environment.GetCommandLineArgs();
        for (int index = 0; index < args.Length - 1; index++)
        {
            if (args[index] == argName)
            {
                string value = args[index + 1];
                if (string.IsNullOrWhiteSpace(value))
                {
                    throw new InvalidOperationException(argName + " value is required");
                }
                return value;
            }
        }
        throw new InvalidOperationException(argName + " argument is required");
    }

    private static int RequireIntegerArgument(string argName, int minValue, int maxValue)
    {
        string value = RequireArgument(argName);
        int parsed;
        if (!int.TryParse(value, out parsed) || parsed < minValue || parsed > maxValue)
        {
            throw new InvalidOperationException(argName + " must be in range " + minValue + ".." + maxValue);
        }
        return parsed;
    }

    private static float RequirePositiveFloatArgument(string argName)
    {
        string value = RequireArgument(argName);
        float parsed;
        if (!float.TryParse(value, NumberStyles.Float, CultureInfo.InvariantCulture, out parsed) ||
            float.IsNaN(parsed) ||
            float.IsInfinity(parsed) ||
            parsed <= 0.0f)
        {
            throw new InvalidOperationException(argName + " must be positive");
        }
        return parsed;
    }

    private static void EnsureAssetDirectory(string scenePath)
    {
        string directory = Path.GetDirectoryName(scenePath);
        if (string.IsNullOrWhiteSpace(directory))
        {
            throw new InvalidOperationException("Unity scene directory is required: " + scenePath);
        }
        if (!Directory.Exists(directory))
        {
            Directory.CreateDirectory(directory);
        }
    }

    private static void AssignObjectReference(UnityEngine.Object target, string propertyName, UnityEngine.Object value)
    {
        if (value == null)
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " value is required");
        }

        SerializedObject serializedObject = new SerializedObject(target);
        SerializedProperty property = serializedObject.FindProperty(propertyName);
        if (property == null)
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " serialized property is required");
        }
        if (property.propertyType != SerializedPropertyType.ObjectReference)
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " must be an object reference");
        }
        property.objectReferenceValue = value;
        serializedObject.ApplyModifiedPropertiesWithoutUndo();
    }

    private static void AssignStringValue(UnityEngine.Object target, string propertyName, string value)
    {
        if (string.IsNullOrWhiteSpace(value))
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " string value is required");
        }
        SerializedObject serializedObject = new SerializedObject(target);
        SerializedProperty property = serializedObject.FindProperty(propertyName);
        if (property == null || property.propertyType != SerializedPropertyType.String)
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " must be a string value");
        }
        property.stringValue = value.Trim();
        serializedObject.ApplyModifiedPropertiesWithoutUndo();
    }

    private static void AssignIntegerValue(UnityEngine.Object target, string propertyName, int value)
    {
        SerializedObject serializedObject = new SerializedObject(target);
        SerializedProperty property = serializedObject.FindProperty(propertyName);
        if (property == null || property.propertyType != SerializedPropertyType.Integer)
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " must be an integer value");
        }
        property.intValue = value;
        serializedObject.ApplyModifiedPropertiesWithoutUndo();
    }

    private static void AssignFloatValue(UnityEngine.Object target, string propertyName, float value)
    {
        SerializedObject serializedObject = new SerializedObject(target);
        SerializedProperty property = serializedObject.FindProperty(propertyName);
        if (property == null || property.propertyType != SerializedPropertyType.Float)
        {
            throw new InvalidOperationException(target.GetType().Name + "." + propertyName + " must be a float value");
        }
        property.floatValue = value;
        serializedObject.ApplyModifiedPropertiesWithoutUndo();
    }
}
#endif
