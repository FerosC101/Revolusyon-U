using System;
using UnityEditor;
using UnityEngine;

namespace Revolusyon.EditorTools
{
    /// <summary>Import settings for every fighter FBX under Art, so artists can drop in a new file without touching settings.</summary>
    sealed class FighterModelImporter : AssetPostprocessor
    {
        const string Folder = "Assets/Revolusyon/Art/";
        static readonly string[] Looping = { "Idle", "WalkForward", "WalkBack", "Crouch", "Victory", "Hold", "Generate", "MechaIdle", "MechaWalk", "MechaWalkBack", "MechaCrouch", "MechaVictory" };

        bool Mine => assetPath.StartsWith(Folder, StringComparison.Ordinal) && assetPath.EndsWith(".fbx", StringComparison.OrdinalIgnoreCase);

        public override uint GetVersion() => 5;

        void OnPreprocessModel()
        {
            if (!Mine) return;
            var m = (ModelImporter)assetImporter;
            m.animationType = ModelImporterAnimationType.Generic; m.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            m.importBlendShapes = true; m.importCameras = m.importLights = false; m.importNormals = ModelImporterNormals.Import;
            m.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            m.animationCompression = ModelImporterAnimationCompression.Optimal;
        }

        void OnPreprocessAnimation()
        {
            if (!Mine) return;
            var m = (ModelImporter)assetImporter; var clips = m.defaultClipAnimations;
            foreach (var c in clips)
            {
                c.name = c.name.Substring(c.name.LastIndexOf('|') + 1); // "SugaRoll|Idle" becomes "Idle"
                c.loopTime = Array.IndexOf(Looping, c.name) >= 0;
            }
            m.clipAnimations = clips;
        }
    }
}
