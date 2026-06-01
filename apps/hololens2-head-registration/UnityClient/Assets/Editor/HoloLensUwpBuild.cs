#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;

public static class HoloLensUwpBuild
{
    private const string BuildOutputArg = "--build-output";

    public static void Build()
    {
        string buildOutput = RequireBuildOutput();
        string[] scenes = EnabledScenes();
        HoloLensSceneValidator.ValidateEnabledScenes(scenes);
        ConfigureHoloLensUwp();

        BuildReport report = BuildPipeline.BuildPlayer(
            scenes,
            buildOutput,
            BuildTarget.WSAPlayer,
            BuildOptions.None);

        if (report == null)
        {
            throw new InvalidOperationException("Unity build report is required");
        }
        if (report.summary.result != BuildResult.Succeeded)
        {
            throw new InvalidOperationException("HoloLens UWP build failed: " + report.summary.result);
        }
    }

    private static void ConfigureHoloLensUwp()
    {
        EditorUserBuildSettings.SwitchActiveBuildTarget(BuildTargetGroup.WSA, BuildTarget.WSAPlayer);
        EditorUserBuildSettings.wsaSDK = WSASDK.UWP;
        EditorUserBuildSettings.wsaUWPBuildType = WSAUWPBuildType.D3D;
        EditorUserBuildSettings.wsaArchitecture = "ARM64";
        EditorUserBuildSettings.wsaSubtarget = WSASubtarget.HoloLens;
    }

    private static string[] EnabledScenes()
    {
        string[] scenes = EditorBuildSettings.scenes
            .Where(scene => scene.enabled)
            .Select(scene => scene.path)
            .Where(path => !string.IsNullOrWhiteSpace(path))
            .ToArray();
        if (scenes.Length == 0)
        {
            throw new InvalidOperationException("At least one enabled Unity scene is required for HoloLens UWP build");
        }
        return scenes;
    }

    private static string RequireBuildOutput()
    {
        string[] args = Environment.GetCommandLineArgs();
        for (int index = 0; index < args.Length - 1; index++)
        {
            if (args[index] == BuildOutputArg)
            {
                string output = args[index + 1];
                if (string.IsNullOrWhiteSpace(output))
                {
                    throw new InvalidOperationException("HoloLens UWP build output path is required");
                }
                string parent = Path.GetDirectoryName(output);
                if (string.IsNullOrWhiteSpace(parent) || !Directory.Exists(parent))
                {
                    throw new InvalidOperationException("HoloLens UWP build output parent directory is required");
                }
                return output;
            }
        }
        throw new InvalidOperationException("HoloLens UWP build output argument is required");
    }
}
#endif
