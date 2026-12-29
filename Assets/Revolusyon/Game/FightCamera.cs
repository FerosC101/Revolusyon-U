using UnityEngine;

namespace Revolusyon.Game
{
    /// <summary>Side-on camera that keeps both fighters in view and shakes a little on hits.</summary>
    public sealed class FightCamera : MonoBehaviour
    {
        [SerializeField] float _nearest = 5.6f, _farthest = 12f, _height = 1.15f, _edge = 3.4f;
        Vector3 _at; float _shake; bool _placed;

        public void Shake(float amount) { _shake = Mathf.Max(_shake, amount); }

        public void Follow(Vector3 a, Vector3 b, float dt)
        {
            // Step back and up for a jump, so nobody leaves the top of the picture.
            float gap = Mathf.Abs(a.x - b.x), up = Mathf.Max(a.y, b.y), distance = Mathf.Clamp(gap * 1.15f + 2.6f, _nearest, _farthest) + up * .5f;
            var want = new Vector3(Mathf.Clamp((a.x + b.x) / 2f, -_edge, _edge), _height + up * .42f + (distance - _nearest) * .06f, -distance);
            _at = _placed ? Vector3.Lerp(_at, want, 1f - Mathf.Exp(-9f * dt)) : want; _placed = true;
            _shake = Mathf.MoveTowards(_shake, 0f, dt * .5f);
            transform.position = _at + (Vector3)(Random.insideUnitCircle * _shake);
            transform.rotation = Quaternion.Euler(2f, 0f, 0f);
        }
    }
}
