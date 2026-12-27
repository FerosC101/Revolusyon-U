# Fight Framework Implementation Plan

**Goal:** A playable local one-on-one slice on a tested, Unity-independent fight simulation.
**Architecture:** `Revolusyon.Core` (no Unity references) owns all rules. `Revolusyon.Game` samples input, steps the simulation and draws it. `Revolusyon.Editor` generates scenes and assets.
**Tech Stack:** Unity 6000.3, URP, Input System, uGUI, NUnit.
**Spec:** `docs/superpowers/specs/2026-12-28-fight-framework-design.md`
**Execution:** natively, in one session.

## Global constraints
- Core: whole numbers only, no `UnityEngine`, C# 9. 1000 units = 1 metre, 60 steps = 1 second.
- Same inputs must always give the same `MatchSim.StateHash()`.
- Nothing is pushed until the project has compiled and run in Unity.

## Review focus (each has a test)
1. Both players hit on the same step -> both take damage; a double knock-out is a draw.
2. Left and right held together -> no movement.
3. An attack button held down -> one attack, not a stream.
4. Mashing light against someone who starts blocking -> no endless combo.
5. A slow frame -> the game never runs more than five steps to catch up.

## Tasks
- [ ] **1 Core rules** `Core/{InputFrame,FighterStats,FighterState,MatchSim}.cs`, `Tests/EditMode/MatchSimTests.cs`. Produces `MatchSim(MatchConfig, FighterStats, FighterStats)`, `Step(InputFrame, InputFrame)`, `Events`, `StateHash()`.
- [ ] **2 Computer opponent** `Core/AiController.cs`, `Core/StepClock.cs`. Produces `AiController.Next(MatchSim, int) : InputFrame`, `StepClock.Advance(float) : int`.
- [ ] **3 Unity layer** `Game/*`: definitions, input, fight runner, view, camera, HUD, menus.
- [ ] **4 SUGA-ROLL** `Tools/Blender/export_sugaroll.py` -> `SugaRoll.fbx` with clips.
- [ ] **5 Project builder** `Editor/ProjectBuilder.cs`: import settings, materials, prefab, animator, fighter data, scenes.
- [ ] **6 Verify in Unity** batch-mode build, EditMode tests, play through, then push.
