namespace Revolusyon.Core
{
    /// <summary>
    /// Stretches an attack clip over a move's data. Most attack clips strike between 40% and 60% of their length;
    /// a move says so itself (StrikeFrom, StrikeTo) when its clip is different.
    /// </summary>
    public static class AttackTiming
    {
        public const float StrikeStart = 0.4f, StrikeEnd = 0.6f;

        /// <summary>Place in the clip, 0 to 1, for a step (fractions allowed) of the move.</summary>
        public static float ClipTime(MoveData m, float step)
        {
            float from = m.StrikeFrom / 100f, to = m.StrikeTo / 100f;
            if (step <= 0) return 0f;
            if (step < m.Startup) return from * step / m.Startup;
            step -= m.Startup;
            if (step < m.Active) return from + (to - from) * step / m.Active;
            step -= m.Active;
            return step >= m.Recovery ? 1f : to + (1f - to) * step / m.Recovery;
        }
    }
}
