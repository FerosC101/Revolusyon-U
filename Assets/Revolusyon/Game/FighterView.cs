using System.Collections;
using Revolusyon.Core;
using UnityEngine;

namespace Revolusyon.Game
{
    /// <summary>
    /// Draws one fighter. The simulation picks the pose for every step, so what you see always matches what can hit.
    /// </summary>
    public sealed class FighterView : MonoBehaviour
    {
        const float BlendTime = .07f;

        [SerializeField] Animator _animator;
        [SerializeField, Tooltip("Metres one walk cycle covers, so the feet grip the ground.")] float _stride = .95f;
        [SerializeField, Tooltip("Face shape shown while attacking.")] string _attackFace = "Grin_Confident";
        [SerializeField, Tooltip("Animator states shown one after another when this fighter is picked.")] string[] _entrance = new string[0];
        FighterState _state;
        Transform[] _bones; Quaternion[] _from; Vector3[] _fromPos;
        SkinnedMeshRenderer[] _faces;
        string _clip, _expression; float _blend = 1f, _clock, _drawnX, _drawnY, _lastX, _lastY, _targetX, _targetY;

        public Animator Animator { get => _animator; set => _animator = value; }
        public float Stride { get => _stride; set => _stride = value; }
        public string AttackFace { get => _attackFace; set => _attackFace = value; }

        public string[] Entrance { get => _entrance; set => _entrance = value; }

        /// <summary>Plays the entrance, then the idle. For screens without a fight. Returns how many seconds the entrance takes.</summary>
        public float Enter()
        {
            var lengths = new float[_entrance.Length]; float total = 0f;
            for (int i = 0; i < lengths.Length; i++)
            {
                foreach (var c in _animator.runtimeAnimatorController.animationClips) if (c.name == _entrance[i]) lengths[i] = c.length;
                total += lengths[i];
            }
            if (total > 0f) StartCoroutine(PlayEntrance(lengths));
            return total;
        }

        IEnumerator PlayEntrance(float[] lengths)
        {
            for (int i = 0; i < lengths.Length; i++) { _animator.Play(_entrance[i], 0, 0f); yield return new WaitForSeconds(lengths[i]); }
            _animator.Play("Idle", 0, 0f);
        }

        public void Bind(FighterState state)
        {
            _state = state; _animator.speed = 0f;
            _bones = _animator.GetComponentsInChildren<Transform>(); _from = new Quaternion[_bones.Length]; _fromPos = new Vector3[_bones.Length];
            _faces = System.Array.FindAll(GetComponentsInChildren<SkinnedMeshRenderer>(), r => r.sharedMesh != null && r.sharedMesh.blendShapeCount > 0);
            Snap();
        }

        /// <summary>Jump straight to the current position, for the start of a round.</summary>
        public void Snap() { _lastX = _targetX = _state.X / 1000f; _lastY = _targetY = _state.Y / 1000f; }

        /// <summary>Call after every fight step.</summary>
        public void AfterStep() { _lastX = _targetX; _lastY = _targetY; _targetX = _state.X / 1000f; _targetY = _state.Y / 1000f; }

        /// <summary>Call once per drawn frame. Fraction is how far we are into the next step.</summary>
        public void Draw(float fraction)
        {
            _clock += Time.deltaTime;
            _drawnX = Mathf.Lerp(_lastX, _targetX, fraction); _drawnY = Mathf.Lerp(_lastY, _targetY, fraction);
            transform.position = new Vector3(_drawnX, _drawnY, 0f);
            // Mirrored rather than turned, so the chest faces the camera on both sides.
            transform.localScale = new Vector3(_state.Facing, 1f, 1f);

            float step = _state.ActionStep; string clip; float t;
            switch (_state.Action)
            {
                case FighterAction.WalkForward: clip = "WalkForward"; t = Loop(step, _stride * 1000f / _state.Stats.WalkForward); break;
                case FighterAction.WalkBack: clip = "WalkBack"; t = Loop(step, _stride * 1000f / _state.Stats.WalkBack); break;
                case FighterAction.Crouch: clip = "Crouch"; t = Loop(step, 80); break;
                case FighterAction.Jump: clip = "Jump"; t = JumpTime(); break;
                case FighterAction.Block: case FighterAction.Blockstun: clip = _state.Crouching ? "BlockCrouch" : "Block"; t = 0f; break;
                case FighterAction.Attack: clip = _state.MoveSlot.ToString(); t = AttackTiming.ClipTime(_state.CurrentMove, step); break;
                case FighterAction.Hitstun: clip = "Hit"; t = step / Mathf.Max(1, _state.StunLength); break;
                case FighterAction.KnockedOut: clip = "KnockedOut"; t = step / 36f; break;
                case FighterAction.Victory: clip = "Victory"; t = Loop(step, 70); break;
                default: clip = "Idle"; t = Loop(step, 72); break;
            }
            if (clip != _clip) { StartBlend(); _clip = clip; }
            _animator.Play(clip, 0, Mathf.Clamp(t, 0f, .999f));
            Face();
        }

        static float Loop(float step, float length) => step % length / length;

        float JumpTime() { float v = _state.Stats.JumpSpeed; return Mathf.InverseLerp(v, -v, _state.VelocityY); }

        void StartBlend()
        {
            if (_clip == null) return;
            _blend = 0f;
            for (int i = 0; i < _bones.Length; i++) { _from[i] = _bones[i].localRotation; _fromPos[i] = _bones[i].localPosition; }
        }

        void LateUpdate()
        {
            // The animator has just posed the bones; ease in from the last pose so changes do not pop.
            if (_state == null || _blend >= 1f) return;
            _blend = Mathf.Min(1f, _blend + Time.deltaTime / BlendTime);
            for (int i = 1; i < _bones.Length; i++) // 0 is the model itself
            {
                _bones[i].localRotation = Quaternion.Slerp(_from[i], _bones[i].localRotation, _blend);
                _bones[i].localPosition = Vector3.Lerp(_fromPos[i], _bones[i].localPosition, _blend);
            }
        }

        void Face()
        {
            string want = null;
            switch (_state.Action)
            {
                case FighterAction.Attack:
                    var kind = _state.CurrentMove.Kind;
                    if (_state.MoveSlot == MoveSlot.Special || _state.MoveSlot == MoveSlot.Super2) want = "Rage";
                    else if (kind == MoveKind.Dodge) want = "Shock";
                    else if (kind == MoveKind.Strike || kind == MoveKind.Grab) want = _attackFace;
                    break;
                case FighterAction.Hitstun: case FighterAction.KnockedOut: want = "Pain"; break;
                case FighterAction.Victory: want = "Grin_Confident"; break;
                default: if (_state.Health * 4 < _state.Stats.MaxHealth) want = "Grin_Desperate"; break;
            }
            bool blink = want == null && _clock % 3.4f < .11f;
            foreach (var f in _faces)
                for (int i = 0; i < f.sharedMesh.blendShapeCount; i++)
                {
                    string n = f.sharedMesh.GetBlendShapeName(i);
                    float to = want != null && n.EndsWith(want) || blink && n.EndsWith("Blink") ? 100f : 0f;
                    f.SetBlendShapeWeight(i, Mathf.MoveTowards(f.GetBlendShapeWeight(i), to, Time.deltaTime * 1400f));
                }
        }
    }
}
