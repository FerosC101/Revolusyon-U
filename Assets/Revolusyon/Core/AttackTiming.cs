namespace Revolusyon.Core
{
    /// <summary>
    /// Stretches an attack clip over a move's data. Every attack clip is drawn the same way:
    /// the strike starts at 40% of the clip and ends at 60%.
    /// </summary>
    public static class AttackTiming
    {
        public const float StrikeStart = 0.4f, StrikeEnd = 0.6f;

        /// <summary>Place in the clip, 0 to 1, for a step (fractions allowed) of the move.</summary>
        public static float ClipTime(MoveData m, float step)
        {
            if (step <= 0) return 0f;
            if (step < m.Startup) return StrikeStart * step / m.Startup;
            step -= m.Startup;
            if (step < m.Active) return StrikeStart + (StrikeEnd - StrikeStart) * step / m.Active;
            step -= m.Active;
            return step >= m.Recovery ? 1f : StrikeEnd + (1f - StrikeEnd) * step / m.Recovery;
        }
    }
}
