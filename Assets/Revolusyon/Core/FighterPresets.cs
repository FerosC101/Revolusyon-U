namespace Revolusyon.Core
{
    /// <summary>Starting numbers for each fighter. The project builder copies them into the fighter's data file once; tune them there.</summary>
    public static class FighterPresets
    {
        public static FighterStats SugaRoll()
        {
            var s = new FighterStats { Id = "suga-roll", DisplayName = "SUGA-ROLL" };
            s.Light.Name = "Jab"; s.Light.Recovery = 11; s.Light.Hitstun = 15;
            s.Heavy = new MoveData { Name = "Slipper Kick", Startup = 17, Active = 4, Recovery = 23, Damage = 140, ChipDamage = 14, Hitstun = 28, Blockstun = 16, HitStop = 9, Knockback = 90, Lunge = 12, MeterGain = 14, BoxWidth = 900 };
            s.CrouchLight.Name = "Low Slide"; s.CrouchLight.Startup = 7; s.CrouchLight.Recovery = 12;
            s.Air.Name = "Falling Phone";
            s.Special = new MoveData { Name = "All In", Startup = 20, Active = 6, Recovery = 32, Damage = 325, ChipDamage = 40, Hitstun = 40, Blockstun = 22, HitStop = 14, Knockback = 140, Lunge = 28, MeterCost = 100, MeterGain = 0, BoxWidth = 1100, BoxBottom = 700, BoxHeight = 800 };
            s.More = FighterMoves.SugaRoll();
            return s;
        }

        /// <summary>
        /// Hits harder and reaches farther than SUGA-ROLL, but starts slower, walks slower and jumps lower.
        /// Damage is his design sheet's number times ten.
        /// </summary>
        public static FighterStats BoyBakal() => new FighterStats
        {
            Id = "boy-bakal", DisplayName = "BOY BAKAL", More = FighterMoves.BoyBakal(),
            WalkForward = 43, WalkBack = 32, JumpSpeed = 125, JumpDrift = 48, Width = 760, StandHeight = 1750, CrouchHeight = 1250,
            Light = new MoveData { Name = "Pipe Jab", Startup = 8, Active = 3, Recovery = 13, Damage = 60, ChipDamage = 6, Hitstun = 18, Blockstun = 12, HitStop = 6, Knockback = 55, BoxWidth = 950, BoxBottom = 1050, BoxHeight = 350 },
            Heavy = new MoveData { Name = "Pile Driver", Startup = 25, Active = 5, Recovery = 28, Damage = 220, ChipDamage = 25, Hitstun = 34, Blockstun = 20, HitStop = 13, Knockback = 110, Lunge = 10, MeterGain = 18, BoxWidth = 1050, BoxBottom = 0, BoxHeight = 1700 },
            CrouchLight = new MoveData { Name = "Groundbreaker", Level = HitLevel.Low, Startup = 18, Active = 6, Recovery = 28, Damage = 120, ChipDamage = 12, Hitstun = 34, Blockstun = 16, HitStop = 9, Knockback = 80, MeterGain = 12, BoxForward = 350, BoxWidth = 1500, BoxBottom = 0, BoxHeight = 300 },
            Air = new MoveData { Name = "Falling Pile Driver", Level = HitLevel.Overhead, Startup = 10, Active = 8, Recovery = 14, Damage = 110, ChipDamage = 11, Hitstun = 22, HitStop = 8, Knockback = 60, BoxForward = 150, BoxWidth = 1000, BoxBottom = 0, BoxHeight = 1000 },
            Special = new MoveData { Name = "Demolition Day", Startup = 32, Active = 10, Recovery = 38, Damage = 400, ChipDamage = 60, Hitstun = 44, Blockstun = 26, HitStop = 18, Knockback = 150, Lunge = 12, MeterCost = 100, MeterGain = 0, BoxForward = 200, BoxWidth = 2200, BoxBottom = 0, BoxHeight = 1700 }
        };

        /// <summary>
        /// Quick feet and a very quick fan slap that does little damage; the washboard is slow and heavy.
        /// Damage is her design sheet's number times ten.
        /// </summary>
        public static FighterStats Marites() => new FighterStats
        {
            Id = "marites", DisplayName = "MARITES", More = FighterMoves.Marites(),
            WalkForward = 52, WalkBack = 40, JumpSpeed = 145, JumpDrift = 58, Width = 680, StandHeight = 1650, CrouchHeight = 1200,
            Light = new MoveData { Name = "Fan Slap", Startup = 4, Active = 3, Recovery = 9, Damage = 40, ChipDamage = 4, Hitstun = 15, Blockstun = 10, HitStop = 4, Knockback = 40, BoxWidth = 720, BoxBottom = 1050, BoxHeight = 400 },
            Heavy = new MoveData { Name = "Washboard Slam", Startup = 20, Active = 4, Recovery = 24, Damage = 170, ChipDamage = 18, Hitstun = 31, Blockstun = 18, HitStop = 11, Knockback = 95, Lunge = 9, MeterGain = 15, BoxWidth = 850, BoxBottom = 0, BoxHeight = 1700 },
            CrouchLight = new MoveData { Name = "Soap Spill", Level = HitLevel.Low, Startup = 9, Active = 5, Recovery = 18, Damage = 50, ChipDamage = 5, Hitstun = 20, Blockstun = 12, HitStop = 5, Knockback = 50, BoxWidth = 1000, BoxBottom = 0, BoxHeight = 300 },
            Air = new MoveData { Name = "Falling Washboard", Level = HitLevel.Overhead, Startup = 8, Active = 7, Recovery = 12, Damage = 90, ChipDamage = 9, Hitstun = 20, HitStop = 7, Knockback = 50, BoxForward = 150, BoxWidth = 850, BoxBottom = 0, BoxHeight = 1000 },
            Special = new MoveData { Name = "Laundry Day", Startup = 18, Active = 12, Recovery = 36, Damage = 365, ChipDamage = 45, Hitstun = 40, Blockstun = 22, HitStop = 14, Knockback = 130, Lunge = 34, MeterCost = 100, MeterGain = 0, BoxWidth = 850, BoxBottom = 0, BoxHeight = 1700 }
        };

        /// <summary>
        /// Fights as Mecha Lola, the robot her e-bike folds into: the tallest, widest and slowest fighter, with a long reach and a low jump.
        /// The bike itself only appears in her entrance. Damage is her design sheet's number times ten where the sheet has the move.
        /// </summary>
        public static FighterStats LolaVolta() => new FighterStats
        {
            Id = "lola-volta", DisplayName = "LOLA VOLTA", More = FighterMoves.LolaVolta(),
            WalkForward = 32, WalkBack = 24, JumpSpeed = 120, JumpDrift = 44, Width = 1200, StandHeight = 1800, CrouchHeight = 1700, // lower than she looks, so everyone can jump over her
            Light = new MoveData { Name = "Mecha Punch", Startup = 8, Active = 4, Recovery = 13, Damage = 75, ChipDamage = 7, Hitstun = 21, Blockstun = 13, HitStop = 7, Knockback = 70, BoxForward = 400, BoxWidth = 1250, BoxBottom = 1000, BoxHeight = 650 },
            Heavy = new MoveData { Name = "Mecha Slam", Startup = 21, Active = 5, Recovery = 26, Damage = 200, ChipDamage = 20, Hitstun = 33, Blockstun = 19, HitStop = 12, Knockback = 100, Lunge = 8, MeterGain = 16, BoxForward = 400, BoxWidth = 950, BoxBottom = 0, BoxHeight = 1700 },
            CrouchLight = new MoveData { Name = "Mecha Sweep", Level = HitLevel.Low, Startup = 13, Active = 6, Recovery = 20, Damage = 95, ChipDamage = 9, Hitstun = 25, Blockstun = 14, HitStop = 7, Knockback = 80, BoxForward = 400, BoxWidth = 1200, BoxBottom = 0, BoxHeight = 700 },
            Air = new MoveData { Name = "Mecha Drop", Level = HitLevel.Overhead, Startup = 9, Active = 8, Recovery = 14, Damage = 110, ChipDamage = 11, Hitstun = 21, HitStop = 8, Knockback = 60, BoxForward = 0, BoxWidth = 1000, BoxBottom = 0, BoxHeight = 1100 },
            Special = new MoveData { Name = "High Voltage Wheel", Startup = 30, Active = 14, Recovery = 36, Damage = 360, ChipDamage = 55, Hitstun = 42, Blockstun = 24, HitStop = 16, Knockback = 140, MeterCost = 100, MeterGain = 0, BoxForward = 400, BoxWidth = 2600, BoxBottom = 0, BoxHeight = 800 }
        };

        public static FighterStats Promptita() => new FighterStats
        {
            Id = "promptita", DisplayName = "PROMPTITA", More = FighterMoves.Promptita(),
            WalkForward = 44, WalkBack = 42, JumpSpeed = 148, JumpDrift = 50, Width = 680, StandHeight = 1650, CrouchHeight = 1450,
            Light = new MoveData { Name = "Phone Flash", Startup = 5, Active = 3, Recovery = 10, Damage = 40, ChipDamage = 4, Hitstun = 16, Blockstun = 10, HitStop = 4, Knockback = 45, BoxWidth = 760, BoxBottom = 1000, BoxHeight = 550 },
            Heavy = new MoveData { Name = "Heel Drop", Startup = 20, Active = 4, Recovery = 24, Damage = 170, ChipDamage = 18, Hitstun = 31, Blockstun = 18, HitStop = 11, Knockback = 90, Lunge = 8, MeterGain = 15, BoxWidth = 780, BoxBottom = 0, BoxHeight = 1700 },
            CrouchLight = new MoveData { Name = "Low Swipe", Level = HitLevel.Low, Startup = 6, Active = 4, Recovery = 12, Damage = 48, ChipDamage = 5, Hitstun = 18, Blockstun = 10, HitStop = 4, Knockback = 45, BoxWidth = 660, BoxBottom = 0, BoxHeight = 800 },
            Air = new MoveData { Name = "Falling Heel", Level = HitLevel.Overhead, Startup = 8, Active = 7, Recovery = 12, Damage = 80, ChipDamage = 8, Hitstun = 20, HitStop = 7, Knockback = 50, BoxForward = 150, BoxWidth = 740, BoxBottom = 0, BoxHeight = 900 },
            Special = new MoveData { Name = "Masterpiece", Startup = 36, Active = 12, Recovery = 38, Damage = 360, ChipDamage = 55, Hitstun = 42, Blockstun = 24, HitStop = 16, Knockback = 140, MeterCost = 100, MeterGain = 0, BoxWidth = 2300, BoxBottom = 0, BoxHeight = 1900 }
        };

        /// <summary>
        /// Heavy, slow and hard to miss: a lazy slap, a belly flop with his whole weight behind it, and a very wide karaoke note.
        /// Damage is his design sheet's number times ten where the sheet has the move.
        /// </summary>
        public static FighterStats TomasTagay() => new FighterStats
        {
            Id = "tomas-tagay", DisplayName = "TOMAS TAGAY", More = FighterMoves.TomasTagay(),
            WalkForward = 35, WalkBack = 28, JumpSpeed = 124, JumpDrift = 46, Width = 860, StandHeight = 1700, CrouchHeight = 1300,
            Light = new MoveData { Name = "Lazy Backhand", Startup = 6, Active = 3, Recovery = 11, Damage = 50, ChipDamage = 5, Hitstun = 17, Blockstun = 11, HitStop = 5, Knockback = 50, BoxWidth = 680, BoxBottom = 1050, BoxHeight = 450 },
            Heavy = new MoveData { Name = "Belly Flop", Startup = 25, Active = 5, Recovery = 28, Damage = 200, ChipDamage = 20, Hitstun = 36, Blockstun = 19, HitStop = 13, Knockback = 105, Lunge = 9, MeterGain = 16, BoxWidth = 850, BoxBottom = 0, BoxHeight = 1100 },
            CrouchLight = new MoveData { Name = "Clog Kick", Level = HitLevel.Low, Startup = 8, Active = 4, Recovery = 13, Damage = 50, ChipDamage = 5, Hitstun = 18, Blockstun = 11, HitStop = 5, Knockback = 50, BoxWidth = 620, BoxBottom = 0, BoxHeight = 500 },
            Air = new MoveData { Name = "Falling Belly", Level = HitLevel.Overhead, Startup = 9, Active = 8, Recovery = 14, Damage = 100, ChipDamage = 10, Hitstun = 21, HitStop = 8, Knockback = 55, BoxForward = 100, BoxWidth = 850, BoxBottom = 0, BoxHeight = 1000 },
            Special = new MoveData { Name = "Karaoke Night", Startup = 32, Active = 16, Recovery = 36, Damage = 340, ChipDamage = 50, Hitstun = 42, Blockstun = 24, HitStop = 14, Knockback = 140, MeterCost = 100, MeterGain = 0, BoxWidth = 2100, BoxBottom = 0, BoxHeight = 1900 }
        };

        /// <summary>
        /// Tall and athletic, with long reach from her bag: a quick elbow, a family size cake thrown down from overhead, and a whole warehouse rack.
        /// Damage is her design sheet's number times ten where the sheet has the move.
        /// </summary>
        public static FighterStats Hoardencia() => new FighterStats
        {
            Id = "hoardencia", DisplayName = "HOARDENCIA", More = FighterMoves.Hoardencia(),
            WalkForward = 46, WalkBack = 38, JumpSpeed = 155, JumpDrift = 56, Width = 700, StandHeight = 1700, CrouchHeight = 1150,
            Light = new MoveData { Name = "Elbow Out", Startup = 5, Active = 3, Recovery = 10, Damage = 50, ChipDamage = 5, Hitstun = 16, Blockstun = 11, HitStop = 5, Knockback = 48, BoxWidth = 550, BoxBottom = 1100, BoxHeight = 400 },
            Heavy = new MoveData { Name = "Family Size", Startup = 22, Active = 5, Recovery = 27, Damage = 180, ChipDamage = 18, Hitstun = 28, Blockstun = 18, HitStop = 12, Knockback = 100, Lunge = 6, MeterGain = 15, BoxWidth = 850, BoxBottom = 0, BoxHeight = 1700 },
            CrouchLight = new MoveData { Name = "Wet Floor", Level = HitLevel.Low, Startup = 8, Active = 4, Recovery = 14, Damage = 50, ChipDamage = 5, Hitstun = 18, Blockstun = 11, HitStop = 5, Knockback = 48, BoxWidth = 700, BoxBottom = 0, BoxHeight = 450 },
            Air = new MoveData { Name = "Falling Bag", Level = HitLevel.Overhead, Startup = 8, Active = 7, Recovery = 12, Damage = 80, ChipDamage = 8, Hitstun = 20, HitStop = 7, Knockback = 50, BoxForward = 150, BoxWidth = 750, BoxBottom = 0, BoxHeight = 950 },
            Special = new MoveData { Name = "Warehouse Avalanche", Startup = 34, Active = 14, Recovery = 38, Damage = 370, ChipDamage = 55, Hitstun = 42, Blockstun = 24, HitStop = 16, Knockback = 140, MeterCost = 100, MeterGain = 0, BoxWidth = 2200, BoxBottom = 0, BoxHeight = 1900 }
        };

        /// <summary>
        /// Slow and very wide, and nothing he owns is small: a jab with the ring, a waist-high rubber stamp, and one the size of a building.
        /// Damage is his design sheet's number times ten where the sheet has the move.
        /// </summary>
        public static FighterStats MayorCashiano() => new FighterStats
        {
            Id = "mayor-cashiano", DisplayName = "MAYOR CASHIANO BULSA", More = FighterMoves.MayorCashiano(),
            WalkForward = 34, WalkBack = 30, JumpSpeed = 125, JumpDrift = 44, Width = 900, StandHeight = 1700, CrouchHeight = 1300,
            Light = new MoveData { Name = "Ring Jab", Startup = 6, Active = 3, Recovery = 11, Damage = 50, ChipDamage = 5, Hitstun = 18, Blockstun = 11, HitStop = 5, Knockback = 50, BoxWidth = 720, BoxBottom = 1100, BoxHeight = 400 },
            Heavy = new MoveData { Name = "Rubber Stamp", Startup = 25, Active = 5, Recovery = 27, Damage = 200, ChipDamage = 20, Hitstun = 34, Blockstun = 19, HitStop = 13, Knockback = 100, Lunge = 9, MeterGain = 16, BoxWidth = 960, BoxBottom = 0, BoxHeight = 1700 },
            CrouchLight = new MoveData { Name = "Loafer Kick", Level = HitLevel.Low, Startup = 8, Active = 4, Recovery = 13, Damage = 55, ChipDamage = 5, Hitstun = 19, Blockstun = 11, HitStop = 5, Knockback = 50, BoxWidth = 680, BoxBottom = 0, BoxHeight = 450 },
            Air = new MoveData { Name = "Falling Mayor", Level = HitLevel.Overhead, Startup = 9, Active = 8, Recovery = 14, Damage = 100, ChipDamage = 10, Hitstun = 21, HitStop = 8, Knockback = 55, BoxForward = 100, BoxWidth = 850, BoxBottom = 0, BoxHeight = 1000 },
            Special = new MoveData { Name = "APPROVED!", Startup = 34, Active = 12, Recovery = 36, Damage = 400, ChipDamage = 60, Hitstun = 44, Blockstun = 24, HitStop = 18, Knockback = 140, MeterCost = 100, MeterGain = 0, BoxWidth = 2350, BoxBottom = 0, BoxHeight = 1900 }
        };
    }
}
