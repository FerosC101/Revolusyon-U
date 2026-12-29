using System;

namespace Revolusyon.Core
{
    public enum AiLevel { Easy, Normal, Hard }

    /// <summary>Simple computer opponent. It presses buttons like a player and has its own repeatable dice.</summary>
    public sealed class AiController
    {
        readonly int _think, _block, _attack;
        uint _dice;
        int _wait;
        Buttons _plan;

        public AiController(AiLevel level, uint seed)
        {
            _dice = seed == 0 ? 1u : seed;
            _think = level == AiLevel.Easy ? 24 : level == AiLevel.Normal ? 14 : 7;   // steps between decisions
            _block = level == AiLevel.Easy ? 15 : level == AiLevel.Normal ? 45 : 75;  // % chance to block an attack it sees
            _attack = level == AiLevel.Easy ? 40 : level == AiLevel.Normal ? 65 : 85; // % chance to attack when close enough
        }

        int Roll(int sides) { _dice ^= _dice << 13; _dice ^= _dice >> 17; _dice ^= _dice << 5; return (int)(_dice % (uint)sides); }

        public InputFrame Next(MatchSim sim, int me)
        {
            if (sim.Phase != MatchPhase.Fighting) return Buttons.None;
            // Let go of attack buttons (and Up while blocking, a dodge) after one step, so the next press counts as a new one.
            if (_wait-- > 0) { var hold = _plan; Release(); return hold; }

            _wait = _think + Roll(6);
            var self = sim.Fighters[me]; var foe = sim.Fighters[1 - me];
            int gap = Math.Abs(foe.X - self.X);
            Buttons toward = foe.X > self.X ? Buttons.Right : Buttons.Left, away = toward == Buttons.Right ? Buttons.Left : Buttons.Right;

            if (foe.Attacking && gap < 2200 && Roll(100) < _block)
            {
                int r = Roll(100);
                if (foe.CurrentMove.Kind == MoveKind.Strike && r < 12 && self.Ready(MoveSlot.Parry)) _plan = Buttons.Block | Buttons.Heavy;
                else if (r < 22 && self.Ready(MoveSlot.Dodge)) _plan = Buttons.Block | Buttons.Up;
                else _plan = Buttons.Block | (foe.CurrentMove.Level == HitLevel.Low ? Buttons.Down : Buttons.None);
            }
            else if (gap < 1300 && Roll(100) < _attack)
            {
                int r = Roll(100);
                bool guarding = foe.Action == FighterAction.Block || foe.Action == FighterAction.Blockstun;
                if (self.Ready(MoveSlot.Special) && r < 35) _plan = Buttons.Special;
                else if (self.Ready(MoveSlot.Super2) && r < 45) _plan = Buttons.Block | Buttons.Special;
                else if (self.Ready(MoveSlot.Grab) && Roll(100) < (guarding ? 60 : 10)) _plan = Buttons.Block | Buttons.Light;
                else if (self.Ready(MoveSlot.SkillDown) && r < 20) _plan = Buttons.Down | Buttons.Special;
                else _plan = r < 45 ? Buttons.Light : r < 58 ? toward | Buttons.Light : r < 72 ? Buttons.Down | Buttons.Light : r < 84 ? Buttons.Heavy : r < 92 ? toward | Buttons.Heavy : Buttons.Down | Buttons.Heavy;
            }
            else if (gap > 1500 && gap < 2600 && self.Ready(MoveSlot.SkillForward) && Roll(100) < _attack / 2) _plan = toward | Buttons.Special;
            else if (gap > 2300 && self.Ready(MoveSlot.SkillBack) && Roll(100) < _attack / 3) _plan = away | Buttons.Special;
            else if (gap < 1300) _plan = Roll(3) == 0 ? away : Buttons.None;
            else _plan = Roll(100) < 12 ? toward | Buttons.Up : toward;

            var now = _plan; Release();
            return now;
        }

        void Release()
        {
            if ((_plan & Buttons.Block) != 0) _plan &= ~Buttons.Up;
            _plan &= ~(Buttons.Light | Buttons.Heavy | Buttons.Special);
        }
    }
}
