using System;
using UnityEngine;

public sealed class RegistrationHeadModelLoader : MonoBehaviour
{
    [SerializeField]
    private GameObject headModelPrefab;

    [SerializeField]
    private Transform modelRoot;

    [SerializeField]
    private RegistrationMessageReceiver receiver;

    [SerializeField]
    private ManualCoarseAlignmentController manualAlignmentController;

    public GameObject LoadedHeadModel { get; private set; }

    private void Start()
    {
        LoadHeadModel();
    }

    public GameObject LoadHeadModel()
    {
        RequireBindings();
        if (LoadedHeadModel != null)
        {
            throw new InvalidOperationException("Head model has already been loaded");
        }

        LoadedHeadModel = Instantiate(headModelPrefab, modelRoot);
        LoadedHeadModel.SetActive(false);
        receiver.ConfigureHeadModel(LoadedHeadModel);
        manualAlignmentController.ConfigureHeadModel(LoadedHeadModel);
        return LoadedHeadModel;
    }

    private void RequireBindings()
    {
        if (headModelPrefab == null)
        {
            throw new InvalidOperationException("Head model prefab is required");
        }
        if (modelRoot == null)
        {
            throw new InvalidOperationException("Head model root Transform is required");
        }
        if (receiver == null)
        {
            throw new InvalidOperationException("RegistrationMessageReceiver is required");
        }
        if (manualAlignmentController == null)
        {
            throw new InvalidOperationException("ManualCoarseAlignmentController is required");
        }
    }
}
