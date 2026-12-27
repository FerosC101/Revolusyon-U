namespace Revolusyon.Core
{
    /// <summary>Turns uneven frame times into fixed 1/60 second steps.</summary>
    public sealed class StepClock
    {
        public const int MaxCatchUp = 5;
        const float Length = 1f / MatchSim.StepsPerSecond;
        float _time;

        /// <summary>How far we are into the next step, 0 to 1, for smooth drawing.</summary>
        public float Fraction => _time / Length;

        public int Advance(float seconds)
        {
            _time += seconds;
            int n = (int)(_time / Length);
            if (n > MaxCatchUp) { _time = 0f; return MaxCatchUp; } // after a long freeze, carry on instead of racing
            _time -= n * Length;
            return n;
        }
    }
}
