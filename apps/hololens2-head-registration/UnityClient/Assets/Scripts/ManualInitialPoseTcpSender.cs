using System;
using System.Net.Sockets;
using System.Text;
using UnityEngine;

public sealed class ManualInitialPoseTcpSender : MonoBehaviour
{
    [SerializeField]
    private string pcHost;

    [SerializeField]
    private int pcPort;

    [SerializeField]
    private float connectTimeoutSeconds;

    public void ConfigureConnection(string host, int port, float timeoutSeconds)
    {
        ValidateConnection(host, port, timeoutSeconds);
        pcHost = host.Trim();
        pcPort = port;
        connectTimeoutSeconds = timeoutSeconds;
    }

    public int SendManualInitialPoseJson(string json)
    {
        RequireConfigured();
        ValidateManualInitialPoseJson(json);
        byte[] payload = Encoding.UTF8.GetBytes(json + "\n");
        using (TcpClient client = new TcpClient())
        {
            IAsyncResult connection = client.BeginConnect(pcHost, pcPort, null, null);
            if (!connection.AsyncWaitHandle.WaitOne(TimeSpan.FromSeconds(connectTimeoutSeconds)))
            {
                throw new InvalidOperationException("Manual initial pose TCP connection timed out");
            }
            client.EndConnect(connection);
            using (NetworkStream stream = client.GetStream())
            {
                stream.Write(payload, 0, payload.Length);
            }
        }
        return payload.Length;
    }

    private void RequireConfigured()
    {
        ValidateConnection(pcHost, pcPort, connectTimeoutSeconds);
    }

    private static void ValidateConnection(string host, int port, float timeoutSeconds)
    {
        if (string.IsNullOrWhiteSpace(host))
        {
            throw new InvalidOperationException("Manual initial pose PC host is required");
        }
        if (port < 1 || port > 65535)
        {
            throw new InvalidOperationException("Manual initial pose PC port must be in range 1..65535");
        }
        if (float.IsNaN(timeoutSeconds) || float.IsInfinity(timeoutSeconds) || timeoutSeconds <= 0.0f)
        {
            throw new InvalidOperationException("Manual initial pose connect timeout must be positive");
        }
    }

    private static void ValidateManualInitialPoseJson(string json)
    {
        if (string.IsNullOrWhiteSpace(json))
        {
            throw new InvalidOperationException("Manual initial pose JSON is required");
        }
        RequireToken(json, "\"mode\":\"ManualCoarseAlignment\"", "Manual initial pose JSON must be ManualCoarseAlignment");
        RequireToken(json, "\"source_frame\":\"MODEL\"", "Manual initial pose JSON must source MODEL");
        RequireToken(json, "\"target_frame\":\"W_PC\"", "Manual initial pose JSON must target W_PC");
        RequireToken(json, "\"marker_points_used\":false", "Manual initial pose JSON must be markerless");
    }

    private static void RequireToken(string json, string token, string message)
    {
        if (!json.Contains(token))
        {
            throw new InvalidOperationException(message);
        }
    }
}
