using Revolusyon.Core;
using UnityEngine;

namespace Revolusyon.Game
{
    /// <summary>One playable fighter: its numbers and its model. Create more with Assets > Create > Revolusyon > Fighter.</summary>
    [CreateAssetMenu(menuName = "Revolusyon/Fighter", fileName = "NewFighter")]
    public sealed class FighterDefinition : ScriptableObject
    {
        public FighterStats Stats = new FighterStats();
        [Tooltip("Prefab with a FighterView on its root.")] public FighterView Prefab;
        public Color Accent = new Color(1f, .72f, .2f);

        void OnValidate()
        {
            foreach (var p in Stats.Problems()) Debug.LogWarning($"{name}: {p}", this);
        }
    }
}
