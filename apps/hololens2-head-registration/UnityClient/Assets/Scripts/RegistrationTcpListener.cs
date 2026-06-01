using System;
using System.Collections.Concurrent;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using UnityEngine;

public sealed class RegistrationTcpListener : MonoBehaviour
{
    private const float TransformTimeoutSeconds = 0.3f;

    [SerializeField]
    private int listenPort = 38100;

    [SerializeField]
    private RegistrationMessageReceiver receiver;

    [SerializeField]
    private RegistrationStatusHud statusHud;

    private readonly ConcurrentQueue<string> pendingMessages = new ConcurrentQueue<string>();
    private readonly ConcurrentQueue<RegistrationOverlayState> pendingFaults = new ConcurrentQueue<RegistrationOverlayState>();
    private TcpListener listener;
    private Thread listenerThread;
    private volatile bool stopping;
    private float lastMessageRealtime;

    public RegistrationOverlayState LastNetworkState { get; private set; } = new RegistrationOverlayState
    {
        Status = RegistrationOverlayStatus.Disconnected,
        FailureCode = "TCP_LISTENER_STOPPED",
        FailureMessage = "Unity registration TCP listener is not running"
    };

    private void Start()
    {
        if (receiver == null)
        {
            throw new InvalidOperationException("RegistrationMessageReceiver is required");
        }
        if (statusHud == null)
        {
            throw new InvalidOperationException("RegistrationStatusHud is required");
        }
        if (listenPort < 1 || listenPort > 65535)
        {
            throw new InvalidOperationException("Unity registration listener port must be in range 1..65535");
        }

        statusHud.UpdateFromState(LastNetworkState);
        listener = new TcpListener(IPAddress.Any, listenPort);
        listener.Start();
        listenerThread = new Thread(ListenLoop);
        listenerThread.IsBackground = true;
        listenerThread.Start();
    }

    private void Update()
    {
        RegistrationOverlayState faultState;
        while (pendingFaults.TryDequeue(out faultState))
        {
            LastNetworkState = faultState;
            lastMessageRealtime = 0.0f;
            statusHud.UpdateFromState(LastNetworkState);
        }

        string json;
        while (pendingMessages.TryDequeue(out json))
        {
            try
            {
                LastNetworkState = receiver.ApplyMessageJson(json);
                if (LastNetworkState.Status == RegistrationOverlayStatus.Registered)
                {
                    lastMessageRealtime = Time.realtimeSinceStartup;
                }
                else
                {
                    lastMessageRealtime = 0.0f;
                }
                statusHud.UpdateFromState(LastNetworkState);
            }
            catch (Exception ex)
            {
                LastNetworkState = receiver.MarkFaulted("TCP_LISTENER_ERROR", ex.Message, LastNetworkState.SequenceId);
                lastMessageRealtime = 0.0f;
                statusHud.UpdateFromState(LastNetworkState);
            }
        }

        ExpireRegisteredStateIfStale();
    }

    private void OnDestroy()
    {
        stopping = true;
        if (listener != null)
        {
            listener.Stop();
        }
        if (listenerThread != null && listenerThread.IsAlive)
        {
            listenerThread.Join(250);
        }
        LastNetworkState = ReportFault("TCP_LISTENER_STOPPED", "Unity registration TCP listener stopped");
        statusHud.UpdateFromState(LastNetworkState);
    }

    private void ExpireRegisteredStateIfStale()
    {
        if (LastNetworkState.Status == RegistrationOverlayStatus.Registered &&
            lastMessageRealtime > 0.0f &&
            Time.realtimeSinceStartup - lastMessageRealtime > TransformTimeoutSeconds)
        {
            LastNetworkState = receiver.MarkTransformExpired(LastNetworkState.SequenceId);
            lastMessageRealtime = 0.0f;
            statusHud.UpdateFromState(LastNetworkState);
        }
    }

    private void ListenLoop()
    {
        try
        {
            while (!stopping)
            {
                using (TcpClient client = listener.AcceptTcpClient())
                using (NetworkStream stream = client.GetStream())
                using (StreamReader reader = new StreamReader(stream, Encoding.UTF8))
                {
                    string line;
                    while (!stopping && (line = reader.ReadLine()) != null)
                    {
                        pendingMessages.Enqueue(line);
                    }
                }
            }
        }
        catch (SocketException ex)
        {
            if (!stopping)
            {
                pendingFaults.Enqueue(ReportFault("TCP_LISTENER_ERROR", ex.Message));
            }
        }
        catch (IOException ex)
        {
            pendingFaults.Enqueue(ReportFault("TCP_LISTENER_ERROR", ex.Message));
        }
        catch (ObjectDisposedException ex)
        {
            if (!stopping)
            {
                pendingFaults.Enqueue(ReportFault("TCP_LISTENER_ERROR", ex.Message));
            }
        }
    }

    private RegistrationOverlayState ReportFault(string code, string message)
    {
        return new RegistrationOverlayState
        {
            Status = RegistrationOverlayStatus.Fault,
            FailureCode = code,
            FailureMessage = message
        };
    }
}
