using Revolusyon.Core;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace Revolusyon.Game
{
    /// <summary>
    /// Reads one player's keyboard half and gamepad. The first gamepad belongs to player 1, the second to player 2.
    /// Quick taps are kept until a fight step has used them, whatever the frame rate.
    /// </summary>
    public sealed class PlayerInput
    {
        readonly int _player;
        Buttons _held, _tapped;

        public PlayerInput(int player) { _player = player; }

        /// <summary>Call once per drawn frame.</summary>
        public void Sample()
        {
            _held = Buttons.None;
            var k = Keyboard.current;
            if (k != null)
            {
                if (_player == 0)
                {
                    Read(k.aKey, Buttons.Left); Read(k.dKey, Buttons.Right); Read(k.wKey, Buttons.Up); Read(k.sKey, Buttons.Down);
                    Read(k.fKey, Buttons.Light); Read(k.gKey, Buttons.Heavy); Read(k.hKey, Buttons.Special); Read(k.leftShiftKey, Buttons.Block);
                }
                else
                {
                    Read(k.leftArrowKey, Buttons.Left); Read(k.rightArrowKey, Buttons.Right); Read(k.upArrowKey, Buttons.Up); Read(k.downArrowKey, Buttons.Down);
                    Read(k.kKey, Buttons.Light); Read(k.lKey, Buttons.Heavy); Read(k.semicolonKey, Buttons.Special); Read(k.rightShiftKey, Buttons.Block);
                }
            }
            if (Gamepad.all.Count <= _player) return;
            var g = Gamepad.all[_player];
            Read(g.dpad.left, Buttons.Left); Read(g.dpad.right, Buttons.Right); Read(g.dpad.up, Buttons.Up); Read(g.dpad.down, Buttons.Down);
            var stick = g.leftStick.ReadValue();
            if (stick.x < -.5f) _held |= Buttons.Left;
            if (stick.x > .5f) _held |= Buttons.Right;
            if (stick.y > .6f) _held |= Buttons.Up;
            if (stick.y < -.5f) _held |= Buttons.Down;
            Read(g.buttonWest, Buttons.Light); Read(g.buttonNorth, Buttons.Heavy); Read(g.buttonEast, Buttons.Special);
            Read(g.rightShoulder, Buttons.Block); Read(g.buttonSouth, Buttons.Up);
        }

        void Read(ButtonControl c, Buttons b)
        {
            if (c.isPressed) _held |= b;
            if (c.wasPressedThisFrame) _tapped |= b;
        }

        /// <summary>Buttons for the next fight step.</summary>
        public InputFrame Take() { var b = _held | _tapped; _tapped = Buttons.None; return b; }

        public static bool PausePressed()
        {
            if (Keyboard.current != null && Keyboard.current.escapeKey.wasPressedThisFrame) return true;
            foreach (var g in Gamepad.all) if (g.startButton.wasPressedThisFrame) return true;
            return false;
        }
    }
}
