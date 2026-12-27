using System;
using Revolusyon.Core;
using UnityEngine;
using UnityEngine.UI;

namespace Revolusyon.Game
{
    public sealed class MainMenuScreen : MonoBehaviour
    {
        Button _first;

        void Start()
        {
            var root = UiKit.Screen("Main Menu"); var left = new Vector2(0f, .5f); var size = new Vector2(620, 92);
            UiKit.Label("REVOLUSYON", root, left, new Vector2(130, 270), new Vector2(1100, 200), 150, UiKit.Gold, TextAnchor.MiddleLeft);
            _first = UiKit.Button("1 PLAYER", root, left, new Vector2(140, 80), size, () => Play(true));
            UiKit.Button("2 PLAYERS", root, left, new Vector2(140, -30), size, () => Play(false));
            Button level = null;
            level = UiKit.Button(LevelText(), root, left, new Vector2(140, -140), size, () =>
            {
                GameSession.Level = (AiLevel)(((int)GameSession.Level + 1) % Enum.GetValues(typeof(AiLevel)).Length); UiKit.SetText(level, LevelText());
            });
            UiKit.Button("QUIT", root, left, new Vector2(140, -250), size, Quit);
            UiKit.Label("P1  WASD, F light, G heavy, H special, Left Shift block\nP2  Arrows, K light, L heavy, ; special, Right Shift block", root, Vector2.zero, new Vector2(140, 50), new Vector2(1200, 90), 28, UiKit.Paper, TextAnchor.MiddleLeft);
            UiKit.Select(_first);
        }

        void Update() => UiKit.KeepSelection(_first);

        static string LevelText() => "COMPUTER: " + GameSession.Level.ToString().ToUpperInvariant();
        static void Play(bool vsComputer) { GameSession.VsComputer = vsComputer; Scenes.Load(Scenes.CharacterSelect); }

        static void Quit()
        {
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }
    }
}
