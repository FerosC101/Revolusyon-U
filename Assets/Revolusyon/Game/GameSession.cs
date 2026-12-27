using Revolusyon.Core;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Revolusyon.Game
{
    public static class Scenes
    {
        public const string MainMenu = "MainMenu", CharacterSelect = "CharacterSelect", Fight = "Fight", Results = "Results";
        public static void Load(string scene) { Time.timeScale = 1f; SceneManager.LoadScene(scene); }
    }

    /// <summary>Choices carried from one screen to the next.</summary>
    public static class GameSession
    {
        public static bool VsComputer = true;
        public static AiLevel Level = AiLevel.Normal;
        public static readonly FighterDefinition[] Picks = new FighterDefinition[2];
        /// <summary>Winner of the last match: 0, 1, or -1 for a draw.</summary>
        public static int Winner = -1;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Reset() { VsComputer = true; Level = AiLevel.Normal; Picks[0] = Picks[1] = null; Winner = -1; }

        public static string PlayerName(int i) => i == 0 ? "PLAYER 1" : VsComputer ? "COMPUTER" : "PLAYER 2";
    }
}
