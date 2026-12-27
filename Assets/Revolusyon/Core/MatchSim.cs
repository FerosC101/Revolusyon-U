using System;
using System.Collections.Generic;

namespace Revolusyon.Core
{
    public enum MatchPhase { Intro, Fighting, RoundEnd, MatchEnd }
    public enum FightEventType { RoundStart, FightStart, AttackStarted, Hit, Blocked, KnockOut, TimeUp, RoundOver, MatchOver }

    /// <summary>Something that happened this step, for sound, effects and menus. Player is -1 for a draw.</summary>
    public readonly struct FightEvent
    {
        public readonly FightEventType Type; public readonly int Player, Damage, X, Y;
        public FightEvent(FightEventType type, int player, int damage = 0, int x = 0, int y = 0) { Type = type; Player = player; Damage = damage; X = x; Y = y; }
    }

    [Serializable]
    public class MatchConfig
    {
        public int ArenaHalfWidth = 6000, StartGap = 3000;
        public int RoundSteps = 60 * 60, IntroSteps = 90, RoundEndSteps = 150;
        public int RoundsToWin = 2;
    }

    /// <summary>
    /// The whole fight. Call Step 60 times a second with both players' buttons.
    /// Whole numbers only: the same inputs always give the same fight, on any computer.
    /// </summary>
    public sealed class MatchSim
    {
        public const int StepsPerSecond = 60;
        const int BufferSteps = 6, StunFriction = 4;
        const Buttons AttackButtons = Buttons.Light | Buttons.Heavy | Buttons.Special;

        public readonly MatchConfig Config;
        public readonly FighterState[] Fighters;
        /// <summary>Events from the latest Step only.</summary>
        public readonly List<FightEvent> Events = new List<FightEvent>();

        public MatchPhase Phase { get; private set; }
        public int PhaseStep { get; private set; }
        public int Round { get; private set; }
        public int TimeLeft { get; private set; }
        public int HitStop { get; private set; }
        /// <summary>0 or 1 once the match has a winner, -1 before that or for a draw.</summary>
        public int Winner { get; private set; } = -1;
        public int SecondsLeft => (TimeLeft + StepsPerSecond - 1) / StepsPerSecond;

        public MatchSim(MatchConfig config, FighterStats player1, FighterStats player2)
        {
            Config = config ?? throw new ArgumentNullException(nameof(config));
            foreach (var s in new[] { player1, player2 })
            {
                if (s == null) throw new ArgumentNullException(nameof(player1), "Both fighters need stats.");
                var p = s.Problems();
                if (p.Count > 0) throw new ArgumentException($"Fighter '{s.Id}' cannot fight: {string.Join(" ", p)}");
            }
            Fighters = new[] { new FighterState(player1), new FighterState(player2) };
            StartRound();
        }

        void StartRound()
        {
            Round++; TimeLeft = Config.RoundSteps; HitStop = 0;
            Fighters[0].ResetForRound(-Config.StartGap / 2, 1); Fighters[1].ResetForRound(Config.StartGap / 2, -1);
            SetPhase(MatchPhase.Intro);
        }

        void SetPhase(MatchPhase p) { Phase = p; PhaseStep = 0; }

        public void Step(InputFrame player1, InputFrame player2)
        {
            Events.Clear();
            if (Phase == MatchPhase.MatchEnd) { PhaseStep++; Fighters[0].ActionStep++; Fighters[1].ActionStep++; return; }
            if (Phase == MatchPhase.Intro && PhaseStep == 0) Events.Add(new FightEvent(FightEventType.RoundStart, -1));
            PhaseStep++;

            bool fighting = Phase == MatchPhase.Fighting;
            var i1 = fighting ? player1 : default; var i2 = fighting ? player2 : default;
            ReadButtons(Fighters[0], player1, fighting); ReadButtons(Fighters[1], player2, fighting);

            if (HitStop > 0) { HitStop--; return; }

            Advance(0, i1); Advance(1, i2);
            KeepApart();
            if (fighting) { ResolveHits(); if (Phase == MatchPhase.Fighting) CheckRoundOver(); }
            else if (Phase == MatchPhase.Intro && PhaseStep >= Config.IntroSteps) { SetPhase(MatchPhase.Fighting); Events.Add(new FightEvent(FightEventType.FightStart, -1)); }
            else if (Phase == MatchPhase.RoundEnd && PhaseStep >= Config.RoundEndSteps) FinishRound();
        }

        static void ReadButtons(FighterState f, InputFrame input, bool listen)
        {
            // Previous is kept outside the fight too, so a button held through the intro does not count as a press.
            var pressed = input.Held & ~f.Previous & AttackButtons;
            f.Previous = input.Held;
            if (listen && pressed != Buttons.None) { f.Buffered = pressed; f.BufferLeft = BufferSteps; }
            else if (f.BufferLeft > 0 && --f.BufferLeft == 0) f.Buffered = Buttons.None;
        }

        void Advance(int index, InputFrame input)
        {
            var f = Fighters[index]; var other = Fighters[1 - index];
            f.ActionStep++;

            switch (f.Action)
            {
                case FighterAction.Attack:
                    var move = f.CurrentMove;
                    if (!f.Airborne) f.VelocityX = f.ActionStep < move.Startup + move.Active ? move.Lunge * f.Facing : 0;
                    if (f.ActionStep >= move.Total) f.Restart(f.Airborne ? FighterAction.Jump : FighterAction.Idle);
                    break;
                case FighterAction.Hitstun:
                case FighterAction.Blockstun:
                    f.VelocityX = Toward0(f.VelocityX, f.Airborne ? 0 : StunFriction);
                    if (f.Action == FighterAction.Blockstun) f.Crouching = input.Has(Buttons.Down);
                    if (f.ActionStep >= f.StunLength && !f.Airborne) f.Restart(FighterAction.Idle);
                    break;
                case FighterAction.KnockedOut:
                    f.VelocityX = Toward0(f.VelocityX, f.Airborne ? 0 : StunFriction); break;
            }
            if (f.CanAct) Decide(index, f, other, input);
            Move(f);
        }

        void Decide(int index, FighterState f, FighterState other, InputFrame input)
        {
            if (f.Airborne)
            {
                f.Set(FighterAction.Jump);
                if (!f.AirAttackUsed && (f.Buffered & (Buttons.Light | Buttons.Heavy)) != 0) { f.AirAttackUsed = true; StartMove(index, f, MoveSlot.Air); }
                return;
            }
            f.AirAttackUsed = false; f.VelocityX = 0;
            if (other.X != f.X) f.Facing = other.X > f.X ? 1 : -1;
            f.Crouching = input.Has(Buttons.Down);

            if ((f.Buffered & Buttons.Special) != 0 && f.Meter >= f.Stats.Special.MeterCost) { StartMove(index, f, MoveSlot.Special); return; }
            if ((f.Buffered & Buttons.Heavy) != 0) { StartMove(index, f, MoveSlot.Heavy); return; }
            if ((f.Buffered & Buttons.Light) != 0) { StartMove(index, f, f.Crouching ? MoveSlot.CrouchLight : MoveSlot.Light); return; }

            if (input.Has(Buttons.Block)) f.Set(FighterAction.Block);
            else if (input.Has(Buttons.Up) && !f.Crouching)
            {
                f.Restart(FighterAction.Jump); f.VelocityY = f.Stats.JumpSpeed; f.VelocityX = input.Horizontal * f.Stats.JumpDrift;
            }
            else if (f.Crouching) f.Set(FighterAction.Crouch);
            else if (input.Horizontal == 0) f.Set(FighterAction.Idle);
            else
            {
                bool forward = input.Horizontal == f.Facing;
                f.VelocityX = input.Horizontal * (forward ? f.Stats.WalkForward : f.Stats.WalkBack);
                f.Set(forward ? FighterAction.WalkForward : FighterAction.WalkBack);
            }
        }

        void StartMove(int index, FighterState f, MoveSlot slot)
        {
            f.MoveSlot = slot; f.Restart(FighterAction.Attack); f.HasHit = false; f.Buffered = Buttons.None; f.BufferLeft = 0;
            if (slot != MoveSlot.CrouchLight) f.Crouching = false;
            f.Meter -= f.CurrentMove.MeterCost;
            Events.Add(new FightEvent(FightEventType.AttackStarted, index, 0, f.X, f.Y));
        }

        static void Move(FighterState f)
        {
            f.X += f.VelocityX;
            if (!f.Airborne) return;
            f.Y += f.VelocityY; f.VelocityY -= f.Stats.Gravity;
            if (f.Y > 0) return;
            f.Y = 0; f.VelocityY = 0;
            if (f.Action == FighterAction.Jump || f.Action == FighterAction.Attack) { f.VelocityX = 0; f.Restart(FighterAction.Idle); }
        }

        void KeepApart()
        {
            var a = Fighters[0]; var b = Fighters[1];
            Clamp(a); Clamp(b);
            // Only the lower 60% of a body pushes, so a jump can clear a standing opponent.
            if (a.Y >= b.Y + b.BodyHeight * 6 / 10 || b.Y >= a.Y + a.BodyHeight * 6 / 10) return;
            int need = (a.Stats.Width + b.Stats.Width) / 2, overlap = need - Math.Abs(a.X - b.X);
            if (overlap <= 0) return;
            int side = a.X == b.X ? a.Facing : Math.Sign(b.X - a.X);
            a.X -= side * (overlap / 2); b.X += side * (overlap - overlap / 2);
            // A fighter against the wall cannot give way, so the other one takes the rest.
            int ax = a.X, bx = b.X; Clamp(a); Clamp(b);
            if (a.X != ax) { b.X = a.X + side * need; Clamp(b); }
            else if (b.X != bx) { a.X = b.X - side * need; Clamp(a); }
        }

        void Clamp(FighterState f)
        {
            int limit = Config.ArenaHalfWidth - f.Stats.Width / 2;
            f.X = Math.Max(-limit, Math.Min(limit, f.X));
        }

        void ResolveHits()
        {
            // Look at both attacks before applying either, so nobody wins a trade for being player 1.
            bool first = Connects(Fighters[0], Fighters[1]), second = Connects(Fighters[1], Fighters[0]);
            var m1 = Fighters[0].CurrentMove; var m2 = Fighters[1].CurrentMove;
            bool guard1 = Guards(Fighters[0], m2), guard2 = Guards(Fighters[1], m1);
            if (first) Apply(0, m1, guard2);
            if (second) Apply(1, m2, guard1);
        }

        static bool Connects(FighterState a, FighterState d)
        {
            if (!a.Attacking || a.HasHit || d.Action == FighterAction.KnockedOut) return false;
            var m = a.CurrentMove;
            if (!m.IsActive(a.ActionStep)) return false;
            int near = a.X + a.Facing * m.BoxForward, far = near + a.Facing * m.BoxWidth;
            int left = Math.Min(near, far), right = Math.Max(near, far), bottom = a.Y + m.BoxBottom, half = d.Stats.Width / 2;
            return right > d.X - half && left < d.X + half && bottom + m.BoxHeight > d.Y && bottom < d.Y + d.BodyHeight;
        }

        static bool Guards(FighterState d, MoveData m)
        {
            if (m == null || d.Airborne || (d.Action != FighterAction.Block && d.Action != FighterAction.Blockstun)) return false;
            return m.Level == HitLevel.Mid || (m.Level == HitLevel.Low) == d.Crouching;
        }

        void Apply(int attacker, MoveData m, bool guarded)
        {
            var a = Fighters[attacker]; var d = Fighters[1 - attacker];
            a.HasHit = true;
            int damage = guarded ? m.ChipDamage : m.Damage;
            d.Health = Math.Max(0, d.Health - damage);
            a.Meter = Math.Min(FighterState.MaxMeter, a.Meter + (guarded ? m.MeterGain / 2 : m.MeterGain));
            if (guarded) d.Meter = Math.Min(FighterState.MaxMeter, d.Meter + m.MeterGain / 2);
            d.VelocityX = a.Facing * (guarded ? m.Knockback / 2 : m.Knockback);
            HitStop = Math.Max(HitStop, m.HitStop);
            Events.Add(new FightEvent(guarded ? FightEventType.Blocked : FightEventType.Hit, attacker, damage, (a.X + d.X) / 2, a.Y + m.BoxBottom + m.BoxHeight / 2));

            if (d.Health == 0)
            {
                d.Restart(FighterAction.KnockedOut); d.Crouching = false;
                Events.Add(new FightEvent(FightEventType.KnockOut, 1 - attacker, 0, d.X, d.Y));
                return;
            }
            d.StunLength = guarded ? m.Blockstun : m.Hitstun;
            d.Restart(guarded ? FighterAction.Blockstun : FighterAction.Hitstun);
        }

        void CheckRoundOver()
        {
            var a = Fighters[0]; var b = Fighters[1];
            bool ko = a.Health == 0 || b.Health == 0;
            if (!ko && --TimeLeft > 0) return;
            if (!ko) Events.Add(new FightEvent(FightEventType.TimeUp, -1));

            // Compare shares of full health, so a tougher fighter gets no free time-out win.
            long h1 = (long)a.Health * b.Stats.MaxHealth, h2 = (long)b.Health * a.Stats.MaxHealth;
            int winner = h1 == h2 ? -1 : h1 > h2 ? 0 : 1;
            for (int i = 0; i < 2; i++) if (winner == i || winner < 0) Fighters[i].RoundsWon++;
            Events.Add(new FightEvent(FightEventType.RoundOver, winner));
            SetPhase(MatchPhase.RoundEnd);
        }

        void FinishRound()
        {
            bool one = Fighters[0].RoundsWon >= Config.RoundsToWin, two = Fighters[1].RoundsWon >= Config.RoundsToWin;
            if (!one && !two) { StartRound(); return; }
            Winner = one && two ? -1 : one ? 0 : 1;
            if (Winner >= 0) Fighters[Winner].Restart(FighterAction.Victory);
            SetPhase(MatchPhase.MatchEnd);
            Events.Add(new FightEvent(FightEventType.MatchOver, Winner));
        }

        /// <summary>One number for the whole match state; two computers in step have the same one.</summary>
        public int StateHash()
        {
            unchecked
            {
                int h = 17;
                void Add(int v) { h = h * 31 + v; }
                Add((int)Phase); Add(PhaseStep); Add(Round); Add(TimeLeft); Add(HitStop); Add(Winner);
                foreach (var f in Fighters)
                {
                    Add(f.X); Add(f.Y); Add(f.VelocityX); Add(f.VelocityY); Add(f.Facing); Add(f.Health); Add(f.Meter); Add(f.RoundsWon);
                    Add((int)f.Action); Add((int)f.MoveSlot); Add(f.ActionStep); Add(f.StunLength); Add((f.Crouching ? 1 : 0) | (f.HasHit ? 2 : 0) | (f.AirAttackUsed ? 4 : 0));
                    Add((int)f.Previous); Add((int)f.Buffered); Add(f.BufferLeft);
                }
                return h;
            }
        }

        static int Toward0(int v, int by) => v > 0 ? Math.Max(0, v - by) : Math.Min(0, v + by);
    }
}
