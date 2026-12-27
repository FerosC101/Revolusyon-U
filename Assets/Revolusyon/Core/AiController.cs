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
            // Let go of attack buttons after one step, so the next press counts as a new one.
            if (_wait-- > 0) { var hold = _plan; _plan &= ~(Buttons.Light | Buttons.Heavy | Buttons.Special); return hold; }

            _wait = _think + Roll(6);
            var self = sim.Fighters[me]; var foe = sim.Fighters[1 - me];
            int gap = Math.Abs(foe.X - self.X);
            Buttons toward = foe.X > self.X ? Buttons.Right : Buttons.Left, away = toward == Buttons.Right ? Buttons.Left : Buttons.Right;

            if (foe.Attacking && gap < 2200 && Roll(100) < _block)
                _plan = Buttons.Block | (foe.CurrentMove.Level == HitLevel.Low ? Buttons.Down : Buttons.None);
            else if (gap < 1300 && Roll(100) < _attack)
            {
                int r = Roll(100);
                _plan = self.Meter >= self.Stats.Special.MeterCost && r < 35 ? Buttons.Special : r < 60 ? Buttons.Light : r < 80 ? Buttons.Down | Buttons.Light : Buttons.Heavy;
            }
            else if (gap < 1300) _plan = Roll(3) == 0 ? away : Buttons.None;
            else _plan = Roll(100) < 12 ? toward | Buttons.Up : toward;

            var now = _plan; _plan &= ~(Buttons.Light | Buttons.Heavy | Buttons.Special);
            return now;
        }
    }
}
