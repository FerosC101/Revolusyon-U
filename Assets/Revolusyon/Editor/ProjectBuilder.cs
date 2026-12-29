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
    /// Makes the materials, every fighter's prefab and data, and the four scenes. Runs by itself the first time the project opens.
    /// Fighter data that already exists is kept, so your tuning is never overwritten.
    /// </summary>
    public static class ProjectBuilder
    {
        const string Root = "Assets/Revolusyon", Art = Root + "/Art", Data = Root + "/Data", SceneFolder = Root + "/Scenes", Settings = Root + "/Settings";
        static readonly string[] Clips = { "Idle", "WalkForward", "WalkBack", "Crouch", "Jump", "Block", "BlockCrouch", "Light", "Heavy", "CrouchLight", "Air", "Special", "Hit", "KnockedOut", "Victory" };

        /// <summary>Everything the builder needs to turn one FBX into a playable fighter. Add a fighter by adding a line to Cast.</summary>
        sealed class FighterSource
        {
            public string Folder;                      // under Art, and the name of the FBX
            public string Prefix;                      // of the material names inside the FBX
            /// <summary>
            /// The materials of the model. Each has a painting T_Name.png, and may have T_Name_N.png (bumps) and T_Name_Mask.png (metal and shine).
            /// Old...: effect pieces that still use the first paintings. Glow: lit from inside. Glass: see-through. Cloth is drawn from both sides.
            /// </summary>
            public string Paints;
            public Func<FighterStats> Stats;
            public Color Accent;
            public float Stride;                       // metres one walk cycle covers
            public string AttackFace;
            /// <summary>Clips played one after another when the fighter is picked, before its idle. They must not be used in Moves.</summary>
            public string[] Entrance = Array.Empty<string>();
            /// <summary>Which clip each basic state plays, where the clip has its own name. The other named moves say which clip they play in Core/FighterMoves.cs. Clips nobody uses are added under their own name, ready for later moves.</summary>
            public Dictionary<string, string> Moves = new Dictionary<string, string>();
        }

        static readonly FighterSource[] Cast =
        {
            new FighterSource
            {
                Folder = "SugaRoll", Prefix = "SR_", Stats = FighterPresets.SugaRoll, Accent = new Color(1f, .72f, .2f), Stride = .95f, AttackFace = "Grin_Confident",
                Paints = "Skin Cloth Gear OldProps Glow PhoneScreen",
            },
            new FighterSource
            {
                Folder = "BoyBakal", Prefix = "BB_", Stats = FighterPresets.BoyBakal, Accent = new Color(1f, .45f, .12f), Stride = 1.07f, AttackFace = "Rage",
                Paints = "Skin Cloth Gear Props Glow",
                Moves = { ["Light"] = "PipeJab", ["Heavy"] = "PileDriver", ["CrouchLight"] = "Groundbreaker", ["Special"] = "DemolitionDay" }
            },
            new FighterSource
            {
                Folder = "Marites", Prefix = "MT_", Stats = FighterPresets.Marites, Accent = new Color(.72f, .42f, .95f), Stride = .66f, AttackFace = "Rage",
                Paints = "Skin Cloth Gear Props OldProps Glow Glass",
                Moves = { ["Light"] = "FanSlap", ["Heavy"] = "WashboardSlam", ["CrouchLight"] = "SoapSpill", ["Special"] = "LaundryDay" }
            },
            new FighterSource
            {
                Folder = "LolaVolta", Prefix = "LV_", Stats = FighterPresets.LolaVolta, Accent = new Color(.25f, .65f, 1f), Stride = 1f, AttackFace = "Rage",
                Paints = "Skin Cloth Gear Mech OldBike Glass OldGlass",
                Entrance = new[] { "Entrance", "MechaLola" }, // the only place the e-bike is seen; she fights as the robot
                Moves =
                {
                    ["Idle"] = "MechaIdle", ["WalkForward"] = "MechaWalk", ["WalkBack"] = "MechaWalkBack", ["Crouch"] = "MechaCrouch", ["Jump"] = "MechaJump", ["Block"] = "MechaBlock", ["BlockCrouch"] = "MechaBlockCrouch",
                    ["Light"] = "MechaPunch", ["Heavy"] = "MechaSlam", ["CrouchLight"] = "MechaSweep", ["Air"] = "MechaDrop", ["Special"] = "MechaWheel", ["Hit"] = "MechaHit", ["KnockedOut"] = "MechaKnockedOut", ["Victory"] = "MechaVictory"
                }
            },
            new FighterSource
            {
                Folder = "Promptita", Prefix = "PR_", Stats = FighterPresets.Promptita, Accent = new Color(.15f, .85f, .8f), Stride = .58f, AttackFace = "Grin_Confident",
                Paints = "Skin Cloth Gear OldGear Glow Glass",
                Moves = { ["Light"] = "PhoneFlash", ["Heavy"] = "HeelDrop", ["CrouchLight"] = "LowSwipe", ["Special"] = "Masterpiece" }
            },
            new FighterSource
            {
                Folder = "TomasTagay", Prefix = "TT_", Stats = FighterPresets.TomasTagay, Accent = new Color(.92f, .62f, .16f), Stride = .65f, AttackFace = "Rage",
                Paints = "Skin Cloth Gear Props OldGear OldProps Glow",
                Moves = { ["Light"] = "LazyBackhand", ["Heavy"] = "BellyFlop", ["CrouchLight"] = "ClogKick", ["Special"] = "KaraokeNight" }
            },
            new FighterSource
            {
                Folder = "Hoardencia", Prefix = "HD_", Stats = FighterPresets.Hoardencia, Accent = new Color(.72f, .2f, .24f), Stride = .62f, AttackFace = "Grin_Confident",
                Paints = "Skin Cloth Gear Props OldProps Glow Glass OldGlass",
                Moves = { ["Light"] = "ElbowOut", ["Heavy"] = "FamilySize", ["CrouchLight"] = "WetFloor", ["Special"] = "WarehouseAvalanche" }
            },
            new FighterSource
            {
                Folder = "MayorCashiano", Prefix = "MC_", Stats = FighterPresets.MayorCashiano, Accent = new Color(.86f, .66f, .2f), Stride = .55f, AttackFace = "Rage",
                Paints = "Skin Cloth Gear Props OldProps Glow Glass",
                Moves = { ["Light"] = "RingJab", ["Heavy"] = "RubberStamp", ["CrouchLight"] = "LoaferKick", ["Special"] = "Approved" }
            }
        };

        [InitializeOnLoadMethod]
        static void FirstOpen()
        {
            if (Application.isBatchMode || File.Exists(SceneFolder + "/" + Scenes.Fight + ".unity")) return;
            EditorApplication.delayCall += () => { Build(); EditorSceneManager.OpenScene(SceneFolder + "/" + Scenes.MainMenu + ".unity"); };
        }

        [MenuItem("Revolusyon/Rebuild Scenes and Materials")]
        static void Rebuild()
        {
            if (EditorUtility.DisplayDialog("Rebuild", "This replaces the four scenes, the fighters' prefabs and their materials. Fighter data is kept.", "Rebuild", "Cancel")) Build();
        }

        /// <summary>Also the entry point for command-line builds: -executeMethod Revolusyon.EditorTools.ProjectBuilder.Build</summary>
        public static void Build()
        {
            foreach (var f in new[] { Data, SceneFolder, Settings }.Concat(Cast.Select(c => $"{Art}/{c.Folder}/Materials"))) Directory.CreateDirectory(f);
            AssetDatabase.Refresh();
            ConfigureProject();
            var roster = BuildRoster(Cast.Select(BuildFighter).ToArray());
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
        static Material Paint(string folder, string prefix, string paint)
        {
            bool glass = paint.EndsWith("Glass", StringComparison.Ordinal); float glow = paint == "Glow" ? 1f : paint == "PhoneScreen" ? 1.15f : .34f;
            string name = prefix + paint, texture = paint == "PhoneScreen" ? "T_Screen" : "T_" + paint;
            var m = Mat($"{folder}/Materials/{name}.mat", "Universal Render Pipeline/Lit");
            var t = AssetDatabase.LoadAssetAtPath<Texture2D>($"{folder}/Textures/{texture}.png"); if (t == null) throw new FileNotFoundException($"Missing texture {folder}/Textures/{texture}.png");
            m.SetTexture("_BaseMap", t); m.SetColor("_BaseColor", new Color(.8f, .8f, .8f)); m.SetFloat("_Smoothness", .12f); m.SetFloat("_Metallic", 0f);
            m.SetTexture("_EmissionMap", t); m.SetColor("_EmissionColor", new Color(glow, glow, glow)); m.EnableKeyword("_EMISSION"); m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            m.SetFloat("_Cull", (float)(paint == "Cloth" ? CullMode.Off : CullMode.Back));
            var bumps = AssetDatabase.LoadAssetAtPath<Texture2D>($"{folder}/Textures/{texture}_N.png"); var mask = AssetDatabase.LoadAssetAtPath<Texture2D>($"{folder}/Textures/{texture}_Mask.png");
            m.SetTexture("_BumpMap", bumps); m.SetFloat("_BumpScale", 1f); if (bumps != null) m.EnableKeyword("_NORMALMAP"); else m.DisableKeyword("_NORMALMAP");
            m.SetTexture("_MetallicGlossMap", mask); if (mask != null) { m.SetFloat("_Smoothness", 1f); m.EnableKeyword("_METALLICSPECGLOSSMAP"); } else m.DisableKeyword("_METALLICSPECGLOSSMAP");
            m.SetFloat("_Surface", glass ? 1f : 0f); m.SetFloat("_Blend", 0f); m.SetFloat("_ZWrite", glass ? 0f : 1f);
            m.SetFloat("_SrcBlend", (float)(glass ? BlendMode.SrcAlpha : BlendMode.One)); m.SetFloat("_DstBlend", (float)(glass ? BlendMode.OneMinusSrcAlpha : BlendMode.Zero));
            m.SetFloat("_SrcBlendAlpha", 1f); m.SetFloat("_DstBlendAlpha", (float)(glass ? BlendMode.OneMinusSrcAlpha : BlendMode.Zero));
            if (glass) m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT"); else m.DisableKeyword("_SURFACE_TYPE_TRANSPARENT");
            m.SetOverrideTag("RenderType", glass ? "Transparent" : "Opaque"); m.SetShaderPassEnabled("DepthOnly", !glass); m.SetShaderPassEnabled("ShadowCaster", !glass); m.renderQueue = glass ? (int)RenderQueue.Transparent : -1;
            return m;
        }

        static Material Flat(string path, string shader, Color c) { var m = Mat(path, shader); m.SetColor("_BaseColor", c); if (m.HasProperty("_Smoothness")) m.SetFloat("_Smoothness", .1f); return m; }

        // ---------------------------------------------------------------- fighters
        static FighterDefinition BuildFighter(FighterSource source)
        {
            string folder = $"{Art}/{source.Folder}", fbx = $"{folder}/{source.Folder}.fbx";
            var materials = source.Paints.Split(' ').ToDictionary(p => source.Prefix + p, p => Paint(folder, source.Prefix, p));
            string inkName = source.Prefix + "Ink"; var ink = materials[inkName] = Flat($"{folder}/Materials/{inkName}.mat", "Universal Render Pipeline/Unlit", new Color(.035f, .03f, .035f));

            var clips = AssetDatabase.LoadAllAssetsAtPath(fbx).OfType<AnimationClip>().Where(c => !c.name.StartsWith("__preview__", StringComparison.Ordinal)).ToDictionary(c => c.name);
            string dataPath = $"{Data}/{source.Folder}.asset"; var def = AssetDatabase.LoadAssetAtPath<FighterDefinition>(dataPath);
            if (def == null) { def = ScriptableObject.CreateInstance<FighterDefinition>(); def.Stats = source.Stats(); def.Accent = source.Accent; AssetDatabase.CreateAsset(def, dataPath); }
            if (def.Stats.More == null || def.Stats.More.Length == 0) def.Stats.More = source.Stats().More; // data made before there were skills
            var more = def.Stats.More;
            string ClipFor(string state) => source.Moves.TryGetValue(state, out var own) ? own : state;
            var missing = Clips.Select(ClipFor).Concat(source.Entrance).Concat(more.Select(m => m.Move.Clip)).Where(c => !clips.ContainsKey(c)).ToArray(); if (missing.Length > 0) throw new InvalidOperationException($"{fbx} has no clip for: {string.Join(", ", missing)}");
            string controllerPath = $"{folder}/{source.Folder}.controller"; AssetDatabase.DeleteAsset(controllerPath);
            var controller = AnimatorController.CreateAnimatorControllerAtPath(controllerPath); var machine = controller.layers[0].stateMachine;
            foreach (var c in Clips) { var s = machine.AddState(c); s.motion = clips[ClipFor(c)]; if (c == "Idle") machine.defaultState = s; }
            foreach (var m in more) machine.AddState(m.Slot.ToString()).motion = clips[m.Move.Clip];
            foreach (var c in clips.Keys.Except(Clips.Select(ClipFor)).Except(more.Select(m => m.Move.Clip)).OrderBy(c => c, StringComparer.Ordinal)) machine.AddState(Clips.Contains(c) ? "Unused" + c : c).motion = clips[c]; // her bike has its own Idle, which is not the game's Idle

            // Root moves and mirrors; "Turn" makes the fighter look along +X; the model keeps the rotation it was imported with.
            var root = new GameObject(source.Folder); var turn = new GameObject("Turn").transform; turn.SetParent(root.transform, false); turn.localRotation = Quaternion.Euler(0f, 90f, 0f);
            var model = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(fbx)); model.transform.SetParent(turn, false);
            foreach (var r in model.GetComponentsInChildren<Renderer>())
            {
                r.sharedMaterials = r.sharedMaterials.Select(m => m != null && materials.TryGetValue(m.name, out var ours) ? ours : throw new InvalidOperationException($"{r.name} uses an unknown material: {(m == null ? "none" : m.name)}")).ToArray();
                if (r.sharedMaterials.Contains(ink)) r.shadowCastingMode = ShadowCastingMode.Off;
                if (r is SkinnedMeshRenderer skin) skin.updateWhenOffscreen = true;
            }
            var animator = model.GetComponent<Animator>(); if (animator == null) animator = model.AddComponent<Animator>();
            animator.runtimeAnimatorController = controller; animator.applyRootMotion = false; animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            var view = root.AddComponent<FighterView>(); view.Animator = animator; view.Stride = source.Stride; view.AttackFace = source.AttackFace; view.Entrance = source.Entrance;
            var prefab = PrefabUtility.SaveAsPrefabAsset(root, $"{folder}/{source.Folder}.prefab"); UnityEngine.Object.DestroyImmediate(root);

            def.Prefab = prefab.GetComponent<FighterView>(); EditorUtility.SetDirty(def); return def;
        }

        static FighterRoster BuildRoster(FighterDefinition[] cast)
        {
            string path = Data + "/Roster.asset"; var r = AssetDatabase.LoadAssetAtPath<FighterRoster>(path);
            if (r == null) { r = ScriptableObject.CreateInstance<FighterRoster>(); AssetDatabase.CreateAsset(r, path); }
            foreach (var f in cast) if (!r.Fighters.Contains(f)) r.Fighters.Add(f);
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
            Make(Scenes.CharacterSelect, () => { Cam(new Vector3(0f, .9f, -7.2f)); new GameObject("Character Select").AddComponent<CharacterSelectScreen>().Roster = roster; });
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
