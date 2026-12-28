using UnityEngine;
using UnityEngine.UI;

namespace Revolusyon.Game
{
    /// <summary>Player 1 picks, then the second fighter is picked, then the fight starts.</summary>
    public sealed class CharacterSelectScreen : MonoBehaviour
    {
        [SerializeField] FighterRoster _roster;
        Button _first; Text _title; int _picking; float _ready; readonly FighterView[] _shown = new FighterView[2];

        public FighterRoster Roster { get => _roster; set => _roster = value; }

        void Start()
        {
            GameSession.Picks[0] = GameSession.Picks[1] = null;
            var root = UiKit.Screen("Character Select"); var low = new Vector2(.5f, 0f);
            _title = UiKit.Label("", root, new Vector2(.5f, 1f), new Vector2(0, -50), new Vector2(1500, 120), 72, UiKit.Gold);
            for (int i = 0; i < _roster.Fighters.Count; i++)
            {
                var f = _roster.Fighters[i]; float x = (i - (_roster.Fighters.Count - 1) / 2f) * 400f;
                var b = UiKit.Button(f.Stats.DisplayName, root, low, new Vector2(x, 160), new Vector2(380, 110), () => Pick(f));
                if (i == 0) _first = b;
            }
            UiKit.Button("BACK", root, low, new Vector2(0, 50), new Vector2(260, 76), Back);
            Ask(); UiKit.Select(_first);
        }

        void Update()
        {
            UiKit.KeepSelection(_first);
            if (PlayerInput.PausePressed()) Back();
        }

        void Ask() => _title.text = _picking == 0 ? "PLAYER 1, CHOOSE YOUR FIGHTER" : GameSession.VsComputer ? "CHOOSE YOUR OPPONENT" : "PLAYER 2, CHOOSE YOUR FIGHTER";

        void Pick(FighterDefinition f)
        {
            if (_picking > 1) return;
            GameSession.Picks[_picking] = f;
            var v = _shown[_picking] = Instantiate(f.Prefab); int side = _picking == 0 ? -1 : 1;
            v.transform.position = new Vector3(side * 1.5f, 0f, 0f); v.transform.localScale = new Vector3(-side, 1f, 1f);
            _ready = Mathf.Max(_ready, Time.time + v.Enter() + .5f); // the fight waits for both entrances
            if (++_picking > 1) { _title.text = "GET READY"; Invoke(nameof(Go), Mathf.Max(.9f, _ready - Time.time)); } else Ask();
        }

        void Go() => Scenes.Load(Scenes.Fight);

        void Back()
        {
            if (_picking != 1) { CancelInvoke(); Scenes.Load(Scenes.MainMenu); return; }
            Destroy(_shown[0].gameObject); GameSession.Picks[0] = null; _picking = 0; _ready = 0f; Ask();
        }
    }
}
