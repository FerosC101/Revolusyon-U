using System;

namespace Revolusyon.Core
{
    [Flags]
    public enum Buttons
    {
        None = 0, Left = 1, Right = 2, Up = 4, Down = 8, Light = 16, Heavy = 32, Special = 64, Block = 128
    }

    /// <summary>Everything one player holds down during one step.</summary>
    public readonly struct InputFrame
    {
        public readonly Buttons Held;
        public InputFrame(Buttons held) { Held = held; }
        public bool Has(Buttons b) => (Held & b) != 0;

        /// <summary>-1 left, 1 right, 0 when neither or both are held.</summary>
        public int Horizontal => (Has(Buttons.Right) ? 1 : 0) - (Has(Buttons.Left) ? 1 : 0);

        public static implicit operator InputFrame(Buttons b) => new InputFrame(b);
    }
}
