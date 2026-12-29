# How the game models are made

These are working scripts, written for this cast. They need Blender 5.2 and a Python with numpy, scipy and Pillow (`export PY=/path/to/python`). First make the empty folders `old low tex wt out prev tmp` here; they hold results and are not part of the repository.

| Step | Command | Result |
|---|---|---|
| 0. Clips and bones of the first model | `blender -b -P dold.py -- first/Name.fbx old/Name.pkl` | `old/`; `fit.pkl` (made by `fit.py`) holds how each first model lines up with its sculpt |
| 1. Lighter model and baked paintings | `zsh g1r.sh Name` | `low/`, `tex/` from the sculpt in `Source/Characters` |
| 2. Skeleton weights, clips, effects, FBX | `zsh one.sh Name fbx` | `out/Name.fbx`, `out/Name_GAME.blend` |
| 3. Reach, height and moment of every extra move | `$PY g5_moves.py` | `FighterMoves.cs`, to copy to `Assets/Revolusyon/Core` |
| 4. Put models and paintings in the project | `$PY g6_install.py <folder with the first models>` | `Assets/Revolusyon/Art` |

Looking at the result: `zsh all.sh Name` draws every clip, `zsh strip2.sh Name tag 260 Clip...` draws a clip over time. `fight_recorder` plays the real rules, computer against computer, and `g7_look.py` + `g7_fight.py` draw that fight the way the game camera sees it.

Step 2 reads the clips from the first models (`g2_cast.py` says which piece follows which bone), so keep those.
