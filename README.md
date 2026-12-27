# Revolusyon

A one-on-one fighting game made with Unity. The first fighter is SUGA-ROLL.

> **Status:** first version, not yet opened in Unity. The fight rules are tested; the scenes, controls and visuals are not.

## Open it

1. Install [Git LFS](https://git-lfs.com) before cloning. The models and textures need it.
2. In Unity Hub, install Unity **6000.3 (Unity 6.3 LTS)** and add this folder as a project.
3. The first time it opens, the project builds its own scenes, materials and fighter prefab. If the Console asks for a restart to switch input systems, restart Unity once.
4. Open `Assets/Revolusyon/Scenes/MainMenu.unity` and press Play.

## Controls

| | Player 1 | Player 2 | Gamepad |
|---|---|---|---|
| Move, jump, crouch | A D, W, S | Arrow keys | Left stick or d-pad (A / Cross also jumps) |
| Light | F | K | X / Square |
| Heavy | G | L | Y / Triangle |
| Special (needs half a meter) | H | ; | B / Circle |
| Block | Left Shift | Right Shift | Right bumper |
| Pause | Esc | Esc | Start |

Block low attacks crouching and jump attacks standing. The first gamepad is player 1, the second is player 2.

## How it fits together

| Folder in `Assets/Revolusyon` | What it does |
|---|---|
| `Core` | The rules of the fight, in plain C# with no Unity code. Runs in fixed steps, 60 a second, whole numbers only. |
| `Game` | Reads input, steps the rules, draws fighters, camera, health bars and menus. |
| `Data` | Fighters and the roster. |
| `Art` | Models, textures, materials. |
| `Editor` | Import settings, and **Revolusyon > Rebuild Scenes and Materials**. |

Sound and effects can listen to `FightRunner.Happened`.

## Add a fighter

1. Put the FBX in `Art/<Name>/`. It needs clips named like SUGA-ROLL's: Idle, WalkForward, WalkBack, Crouch, Jump, Block, BlockCrouch, Light, Heavy, CrouchLight, Air, Special, Hit, KnockedOut, Victory. Attack clips strike between 40% and 60% of their length; the game stretches them to fit each move's numbers.
2. Copy SUGA-ROLL's prefab and Animator Controller, then swap in the new model and clips.
3. **Create > Revolusyon > Fighter**, set the numbers and the prefab, and add it to `Data/Roster`. No new code.

Times are in steps (60 = 1 second) and distances in millimetres.

## Tests

In Unity: **Window > General > Test Runner**. The fight rules can also be tested without Unity, using the .NET SDK:

```bash
dotnet run --project Tools/CoreTests
```

SUGA-ROLL's animations are placeholders made by `Tools/Blender/export_sugaroll.py`.
