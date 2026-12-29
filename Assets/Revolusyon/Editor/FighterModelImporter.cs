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

        public override uint GetVersion() => 6;

        /// <summary>Bump maps and masks hold numbers, not colours, so Unity must not treat them as pictures.</summary>
        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(Folder, StringComparison.Ordinal)) return;
            var t = (TextureImporter)assetImporter; t.maxTextureSize = 2048;
            if (assetPath.EndsWith("_N.png", StringComparison.Ordinal)) t.textureType = TextureImporterType.NormalMap;
            else if (assetPath.EndsWith("_Mask.png", StringComparison.Ordinal)) t.sRGBTexture = false;
            else if (assetPath.EndsWith("Glass.png", StringComparison.Ordinal)) t.alphaIsTransparency = true;
        }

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
