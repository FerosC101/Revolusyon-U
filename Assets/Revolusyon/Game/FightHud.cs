using Revolusyon.Core;
using UnityEngine;
using UnityEngine.UI;

namespace Revolusyon.Game
{
    /// <summary>Health, meter, rounds, timer and announcements.</summary>
    public sealed class FightHud
    {
        sealed class Side { public RectTransform Health, Trail, Meter; public Image MeterImage; public Image[] Rounds; public float Shown = 1f; public int Direction; }

        readonly MatchSim _sim; readonly Side[] _sides = new Side[2]; readonly Text _time, _message; float _messageLeft;

        public FightHud(MatchSim sim, FighterDefinition[] picks)
        {
            _sim = sim;
            var root = UiKit.Screen("HUD");
            for (int i = 0; i < 2; i++)
            {
                var a = new Vector2(i, 1f); int d = i == 0 ? 1 : -1; var s = _sides[i] = new Side { Direction = d };
                var back = UiKit.Panel("Health", root, a, new Vector2(60 * d, -60), new Vector2(780, 46), UiKit.Ink);
                s.Trail = UiKit.Fill("Trail", back.transform, UiKit.Paper).rectTransform; s.Health = UiKit.Fill("Bar", back.transform, i == 0 ? UiKit.Red : UiKit.Blue).rectTransform;
                var m = UiKit.Panel("Meter", root, new Vector2(i, 0f), new Vector2(60 * d, 50), new Vector2(520, 26), UiKit.Ink);
                s.MeterImage = UiKit.Fill("Bar", m.transform, UiKit.Gold); s.Meter = s.MeterImage.rectTransform;
                UiKit.Label($"{picks[i].Stats.DisplayName}   {GameSession.PlayerName(i)}", root, a, new Vector2(60 * d, -112), new Vector2(700, 44), 30, UiKit.Paper, i == 0 ? TextAnchor.MiddleLeft : TextAnchor.MiddleRight);
                s.Rounds = new Image[sim.Config.RoundsToWin];
                for (int r = 0; r < s.Rounds.Length; r++) s.Rounds[r] = UiKit.Panel("Round", root, a, new Vector2((816 - r * 42) * d, -116), new Vector2(30, 30), UiKit.Ink);
            }
            var top = new Vector2(.5f, 1f);
            _time = UiKit.Label("", root, top, new Vector2(0, -44), new Vector2(200, 90), 78, UiKit.Paper);
            _message = UiKit.Label("", root, new Vector2(.5f, .62f), Vector2.zero, new Vector2(1600, 220), 150, UiKit.Gold);
        }

        public void Say(string text, float seconds) { _message.text = text; _messageLeft = seconds; }

        public void Handle(in FightEvent e)
        {
            switch (e.Type)
            {
                case FightEventType.RoundStart: Say(_sim.Round >= _sim.Config.RoundsToWin * 2 - 1 ? "FINAL ROUND" : "ROUND " + _sim.Round, 1.3f); break;
                case FightEventType.FightStart: Say("FIGHT!", .7f); break;
                case FightEventType.KnockOut: Say("K.O.", 1.8f); break;
                case FightEventType.TimeUp: Say("TIME", 1.8f); break;
                case FightEventType.MatchOver: Say(e.Player < 0 ? "DRAW" : GameSession.PlayerName(e.Player) + " WINS", 9f); break;
            }
        }

        public void Draw(float dt)
        {
            _time.text = _sim.SecondsLeft.ToString();
            if (_messageLeft > 0f && (_messageLeft -= dt) <= 0f) _message.text = "";
            for (int i = 0; i < 2; i++)
            {
                var f = _sim.Fighters[i]; var s = _sides[i]; float health = (float)f.Health / f.Stats.MaxHealth;
                s.Shown = health > s.Shown ? health : Mathf.MoveTowards(s.Shown, health, dt * .35f);
                Stretch(s.Health, health, s.Direction); Stretch(s.Trail, s.Shown, s.Direction); Stretch(s.Meter, (float)f.Meter / FighterState.MaxMeter, s.Direction);
                s.MeterImage.color = f.Meter >= f.Stats.Special.MeterCost ? UiKit.Gold : new Color(.55f, .45f, .25f);
                for (int r = 0; r < s.Rounds.Length; r++) s.Rounds[r].color = r < f.RoundsWon ? UiKit.Gold : UiKit.Ink;
            }
        }

        /// <summary>Health drains towards the outside edge of the screen.</summary>
        static void Stretch(RectTransform r, float amount, int direction)
        {
            r.anchorMin = new Vector2(direction > 0 ? 0f : 1f - amount, 0f); r.anchorMax = new Vector2(direction > 0 ? amount : 1f, 1f);
        }
    }
}
