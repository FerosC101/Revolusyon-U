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
| Special | H | ; | B / Circle |
| Block | Left Shift | Right Shift | Right bumper |
| Pause | Esc | Esc | Start |

Block low attacks crouching and jump attacks standing. The first gamepad is player 1, the second is player 2.

## Moves

Every fighter uses the same buttons. "Forward" is toward the opponent. The number is the damage, out of about 1000 health. If a fighter has no move for a combination (-), the plain Light, Heavy or Special comes out.

| | SUGA-ROLL | BOY BAKAL | MARITES | LOLA VOLTA |
|---|---|---|---|---|
| Light | Jab (50) | Pipe Jab (60) | Fan Slap (40) | Mecha Punch (75) |
| Forward + Light | - | Steel Swing (100) | Towel Whip (70) | Tail Swing (100) |
| Heavy | Slipper Kick (140) | Pile Driver (220) | Washboard Slam (170) | Mecha Slam (200) |
| Forward + Heavy | Slow Spin (160) | Late Shift (180) | Wait, There's More! (150) | Left Signal, Right Turn (175) |
| Down + Light | Low Slide (40) | Groundbreaker (120) | Soap Spill (50) | Mecha Sweep (95) |
| Down + Heavy | Lever Pull (180) | - | - | - |
| Light or Heavy in the air | Falling Phone (80) | Falling Pile Driver (110) | Falling Washboard (90) | Mecha Drop (110) |
| Forward + Special | Reel Shot (100) | Pipe Toss (140) | Spread Rumor (70) | - |
| Back + Special | Power Bank Boost | Smoke Break | Eavesdrop | Quick Charge |
| Down + Special | Coin Scatter (90) | Energy Splash (80) | Fan Gust (90) | - |
| Special | All In (325) | Demolition Day (400) | Laundry Day (365) | High Voltage Wheel (360) |
| Block + Special | Jackpot 777 (310) | Overtime | Talk of the Town (280) | - |
| Block + Light | Borrow Money (70) | Site Eviction (100) | Ear Pinch (80) | Free Ride (105) |
| Block + Heavy | Double or Nothing | Hard Hat Parry | Talk to the Fan | Horn Blast |
| Block + Up | Lucky Slip | Duck and Roll | Who, Me? | Sudden U-Turn |
| Forward, forward | Chase the Loss | Bulldoze | Rush to the Scene | Full Throttle |
| Back, back | Cash Out | Back Off | Not My Business | Reverse |

| | PROMPTITA | TOMAS TAGAY | HOARDENCIA | MAYOR CASHIANO BULSA |
|---|---|---|---|---|
| Light | Phone Flash (40) | Lazy Backhand (50) | Elbow Out (50) | Ring Jab (50) |
| Forward + Light | Sleeve Slash (90) | Chair Swing (90) | Bag Swing (90) | Briefcase Swing (105) |
| Heavy | Heel Drop (170) | Belly Flop (200) | Family Size (180) | Rubber Stamp (200) |
| Forward + Heavy | Loading... (155) | Fake Nap (170) | Checking the Label (150) | Under Review (170) |
| Down + Light | Low Swipe (48) | Clog Kick (50) | Wet Floor (50) | Loafer Kick (55) |
| Down + Heavy | - | Drinking Buddy (150) | Cart Shove (120) | Ribbon Cutting (130) |
| Light or Heavy in the air | Falling Heel (80) | Falling Belly (100) | Falling Bag (80) | Falling Mayor (100) |
| Forward + Special | Winged Cat (120) | Flying Chair (125) | Bundt Bomb (100) | Red Tape (95) |
| Back + Special | Golden Wall | Bottoms Up | Free Taste | Bodyguard |
| Down + Special | Copy-Paste (95) | Beer Spray (80) | Choco Roller (60) | Bribe (80) |
| Special | Masterpiece (360) | Karaoke Night (340) | Warehouse Avalanche (370) | APPROVED! (400) |
| Block + Special | Duplicate | Last Round (420) | Panic Buying (320) | New Ordinance |
| Block + Light | Forced Selfie (80) | Come Here (100) | That's Mine! (70) | Shakedown (100) |
| Block + Heavy | Access Denied | Towel Snap | Members Only | Request Denied |
| Block + Up | Glitch Out | Drunken Sway | Aisle Dodge | No Comment |
| Forward, forward | Fast Forward | Chair Slide | Doors Open | Motorcade |
| Back, back | Backspace | Not Today | Wrong Aisle | Official Leave |

- **Special** and **Block + Special** are the big moves. They need a full meter.
- **Skills** (a direction + Special) need no meter, but lock for a few seconds after use. The three small lamps next to the meter show which are ready.
- **Grabs** go through a block, but miss someone in the air and lose to a strike. **Parries** stop a strike and stun the attacker, but do not stop a grab. **Dodges** avoid everything for a moment.
- **Moves without damage** help in another way. Power Bank Boost and Eavesdrop fill the meter. Quick Charge fills it a little and adds damage. Smoke Break, Golden Wall and Bodyguard swallow one strike (Bodyguard also adds a little meter). Overtime and Duplicate add damage for some seconds. Bottoms Up heals and adds damage. Free Taste heals. New Ordinance locks the opponent's skills for 7 seconds and adds damage; Spread Rumor, Talk of the Town and Red Tape also lock them for a while.
- Falling attacks, and some low kicks, are not on the design sheets. They fill places every fighter needs.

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
2. Add starting numbers to `Core/FighterPresets.cs`, the other moves to `Core/FighterMoves.cs` (each names its clip), and an entry to `Cast` in `Editor/ProjectBuilder.cs`. A basic clip with its own name, like BOY BAKAL's PipeJab, is matched to a slot there. A painting `T_Name.png` may have `T_Name_N.png` (bumps) and `T_Name_Mask.png` (shine) next to it.
3. Run **Revolusyon > Rebuild Scenes and Materials**. The fighter gets a prefab, a data file in `Data` and a place on the roster. Tune the numbers in the data file.

Times are in steps (60 = 1 second) and distances in millimetres.

## Tests

In Unity: **Window > General > Test Runner**. The fight rules can also be tested without Unity, using the .NET SDK:

```bash
dotnet run --project Tools/CoreTests
```

## Models and animations

The game models are lighter copies of the painted sculpts in `Source/Characters`, with the detail baked into the paintings. The scripts that make them are in `Tools/Blender/game`; its README says in which order they run. The key poses are in the `*_moves.py` files in `Tools/Blender`. The `export_*.py` scripts there make the **first** models, before the sculpts, and would overwrite the new ones.

LOLA VOLTA fights as Mecha Lola, the robot her e-bike folds into. The bike only appears in character select: when she is picked she rides in, brakes and transforms, and the fight waits for that to finish.

Props and effects (cakes, coins, the winged cat, the stamp, speech cards and so on) are part of each model and are hidden by scale until a clip shows them. Many of them still have the first, simpler look.

Clips that wait for their rules: the sidesteps, the idle breaks (Hold), PROMPTITA's Generate and Undo, and LOLA VOLTA's moves on the bike. Walls, guards and copies are seen only during the move itself; afterwards they work as a rule, without a picture. Soap and coins do not stay on the floor.
