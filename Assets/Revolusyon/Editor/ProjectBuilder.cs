using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Revolusyon.Core;
using Revolusyon.Game;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Revolusyon.EditorTools
{
    /// <summary>
    /// Makes the materials, SUGA-ROLL's prefab and data, and the four scenes. Runs by itself the first time the project opens.
    /// Fighter data that already exists is kept, so your tuning is never overwritten.
    /// </summary>
    public static class ProjectBuilder
    {
        const string Root = "Assets/Revolusyon", Art = Root + "/Art/SugaRoll", Data = Root + "/Data", SceneFolder = Root + "/Scenes", Settings = Root + "/Settings";
        static readonly string[] Clips = { "Idle", "WalkForward", "WalkBack", "Crouch", "Jump", "Block", "BlockCrouch", "Light", "Heavy", "CrouchLight", "Air", "Special", "Hit", "KnockedOut", "Victory" };

        [InitializeOnLoadMethod]
        static void FirstOpen()
        {
            if (Application.isBatchMode || File.Exists(SceneFolder + "/" + Scenes.Fight + ".unity")) return;
            EditorApplication.delayCall += () => { Build(); EditorSceneManager.OpenScene(SceneFolder + "/" + Scenes.MainMenu + ".unity"); };
        }

        [MenuItem("Revolusyon/Rebuild Scenes and Materials")]
        static void Rebuild()
        {
            if (EditorUtility.DisplayDialog("Rebuild", "This replaces the four scenes, SUGA-ROLL's prefab and his materials. Fighter data is kept.", "Rebuild", "Cancel")) Build();
        }

        /// <summary>Also the entry point for command-line builds: -executeMethod Revolusyon.EditorTools.ProjectBuilder.Build</summary>
        public static void Build()
        {
            foreach (var f in new[] { Data, SceneFolder, Settings, Art + "/Materials" }) Directory.CreateDirectory(f);
            AssetDatabase.Refresh();
            ConfigureProject();
            var roster = BuildRoster(BuildSugaRoll());
            BuildScenes(roster);
            AssetDatabase.SaveAssets();
            Debug.Log("Revolusyon: project built. Open " + SceneFolder + "/MainMenu.unity and press Play.");
        }

        // ---------------------------------------------------------------- project
        static void ConfigureProject()
        {
            PlayerSettings.productName = "Revolusyon"; PlayerSettings.companyName = "Revolusyon"; PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.defaultScreenWidth = 1920; PlayerSettings.defaultScreenHeight = 1080;
            EditorSettings.serializationMode = SerializationMode.ForceText; VersionControlSettings.mode = "Visible Meta Files";

            var player = new SerializedObject(Unsupported.GetSerializedAssetInterfaceSingleton("PlayerSettings"));
            var handler = player.FindProperty("activeInputHandler");
            if (handler != null && handler.intValue != 1)
            {
                handler.intValue = 1; player.ApplyModifiedPropertiesWithoutUndo();
                Debug.LogWarning("Revolusyon: switched to the new Input System. Restart Unity once so keyboard and gamepad work.");
            }

            string path = Settings + "/URP.asset"; var urp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(path);
            if (urp == null)
            {
                var renderer = ScriptableObject.CreateInstance<UniversalRendererData>(); AssetDatabase.CreateAsset(renderer, Settings + "/URP Renderer.asset");
                urp = UniversalRenderPipelineAsset.Create(renderer); AssetDatabase.CreateAsset(urp, path);
            }
            urp.msaaSampleCount = 4; urp.shadowDistance = 30f; EditorUtility.SetDirty(urp);
            GraphicsSettings.defaultRenderPipeline = urp;
            int level = QualitySettings.GetQualityLevel();
            for (int i = 0; i < QualitySettings.names.Length; i++) { QualitySettings.SetQualityLevel(i, false); QualitySettings.renderPipeline = urp; }
            QualitySettings.SetQualityLevel(level, false);
        }

        // ---------------------------------------------------------------- materials
        static Material Mat(string path, string shader)
        {
            var s = Shader.Find(shader); if (s == null) throw new InvalidOperationException("Shader not found: " + shader);
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(s); AssetDatabase.CreateAsset(m, path); }
            m.shader = s; EditorUtility.SetDirty(m); return m;
        }

        /// <summary>Mostly the painting itself, with a little scene light on top. This is what keeps the hand-painted look.</summary>
        static Material Paint(string name, string texture, float glow = .6f, bool cutout = false)
        {
            var m = Mat($"{Art}/Materials/{name}.mat", "Universal Render Pipeline/Lit");
            var t = AssetDatabase.LoadAssetAtPath<Texture2D>($"{Art}/Textures/{texture}.png"); if (t == null) throw new FileNotFoundException("Missing texture " + texture);
            m.SetTexture("_BaseMap", t); m.SetColor("_BaseColor", new Color(.52f, .52f, .52f)); m.SetFloat("_Smoothness", .12f); m.SetFloat("_Metallic", 0f);
            m.SetTexture("_EmissionMap", t); m.SetColor("_EmissionColor", new Color(glow, glow, glow)); m.EnableKeyword("_EMISSION"); m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            m.SetFloat("_Cull", (float)(cutout ? CullMode.Off : CullMode.Back));
            if (!cutout) return m;
            m.SetFloat("_AlphaClip", 1f); m.SetFloat("_Cutoff", .5f); m.EnableKeyword("_ALPHATEST_ON"); m.renderQueue = (int)RenderQueue.AlphaTest; m.doubleSidedGI = true;
            return m;
        }

        static Material Flat(string path, string shader, Color c) { var m = Mat(path, shader); m.SetColor("_BaseColor", c); if (m.HasProperty("_Smoothness")) m.SetFloat("_Smoothness", .1f); return m; }

        // ---------------------------------------------------------------- SUGA-ROLL
        static FighterDefinition BuildSugaRoll()
        {
            string fbx = Art + "/SugaRoll.fbx";
            var materials = new Dictionary<string, Material>
            {
                ["SR_Skin"] = Paint("SR_Skin", "T_Skin"), ["SR_Cloth"] = Paint("SR_Cloth", "T_Cloth"), ["SR_Props"] = Paint("SR_Props", "T_Props"),
                ["SR_Hair"] = Paint("SR_Hair", "T_Hair", .6f, true), ["SR_PhoneScreen"] = Paint("SR_PhoneScreen", "T_Screen", 1.15f),
                ["SR_Ink"] = Flat(Art + "/Materials/SR_Ink.mat", "Universal Render Pipeline/Unlit", new Color(.035f, .03f, .035f))
            };

            var clips = AssetDatabase.LoadAllAssetsAtPath(fbx).OfType<AnimationClip>().Where(c => !c.name.StartsWith("__preview__", StringComparison.Ordinal)).ToDictionary(c => c.name);
            var missing = Clips.Where(c => !clips.ContainsKey(c)).ToArray(); if (missing.Length > 0) throw new InvalidOperationException("SugaRoll.fbx has no clip for: " + string.Join(", ", missing));
            string controllerPath = Art + "/SugaRoll.controller"; AssetDatabase.DeleteAsset(controllerPath);
            var controller = AnimatorController.CreateAnimatorControllerAtPath(controllerPath); var machine = controller.layers[0].stateMachine;
            foreach (var c in Clips) { var s = machine.AddState(c); s.motion = clips[c]; if (c == "Idle") machine.defaultState = s; }

            // Root moves and mirrors; "Turn" makes him look along +X; the model keeps the rotation it was imported with.
            var root = new GameObject("SugaRoll"); var turn = new GameObject("Turn").transform; turn.SetParent(root.transform, false); turn.localRotation = Quaternion.Euler(0f, 90f, 0f);
            var model = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(fbx)); model.transform.SetParent(turn, false);
            foreach (var r in model.GetComponentsInChildren<Renderer>())
            {
                r.sharedMaterials = r.sharedMaterials.Select(m => m != null && materials.TryGetValue(m.name, out var ours) ? ours : throw new InvalidOperationException($"{r.name} uses an unknown material: {(m == null ? "none" : m.name)}")).ToArray();
                if (r.sharedMaterials.Contains(materials["SR_Ink"])) r.shadowCastingMode = ShadowCastingMode.Off;
                if (r is SkinnedMeshRenderer skin) skin.updateWhenOffscreen = true;
            }
            var animator = model.GetComponent<Animator>(); if (animator == null) animator = model.AddComponent<Animator>();
            animator.runtimeAnimatorController = controller; animator.applyRootMotion = false; animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            root.AddComponent<FighterView>().Animator = animator;
            var prefab = PrefabUtility.SaveAsPrefabAsset(root, Art + "/SugaRoll.prefab"); UnityEngine.Object.DestroyImmediate(root);

            string path = Data + "/SugaRoll.asset"; var def = AssetDatabase.LoadAssetAtPath<FighterDefinition>(path);
            if (def == null)
            {
                def = ScriptableObject.CreateInstance<FighterDefinition>(); var s = def.Stats; s.Id = "suga-roll"; s.DisplayName = "SUGA-ROLL";
                s.Light.Name = "Jab"; s.Heavy.Name = "Slipper Kick"; s.CrouchLight.Name = "Low Slide"; s.Air.Name = "Falling Phone"; s.Special.Name = "All In";
                AssetDatabase.CreateAsset(def, path);
            }
            def.Prefab = prefab.GetComponent<FighterView>(); EditorUtility.SetDirty(def); return def;
        }

        static FighterRoster BuildRoster(FighterDefinition first)
        {
            string path = Data + "/Roster.asset"; var r = AssetDatabase.LoadAssetAtPath<FighterRoster>(path);
            if (r == null) { r = ScriptableObject.CreateInstance<FighterRoster>(); AssetDatabase.CreateAsset(r, path); }
            if (!r.Fighters.Contains(first)) r.Fighters.Insert(0, first);
            EditorUtility.SetDirty(r); return r;
        }

        // ---------------------------------------------------------------- scenes
        static void BuildScenes(FighterRoster roster)
        {
            var list = new List<EditorBuildSettingsScene>();
            void Make(string name, Action fill)
            {
                var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); Stage(); fill();
                string path = $"{SceneFolder}/{name}.unity"; if (!EditorSceneManager.SaveScene(scene, path)) throw new IOException("Could not save " + path);
                list.Add(new EditorBuildSettingsScene(path, true));
            }

            Make(Scenes.MainMenu, () => { Cam(new Vector3(-1.1f, 1.15f, -4.2f)); Statue(roster, .55f, -1f); new GameObject("Main Menu").AddComponent<MainMenuScreen>(); });
            Make(Scenes.CharacterSelect, () => { Cam(new Vector3(0f, .75f, -6.2f)); new GameObject("Character Select").AddComponent<CharacterSelectScreen>().Roster = roster; });
            Make(Scenes.Fight, () =>
            {
                var runner = new GameObject("Fight").AddComponent<FightRunner>(); runner.Roster = roster; runner.Camera = Cam(new Vector3(0f, 1.15f, -6f)).gameObject.AddComponent<FightCamera>();
            });
            Make(Scenes.Results, () => { Cam(new Vector3(0f, 1.2f, -7f)); new GameObject("Results").AddComponent<ResultsScreen>(); });
            EditorBuildSettings.scenes = list.ToArray();
        }

        static void Statue(FighterRoster roster, float x, float side)
        {
            var g = (GameObject)PrefabUtility.InstantiatePrefab(roster.Fighters[0].Prefab.gameObject); g.transform.position = new Vector3(x, 0f, 0f); g.transform.localScale = new Vector3(side, 1f, 1f);
        }

        static Camera Cam(Vector3 at)
        {
            var c = new GameObject("Main Camera", typeof(Camera), typeof(AudioListener)).GetComponent<Camera>(); c.tag = "MainCamera";
            c.transform.SetPositionAndRotation(at, Quaternion.Euler(2f, 0f, 0f)); c.fieldOfView = 34f; c.nearClipPlane = .1f; c.farClipPlane = 80f;
            c.clearFlags = CameraClearFlags.SolidColor; c.backgroundColor = new Color(.13f, .15f, .20f); return c;
        }

        /// <summary>The plain test arena: floor, back wall, a line every metre, side posts at the edges the rules use.</summary>
        static void Stage()
        {
            const string lit = "Universal Render Pipeline/Lit"; string m = Settings + "/Arena ";
            var floor = Flat(m + "Floor.mat", lit, new Color(.34f, .31f, .30f)); var wall = Flat(m + "Wall.mat", lit, new Color(.24f, .28f, .36f)); var line = Flat(m + "Line.mat", lit, new Color(.80f, .60f, .28f));
            var arena = new GameObject("Arena").transform;
            void Box(string name, Vector3 at, Vector3 size, Material mat)
            {
                var g = GameObject.CreatePrimitive(PrimitiveType.Cube); UnityEngine.Object.DestroyImmediate(g.GetComponent<Collider>());
                g.name = name; g.transform.SetParent(arena, false); g.transform.localPosition = at; g.transform.localScale = size; g.GetComponent<Renderer>().sharedMaterial = mat; g.isStatic = true;
            }
            float half = new MatchConfig().ArenaHalfWidth / 1000f;
            Box("Floor", new Vector3(0f, -.1f, 1f), new Vector3(30f, .2f, 12f), floor); Box("Wall", new Vector3(0f, 3f, 5f), new Vector3(30f, 7f, .3f), wall);
            for (int x = -(int)half; x <= (int)half; x++) Box("Line " + x, new Vector3(x, .002f, 1.4f), new Vector3(.03f, .01f, 6f), line);
            foreach (int s in new[] { -1, 1 }) Box("Post", new Vector3(s * (half + .15f), 1.5f, .8f), new Vector3(.3f, 3f, .3f), line);

            var sun = new GameObject("Key Light").AddComponent<Light>(); sun.type = LightType.Directional; sun.color = new Color(1f, .90f, .78f); sun.intensity = 1.15f; sun.shadows = LightShadows.Soft; sun.transform.rotation = Quaternion.Euler(42f, 32f, 0f);
            var rim = new GameObject("Rim Light").AddComponent<Light>(); rim.type = LightType.Directional; rim.color = new Color(1f, .78f, .48f); rim.intensity = .45f; rim.transform.rotation = Quaternion.Euler(28f, 205f, 0f);
            RenderSettings.ambientMode = AmbientMode.Flat; RenderSettings.ambientLight = new Color(.42f, .46f, .55f); RenderSettings.skybox = null;
        }
    }
}
