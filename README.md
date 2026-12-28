# Revolusyon

A one-on-one fighting game made with Unity. The fighters so far are SUGA-ROLL, BOY BAKAL, MARITES, LOLA VOLTA, PROMPTITA, TOMAS TAGAY, HOARDENCIA and MAYOR CASHIANO BULSA.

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

1. Put the FBX in `Art/<Name>/<Name>.fbx` and its paintings in `Art/<Name>/Textures/`. It needs clips for: Idle, WalkForward, WalkBack, Crouch, Jump, Block, BlockCrouch, Light, Heavy, CrouchLight, Air, Special, Hit, KnockedOut, Victory. Attack clips strike between 40% and 60% of their length; the game stretches them to fit each move's numbers.
2. Add starting numbers to `Core/FighterPresets.cs` and an entry to `Cast` in `Editor/ProjectBuilder.cs`. A clip with its own name, like BOY BAKAL's PipeJab, is matched to a slot there.
3. Run **Revolusyon > Rebuild Scenes and Materials**. The fighter gets a prefab, a data file in `Data` and a place on the roster. Tune the numbers in the data file.

Times are in steps (60 = 1 second) and distances in millimetres.

## Tests

In Unity: **Window > General > Test Runner**. The fight rules can also be tested without Unity, using the .NET SDK:

```bash
dotnet run --project Tools/CoreTests
```

## Animations

`export_sugaroll.py`, `export_boybakal.py`, `export_marites.py`, `export_lolavolta.py`, `export_promptita.py`, `export_tomas.py`, `export_hoardencia.py` and `export_cashiano.py` in `Tools/Blender` make the FBX files. The key poses of the last seven are in `boybakal_moves.py`, `marites_moves.py`, `lolavolta_moves.py`, `promptita_moves.py`, `tomas_moves.py`, `hoardencia_moves.py` and `cashiano_moves.py`.

BOY BAKAL has a clip for every move on his design sheet, but only these are playable so far: Pipe Jab (Light), Pile Driver (Heavy), Groundbreaker (crouch + Light), a falling Pile Driver (air) and Demolition Day (Special, needs a full meter). Block plays Pipe Guard. The others wait in his Animator for the rules they need: Heat, locks, sidesteps, throws, parry, roll, buffs and smoke.

MARITES also has a clip for every move on her sheet. Playable so far: Fan Slap (Light), Washboard Slam (Heavy), Soap Spill (crouch + Light), a falling washboard (air) and Laundry Day (Special, needs a full meter). Block plays Washboard Guard. The others wait in her Animator for their rules: Rumors, locks, sidesteps, throws, parry, dodge and the soap on the floor.

LOLA VOLTA fights as Mecha Lola, the robot her e-bike folds into. The bike only appears in character select: when she is picked she rides in, brakes and transforms, and the fight waits for that to finish. Playable so far: Mecha Punch (Light), Mecha Slam (Heavy), Mecha Sweep (crouch + Light), Mecha Drop (air) and High Voltage Wheel (Special, needs a full meter). Her clips on the bike are still in the FBX and her Animator but are not used in fights; the ones that share a name with a game state start with "Unused" there. Lightning, light beams and sparks are not made yet.

If you built the project before she became a robot, delete `Assets/Revolusyon/Data/LolaVolta.asset` and run **Revolusyon > Rebuild Scenes and Materials**, because existing fighter data is kept.

PROMPTITA has a clip for every move on her sheet. Playable so far: Phone Flash (Light), Heel Drop (Heavy), Low Swipe (crouch + Light), a falling heel (air) and Masterpiece (Special, needs a full meter), where her winged cat grows huge and dives. Block plays Firewall. The others wait in her Animator for their rules: generating, the winged cat, golden wall, Copy-Paste, Undo and Duplicate, the grab, parry, dodge, dash and slides. The cat, wall, pixels and pixel copy are part of her model and are hidden by scale until a clip shows them.

TOMAS TAGAY has a clip for every move on his sheet. Playable so far: Lazy Backhand (Light), Belly Flop (Heavy), Clog Kick (crouch + Light), a falling belly (air) and Karaoke Night (Special, needs a full meter), a terrible high note that fills most of the screen. Block plays Chair Guard. The others wait in his Animator for their rules: the drink, beer spray, flying chair, Fake Nap, Chair Swing and Last Round, the grabs, parry, dodge, chair slide and stumbles, and sitting down on his chair (Hold). His chair, bottle, towel whip, microphone, sound rings, beer and pile of chairs are part of his model and are hidden by scale when a clip does not use them.

HOARDENCIA has a clip for every move on her sheet. Playable so far: Elbow Out (Light), Family Size (Heavy), Wet Floor (crouch + Light), a falling bag (air) and Warehouse Avalanche (Special, needs a full meter), where a whole warehouse rack tips over in front of her. Wet Floor and the falling bag are not on her sheet; they fill slots every fighter needs. Block plays Cake Dome Guard. The others wait in her Animator for their rules: Stock Up, Bundt Bomb, Choco Roller, Cart Shove, Free Taste, Panic Buying, Bag Swing, That's Mine!, Checking the Label, Members Only, the dodge, dash, sidesteps and hop, and restocking (Hold). Her bag, cakes, lids, cart, rack, boxes, card and price tag are part of her model and are hidden by scale when a clip does not use them.

MAYOR CASHIANO BULSA has a clip for every move on his sheet. Playable so far: Ring Jab (Light), Rubber Stamp (Heavy), Loafer Kick (crouch + Light), a falling mayor (air) and APPROVED! (Special, needs a full meter), where a stamp the size of a building drops from the sky. Loafer Kick and the falling mayor are not on his sheet; they fill slots every fighter needs. Block plays Briefcase Guard. The others wait in his Animator for their rules: New Ordinance, Red Tape, Ribbon Cutting, Bodyguard, Bribe, Briefcase Swing, Shakedown, Under Review, Request Denied, No Comment, Official Leave, Motorcade, the sidesteps, and counting his money (Hold). His stamp, briefcase, envelope, scissors, scroll, siren, bodyguard, money and the red mark are part of his model and are hidden by scale when a clip does not use them.
