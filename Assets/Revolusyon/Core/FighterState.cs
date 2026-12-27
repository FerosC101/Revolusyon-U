namespace Revolusyon.Core
{
    public enum FighterAction { Idle, WalkForward, WalkBack, Crouch, Jump, Block, Attack, Hitstun, Blockstun, KnockedOut, Victory }

    /// <summary>One fighter during a match. Only MatchSim changes it; everything else reads it.</summary>
    public sealed class FighterState
    {
        public const int MaxMeter = 100;

        public readonly FighterStats Stats;
        public int X { get; internal set; }
        public int Y { get; internal set; }
        public int VelocityX { get; internal set; }
        public int VelocityY { get; internal set; }
        public int Facing { get; internal set; }
        public int Health { get; internal set; }
        public int Meter { get; internal set; }
        public int RoundsWon { get; internal set; }
        public FighterAction Action { get; internal set; }
        public MoveSlot MoveSlot { get; internal set; }
        /// <summary>Steps spent in the current action.</summary>
        public int ActionStep { get; internal set; }
        /// <summary>Length of the current stun.</summary>
        public int StunLength { get; internal set; }
        public bool Crouching { get; internal set; }

        internal bool HasHit, AirAttackUsed;
        internal Buttons Previous, Buffered;
        internal int BufferLeft;

        public FighterState(FighterStats stats) { Stats = stats; }

        public bool Airborne => Y > 0 || VelocityY > 0;
        public bool Attacking => Action == FighterAction.Attack;
        public MoveData CurrentMove => Attacking ? Stats.Move(MoveSlot) : null;
        public int BodyHeight => Crouching && !Airborne ? Stats.CrouchHeight : Stats.StandHeight;
        public bool CanAct => Action <= FighterAction.Block;

        internal void Set(FighterAction a)
        {
            if (Action == a) return;
            Action = a; ActionStep = 0;
        }

        internal void Restart(FighterAction a) { Action = a; ActionStep = 0; }

        internal void ResetForRound(int x, int facing)
        {
            X = x; Y = 0; VelocityX = VelocityY = 0; Facing = facing; Health = Stats.MaxHealth;
            Restart(FighterAction.Idle); Crouching = HasHit = AirAttackUsed = false; Buffered = Buttons.None; BufferLeft = 0; StunLength = 0;
        }
    }
}
