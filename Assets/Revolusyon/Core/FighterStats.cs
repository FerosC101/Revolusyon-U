using System;
using System.Collections.Generic;

namespace Revolusyon.Core
{
    /// <summary>How an attack must be blocked: Low crouching, Overhead standing, Mid either way.</summary>
    public enum HitLevel { Mid, Low, Overhead }

    /// <summary>The first five every fighter has. The rest are optional and live in FighterStats.More.</summary>
    public enum MoveSlot { Light, Heavy, CrouchLight, Air, Special, ForwardLight, ForwardHeavy, CrouchHeavy, Grab, Parry, Dodge, SkillForward, SkillBack, SkillDown, Super2, Dash, BackDash }

    /// <summary>
    /// Strike can be blocked. Grab ignores block but misses anyone in the air or already reeling. Parry turns a strike back on its owner. Dodge cannot be hit for a while.
    /// Boost helps the fighter who finishes it, and is lost when interrupted. Dash only moves.
    /// </summary>
    public enum MoveKind { Strike, Grab, Parry, Dodge, Boost, Dash }

    /// <summary>One attack. Times are steps (60 = 1 second), distances are millimetres.</summary>
    [Serializable]
    public class MoveData
    {
        public string Name = "Move";
        /// <summary>The animation this move plays. Empty for the basic five, which the project builder matches by itself.</summary>
        public string Clip = "";
        public MoveKind Kind = MoveKind.Strike;
        public HitLevel Level = HitLevel.Mid;
        public int Startup = 5, Active = 3, Recovery = 10;
        public int Damage = 50, ChipDamage = 5;
        public int Hitstun = 16, Blockstun = 10, HitStop = 5;
        public int Knockback = 45;
        public int Lunge = 0;
        public int MeterCost = 0, MeterGain = 8;
        public int BoxForward = 300, BoxWidth = 700, BoxBottom = 1000, BoxHeight = 400;
        /// <summary>How far the hit box flies each active step, for things that are thrown.</summary>
        public int BoxTravel = 0;
        /// <summary>Steps before this move can be used again.</summary>
        public int Cooldown = 0;
        /// <summary>Nothing can hit the fighter for SafeSteps steps, starting at step SafeFrom of the move.</summary>
        public int SafeFrom = 0, SafeSteps = 0;
        /// <summary>What a finished Boost gives: meter, health, extra damage for a while, and a shield that swallows one strike.</summary>
        public int SelfMeter = 0, SelfHeal = 0, PowerSteps = 0, PowerPercent = 0, ShieldSteps = 0;
        /// <summary>What the opponent loses, on a hit or when a Boost is finished: meter, and steps during which every skill of theirs stays locked.</summary>
        public int MeterSteal = 0, LockFoe = 0;
        /// <summary>Where in its clip the attack starts and stops hitting, in percent.</summary>
        public int StrikeFrom = 40, StrikeTo = 60;

        public int Total => Startup + Active + Recovery;
        public bool IsActive(int step) => step >= Startup && step < Startup + Active;
        public bool IsSafe(int step) => step >= SafeFrom && step < SafeFrom + SafeSteps;
        public bool CanHit => Kind == MoveKind.Strike || Kind == MoveKind.Grab;
    }

    [Serializable]
    public class SlotMove
    {
        public MoveSlot Slot; public MoveData Move;
        public SlotMove() { }
        public SlotMove(MoveSlot slot, MoveData move) { Slot = slot; Move = move; }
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

        /// <summary>Named moves beyond the basic five.</summary>
        public SlotMove[] More = new SlotMove[0];

        /// <summary>Null when this fighter has no such move.</summary>
        public MoveData Move(MoveSlot slot)
        {
            switch (slot)
            {
                case MoveSlot.Light: return Light;
                case MoveSlot.Heavy: return Heavy;
                case MoveSlot.CrouchLight: return CrouchLight;
                case MoveSlot.Air: return Air;
                case MoveSlot.Special: return Special;
            }
            if (More != null) foreach (var m in More) if (m.Slot == slot) return m.Move;
            return null;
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
                if (m == null) { if (s <= MoveSlot.Special) p.Add(s + " move is missing."); continue; }
                if (m.Startup < 1 || m.Active < 1 || m.Recovery < 1) p.Add(s + ": Startup, Active and Recovery must be at least 1.");
                if (m.Damage < 0 || m.ChipDamage < 0) p.Add(s + ": damage cannot be negative.");
                if (m.StrikeFrom <= 0 || m.StrikeTo <= m.StrikeFrom || m.StrikeTo >= 100) p.Add(s + ": StrikeFrom and StrikeTo must be in order, between 0 and 100.");
                if (m.Cooldown < 0 || m.BoxTravel < 0) p.Add(s + ": Cooldown and BoxTravel cannot be negative.");
                if (m.BoxWidth <= 0 || m.BoxHeight <= 0) p.Add(s + ": hit box needs a size.");
                if (m.MeterCost < 0 || m.MeterCost > FighterState.MaxMeter) p.Add(s + ": MeterCost must be 0 to " + FighterState.MaxMeter + ".");
            }
            return p;
        }
    }
}
