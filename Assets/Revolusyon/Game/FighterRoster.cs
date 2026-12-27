using System.Collections.Generic;
using UnityEngine;

namespace Revolusyon.Game
{
    /// <summary>The fighters shown on the character select screen, in order.</summary>
    [CreateAssetMenu(menuName = "Revolusyon/Roster", fileName = "Roster")]
    public sealed class FighterRoster : ScriptableObject
    {
        public List<FighterDefinition> Fighters = new List<FighterDefinition>();
    }
}
