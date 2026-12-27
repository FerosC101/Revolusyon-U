using System;
using System.Collections.Generic;

namespace Revolusyon.Core
{
    /// <summary>How an attack must be blocked: Low crouching, Overhead standing, Mid either way.</summary>
    public enum HitLevel { Mid, Low, Overhead }

    public enum MoveSlot { Light, Heavy, CrouchLight, Air, Special }

    /// <summary>One attack. Times are steps (60 = 1 second), distances are millimetres.</summary>
    [Serializable]
    public class MoveData
    {
        public string Name = "Move";
        public HitLevel Level = HitLevel.Mid;
        public int Startup = 5, Active = 3, Recovery = 10;
        public int Damage = 50, ChipDamage = 5;
        public int Hitstun = 16, Blockstun = 10, HitStop = 5;
        public int Knockback = 45;
        public int Lunge = 0;
        public int MeterCost = 0, MeterGain = 8;
        public int BoxForward = 300, BoxWidth = 700, BoxBottom = 1000, BoxHeight = 400;

        public int Total => Startup + Active + Recovery;
        public bool IsActive(int step) => step >= Startup && step < Startup + Active;
    }

    /// <summary>All the numbers that make one fighter different from another.</summary>
    [Serializable]
    public class FighterStats
    {
        public string Id = "fighter", DisplayName = "FIGHTER";
        public int MaxHealth = 1000;
        public int WalkForward = 48, WalkBack = 36;
        public int JumpSpeed = 150, JumpDrift = 55, Gravity = 7;
        public int Width = 700, StandHeight = 1700, CrouchHeight = 1150;
        public MoveData Light = new MoveData { Name = "Light" };
        public MoveData Heavy = new MoveData { Name = "Heavy", Startup = 12, Active = 4, Recovery = 20, Damage = 110, ChipDamage = 12, Hitstun = 24, Blockstun = 16, HitStop = 9, Knockback = 90, Lunge = 18, MeterGain = 14, BoxWidth = 900 };
        public MoveData CrouchLight = new MoveData { Name = "Crouch Light", Level = HitLevel.Low, Startup = 6, Damage = 40, BoxBottom = 0, BoxHeight = 450 };
        public MoveData Air = new MoveData { Name = "Air", Level = HitLevel.Overhead, Startup = 7, Active = 8, Recovery = 12, Damage = 80, Hitstun = 20, BoxForward = 150, BoxWidth = 750, BoxBottom = 0, BoxHeight = 900 };
        public MoveData Special = new MoveData { Name = "Special", Startup = 16, Active = 6, Recovery = 30, Damage = 220, ChipDamage = 40, Hitstun = 34, Blockstun = 20, HitStop = 14, Knockback = 140, Lunge = 45, MeterCost = 50, MeterGain = 0, BoxWidth = 1100, BoxBottom = 700, BoxHeight = 800 };

        public MoveData Move(MoveSlot slot)
        {
            switch (slot)
            {
                case MoveSlot.Light: return Light;
                case MoveSlot.Heavy: return Heavy;
                case MoveSlot.CrouchLight: return CrouchLight;
                case MoveSlot.Air: return Air;
                default: return Special;
            }
        }

        /// <summary>Plain-language problems with this data; empty when it is safe to fight with.</summary>
        public List<string> Problems()
        {
            var p = new List<string>();
            if (string.IsNullOrEmpty(Id)) p.Add("Id is empty.");
            if (MaxHealth <= 0) p.Add("MaxHealth must be above 0.");
            if (Gravity <= 0 || JumpSpeed <= 0) p.Add("JumpSpeed and Gravity must be above 0.");
            if (Width <= 0 || StandHeight <= 0 || CrouchHeight <= 0) p.Add("Body sizes must be above 0.");
            foreach (MoveSlot s in Enum.GetValues(typeof(MoveSlot)))
            {
                var m = Move(s);
                if (m == null) { p.Add(s + " move is missing."); continue; }
                if (m.Startup < 1 || m.Active < 1 || m.Recovery < 1) p.Add(s + ": Startup, Active and Recovery must be at least 1.");
                if (m.Damage < 0 || m.ChipDamage < 0) p.Add(s + ": damage cannot be negative.");
                if (m.BoxWidth <= 0 || m.BoxHeight <= 0) p.Add(s + ": hit box needs a size.");
                if (m.MeterCost < 0 || m.MeterCost > FighterState.MaxMeter) p.Add(s + ": MeterCost must be 0 to " + FighterState.MaxMeter + ".");
            }
            return p;
        }
    }
}
