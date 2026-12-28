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

        /// <summary>
        /// Quick feet and a very quick fan slap that does little damage; the washboard is slow and heavy.
        /// Damage is her design sheet's number times ten.
        /// </summary>
        public static FighterStats Marites() => new FighterStats
        {
            Id = "marites", DisplayName = "MARITES",
            WalkForward = 52, WalkBack = 40, JumpSpeed = 145, JumpDrift = 58, Width = 680, StandHeight = 1650, CrouchHeight = 1200,
            Light = new MoveData { Name = "Fan Slap", Startup = 4, Active = 3, Recovery = 9, Damage = 40, ChipDamage = 4, Hitstun = 15, Blockstun = 10, HitStop = 4, Knockback = 40, BoxWidth = 720, BoxBottom = 1050, BoxHeight = 400 },
            Heavy = new MoveData { Name = "Washboard Slam", Startup = 20, Active = 4, Recovery = 25, Damage = 170, ChipDamage = 18, Hitstun = 28, Blockstun = 18, HitStop = 11, Knockback = 95, Lunge = 9, MeterGain = 15, BoxWidth = 850, BoxBottom = 0, BoxHeight = 1700 },
            CrouchLight = new MoveData { Name = "Soap Spill", Level = HitLevel.Low, Startup = 9, Active = 5, Recovery = 18, Damage = 50, ChipDamage = 5, Hitstun = 20, Blockstun = 12, HitStop = 5, Knockback = 50, BoxWidth = 1000, BoxBottom = 0, BoxHeight = 300 },
            Air = new MoveData { Name = "Falling Washboard", Level = HitLevel.Overhead, Startup = 8, Active = 7, Recovery = 12, Damage = 90, ChipDamage = 9, Hitstun = 20, HitStop = 7, Knockback = 50, BoxForward = 150, BoxWidth = 850, BoxBottom = 0, BoxHeight = 1000 },
            Special = new MoveData { Name = "Laundry Day", Startup = 18, Active = 12, Recovery = 36, Damage = 380, ChipDamage = 50, Hitstun = 40, Blockstun = 22, HitStop = 14, Knockback = 130, Lunge = 34, MeterCost = 100, MeterGain = 0, BoxWidth = 850, BoxBottom = 0, BoxHeight = 1700 }
        };

        /// <summary>
        /// Rides a bike, so she is wide and moves fast but jumps low. The robot arm hits hard and starts slowly.
        /// Damage is her design sheet's number times ten.
        /// </summary>
        public static FighterStats LolaVolta() => new FighterStats
        {
            Id = "lola-volta", DisplayName = "LOLA VOLTA",
            WalkForward = 58, WalkBack = 34, JumpSpeed = 120, JumpDrift = 62, Width = 1200, StandHeight = 1700, CrouchHeight = 1350,
            Light = new MoveData { Name = "Bumper Tap", Startup = 6, Active = 4, Recovery = 12, Damage = 50, ChipDamage = 5, Hitstun = 17, Blockstun = 11, HitStop = 5, Knockback = 60, Lunge = 10, BoxForward = 400, BoxWidth = 750, BoxBottom = 200, BoxHeight = 700 },
            Heavy = new MoveData { Name = "Robo Slam", Startup = 24, Active = 5, Recovery = 28, Damage = 190, ChipDamage = 20, Hitstun = 30, Blockstun = 19, HitStop = 12, Knockback = 100, Lunge = 6, MeterGain = 16, BoxForward = 400, BoxWidth = 950, BoxBottom = 0, BoxHeight = 1700 },
            CrouchLight = new MoveData { Name = "Tail Swing", Level = HitLevel.Low, Startup = 13, Active = 6, Recovery = 21, Damage = 90, ChipDamage = 9, Hitstun = 24, Blockstun = 14, HitStop = 7, Knockback = 80, BoxForward = 200, BoxWidth = 1150, BoxBottom = 0, BoxHeight = 500 },
            Air = new MoveData { Name = "Falling Bike", Level = HitLevel.Overhead, Startup = 9, Active = 8, Recovery = 14, Damage = 100, ChipDamage = 10, Hitstun = 21, HitStop = 8, Knockback = 60, BoxForward = 0, BoxWidth = 1050, BoxBottom = 0, BoxHeight = 900 },
            Special = new MoveData { Name = "High Voltage Wheel", Startup = 36, Active = 14, Recovery = 40, Damage = 360, ChipDamage = 55, Hitstun = 42, Blockstun = 24, HitStop = 16, Knockback = 140, MeterCost = 100, MeterGain = 0, BoxForward = 400, BoxWidth = 2900, BoxBottom = 0, BoxHeight = 800 }
        };
    }
}
