namespace Revolusyon.Core
{
    /// <summary>Starting numbers for each fighter. The project builder copies them into the fighter's data file once; tune them there.</summary>
    public static class FighterPresets
    {
        public static FighterStats SugaRoll()
        {
            var s = new FighterStats { Id = "suga-roll", DisplayName = "SUGA-ROLL" };
            s.Light.Name = "Jab"; s.Heavy.Name = "Slipper Kick"; s.CrouchLight.Name = "Low Slide"; s.Air.Name = "Falling Phone"; s.Special.Name = "All In";
            return s;
        }

        /// <summary>
        /// Hits harder and reaches farther than SUGA-ROLL, but starts slower, walks slower and jumps lower.
        /// Damage is his design sheet's number times ten.
        /// </summary>
        public static FighterStats BoyBakal() => new FighterStats
        {
            Id = "boy-bakal", DisplayName = "BOY BAKAL",
            WalkForward = 43, WalkBack = 32, JumpSpeed = 125, JumpDrift = 48, Width = 760, StandHeight = 1750, CrouchHeight = 1250,
            Light = new MoveData { Name = "Pipe Jab", Startup = 8, Active = 3, Recovery = 13, Damage = 60, ChipDamage = 6, Hitstun = 18, Blockstun = 12, HitStop = 6, Knockback = 55, BoxWidth = 950, BoxBottom = 1050, BoxHeight = 350 },
            Heavy = new MoveData { Name = "Pile Driver", Startup = 26, Active = 5, Recovery = 30, Damage = 220, ChipDamage = 25, Hitstun = 32, Blockstun = 20, HitStop = 13, Knockback = 110, Lunge = 10, MeterGain = 18, BoxWidth = 1050, BoxBottom = 0, BoxHeight = 1700 },
            CrouchLight = new MoveData { Name = "Groundbreaker", Level = HitLevel.Low, Startup = 18, Active = 6, Recovery = 26, Damage = 120, ChipDamage = 12, Hitstun = 34, Blockstun = 16, HitStop = 9, Knockback = 80, MeterGain = 12, BoxForward = 350, BoxWidth = 1500, BoxBottom = 0, BoxHeight = 300 },
            Air = new MoveData { Name = "Falling Pile Driver", Level = HitLevel.Overhead, Startup = 10, Active = 8, Recovery = 14, Damage = 110, ChipDamage = 11, Hitstun = 22, HitStop = 8, Knockback = 60, BoxForward = 150, BoxWidth = 1000, BoxBottom = 0, BoxHeight = 1000 },
            Special = new MoveData { Name = "Demolition Day", Startup = 40, Active = 10, Recovery = 44, Damage = 400, ChipDamage = 60, Hitstun = 44, Blockstun = 26, HitStop = 18, Knockback = 150, Lunge = 12, MeterCost = 100, MeterGain = 0, BoxForward = 200, BoxWidth = 2200, BoxBottom = 0, BoxHeight = 1700 }
        };
    }
}
