using System;
using Revolusyon.Core;
using UnityEngine;
using UnityEngine.UI;

namespace Revolusyon.Game
{
    /// <summary>Runs a match in the Fight scene: reads input, steps the simulation 60 times a second, draws the result.</summary>
    public sealed class FightRunner : MonoBehaviour
    {
        const float ResultsDelay = 3f;

        [SerializeField] FighterRoster _roster;
        [SerializeField] FightCamera _camera;
        [SerializeField] MatchConfig _config = new MatchConfig();

        readonly StepClock _clock = new StepClock(); readonly FighterView[] _views = new FighterView[2];
        PlayerInput[] _input; AiController _ai; FightHud _hud; GameObject _pause; Button _resume; float _overFor; bool _leaving;

        public MatchSim Sim { get; private set; }
        /// <summary>Hits, knock-outs and so on, for sound and effects to listen to.</summary>
        public event Action<FightEvent> Happened;

        public FighterRoster Roster { get => _roster; set => _roster = value; }
        public FightCamera Camera { get => _camera; set => _camera = value; }

        void Start()
        {
            // Lets you press Play directly in this scene.
            for (int i = 0; i < 2; i++) if (GameSession.Picks[i] == null) GameSession.Picks[i] = _roster.Fighters[0];
            var picks = GameSession.Picks;
            Sim = new MatchSim(_config, picks[0].Stats, picks[1].Stats);
            _input = new[] { new PlayerInput(0), new PlayerInput(1) };
            if (GameSession.VsComputer) _ai = new AiController(GameSession.Level, (uint)Environment.TickCount);
            for (int i = 0; i < 2; i++) { _views[i] = Instantiate(picks[i].Prefab); _views[i].name = GameSession.PlayerName(i); _views[i].Bind(Sim.Fighters[i]); }
            _hud = new FightHud(Sim, picks);
        }

        void Update()
        {
            if (_leaving) return;
            if (PlayerInput.PausePressed() && Sim.Phase != MatchPhase.MatchEnd) SetPaused(_pause == null || !_pause.activeSelf);
            if (_pause != null && _pause.activeSelf) { UiKit.KeepSelection(_resume); return; }

            _input[0].Sample(); _input[1].Sample();
            for (int n = _clock.Advance(Time.deltaTime); n > 0; n--) Step();
            foreach (var v in _views) v.Draw(_clock.Fraction);
            _hud.Draw(Time.deltaTime);

            if (Sim.Phase != MatchPhase.MatchEnd || (_overFor += Time.deltaTime) < ResultsDelay) return;
            _leaving = true; GameSession.Winner = Sim.Winner; Scenes.Load(Scenes.Results);
        }

        void LateUpdate() { if (_views[0] != null) _camera.Follow(_views[0].transform.position, _views[1].transform.position, Time.deltaTime); }

        void Step()
        {
            Sim.Step(_input[0].Take(), _ai != null ? _ai.Next(Sim, 1) : _input[1].Take());
            foreach (var v in _views) v.AfterStep();
            foreach (var e in Sim.Events)
            {
                if (e.Type == FightEventType.RoundStart) foreach (var v in _views) v.Snap();
                if (e.Type == FightEventType.Hit) _camera.Shake(e.Damage * .0005f);
                _hud.Handle(e); Happened?.Invoke(e);
            }
        }

        void SetPaused(bool on)
        {
            if (_pause == null)
            {
                var root = UiKit.Screen("Pause", 10); _pause = root.gameObject; var mid = new Vector2(.5f, .5f);
                UiKit.Fill("Shade", root, new Color(0, 0, 0, .7f));
                UiKit.Label("PAUSED", root, mid, new Vector2(0, 230), new Vector2(900, 160), 110, UiKit.Paper);
                _resume = UiKit.Button("RESUME", root, mid, new Vector2(0, 40), new Vector2(520, 90), () => SetPaused(false));
                UiKit.Button("RESTART", root, mid, new Vector2(0, -70), new Vector2(520, 90), () => Scenes.Load(Scenes.Fight));
                UiKit.Button("MAIN MENU", root, mid, new Vector2(0, -180), new Vector2(520, 90), () => Scenes.Load(Scenes.MainMenu));
            }
            _pause.SetActive(on); if (on) UiKit.Select(_resume);
        }
    }
}
