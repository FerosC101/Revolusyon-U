using UnityEngine;
using UnityEngine.UI;

namespace Revolusyon.Game
{
    public sealed class ResultsScreen : MonoBehaviour
    {
        Button _first;

        void Start()
        {
            int w = GameSession.Winner; var pick = w < 0 ? null : GameSession.Picks[w];
            var root = UiKit.Screen("Results"); var mid = new Vector2(.5f, .5f); var size = new Vector2(620, 92);
            UiKit.Label(w < 0 ? "DRAW" : GameSession.PlayerName(w) + " WINS", root, mid, new Vector2(0, 250), new Vector2(1700, 200), 140, UiKit.Gold);
            if (pick != null) UiKit.Label(pick.Stats.DisplayName, root, mid, new Vector2(0, 130), new Vector2(1200, 80), 56, UiKit.Paper);
            _first = UiKit.Button("REMATCH", root, mid, new Vector2(0, -10), size, () => Scenes.Load(Scenes.Fight));
            UiKit.Button("CHANGE FIGHTERS", root, mid, new Vector2(0, -120), size, () => Scenes.Load(Scenes.CharacterSelect));
            UiKit.Button("MAIN MENU", root, mid, new Vector2(0, -230), size, () => Scenes.Load(Scenes.MainMenu));
            UiKit.Select(_first);
        }

        void Update() => UiKit.KeepSelection(_first);
    }
}
