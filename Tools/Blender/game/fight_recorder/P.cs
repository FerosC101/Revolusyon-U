using System; using System.Collections.Generic; using System.IO; using System.Linq; using System.Text.RegularExpressions; using System.Globalization; using Revolusyon.Core;
static class P {
  // plays the real rules, computer against computer, and writes what a camera would see, 30 pictures a second
  static void Main(string[] a) {
    CultureInfo.CurrentCulture = CultureInfo.InvariantCulture; string pb = File.ReadAllText(a[0]); int want = int.Parse(a[4]);
    var make = typeof(FighterPresets).GetMethod(a[1]); var make2 = typeof(FighterPresets).GetMethod(a[2]);
    var maps = new[] { a[1], a[2] }.Select(n => { int i = pb.IndexOf("Folder = \"" + n + "\""), j = pb.IndexOf("Folder = ", i + 9); string b = pb.Substring(i, (j < 0 ? pb.Length : j) - i); return (Regex.Matches(b, "\\[\"(\\w+)\"\\] = \"(\\w+)\"").Cast<Match>().ToDictionary(m => m.Groups[1].Value, m => m.Groups[2].Value), float.Parse(Regex.Match(b, "Stride = ([.\\d]+)f").Groups[1].Value), Regex.Match(b, "AttackFace = \"(\\w+)\"").Groups[1].Value); }).ToArray();
    (int score, List<string> rows, string note) best = (-1, null, "");
    for (int seed = 1; seed <= 150; seed++) {
      var s = new MatchSim(new MatchConfig(), (FighterStats)make.Invoke(null, null), (FighterStats)make2.Invoke(null, null)); foreach (var f in s.Fighters) f.Meter = 60;
      var ai = new[] { new AiController(AiLevel.Hard, (uint)seed), new AiController(AiLevel.Hard, (uint)(seed * 7 + 3)) }; var rows = new List<string>(); var starts = new List<(int, string)>(); int step = 0;
      while (s.Phase != MatchPhase.MatchEnd && step < 2400) {
        s.Step(ai[0].Next(s, 0), ai[1].Next(s, 1)); step++;
        foreach (var e in s.Events) { if (e.Type == FightEventType.AttackStarted && s.Fighters[e.Player].CurrentMove != null) starts.Add((step, e.Player + s.Fighters[e.Player].CurrentMove.Name)); if (e.Type == FightEventType.Hit) starts.Add((step, "hit")); }
        if (step % 2 == 0) rows.Add(string.Join("|", s.Fighters.Select((f, i) => Row(f, maps[i]))));
      }
      for (int from = 100; from + want * 2 < step; from += 30) { var w = starts.Where(x => x.Item1 >= from && x.Item1 < from + want * 2 - 30).ToList(); int sc = w.Where(x => x.Item2 != "hit").Select(x => x.Item2).Distinct().Count() * 3 + Math.Min(6, w.Count(x => x.Item2 == "hit")); if (sc > best.score) best = (sc, rows.Skip(from / 2).Take(want).ToList(), seed + " step " + from + ": " + string.Join(", ", w.Where(x => x.Item2 != "hit").Select(x => x.Item2))); }
    }
    File.WriteAllLines(a[3], best.rows); Console.WriteLine(a[1] + " - " + a[2] + " " + best.note);
  }
  static string Row(FighterState f, (Dictionary<string, string> map, float stride, string face) q) {
    float step = f.ActionStep, t; string c, face = "", say = "";
    float Loop(float l) => step % l / l;
    switch (f.Action) {
      case FighterAction.WalkForward: c = "WalkForward"; t = Loop(q.stride * 1000 / f.Stats.WalkForward); break;
      case FighterAction.WalkBack: c = "WalkBack"; t = Loop(q.stride * 1000 / f.Stats.WalkBack); break;
      case FighterAction.Crouch: c = "Crouch"; t = Loop(80); break;
      case FighterAction.Jump: c = "Jump"; t = Math.Clamp((f.Stats.JumpSpeed - f.VelocityY) / (2f * f.Stats.JumpSpeed), 0, 1); break;
      case FighterAction.Block: case FighterAction.Blockstun: c = f.Crouching ? "BlockCrouch" : "Block"; t = 0; break;
      case FighterAction.Attack: var m = f.CurrentMove; c = string.IsNullOrEmpty(m.Clip) ? f.MoveSlot.ToString() : m.Clip; t = AttackTiming.ClipTime(m, step); say = m.Name; face = f.MoveSlot == MoveSlot.Special || f.MoveSlot == MoveSlot.Super2 ? "Rage" : m.Kind == MoveKind.Dodge ? "Shock" : m.Kind == MoveKind.Strike || m.Kind == MoveKind.Grab ? q.face : ""; break;
      case FighterAction.Hitstun: c = "Hit"; t = step / Math.Max(1, f.StunLength); face = "Pain"; break;
      case FighterAction.KnockedOut: c = "KnockedOut"; t = step / 36f; face = "Pain"; break;
      case FighterAction.Victory: c = "Victory"; t = Loop(70); face = "Grin_Confident"; break;
      default: c = "Idle"; t = Loop(72); break; }
    if (q.map.TryGetValue(c, out var o)) c = o;
    return $"{f.X},{f.Y},{f.Facing},{c},{Math.Clamp(t, 0, .999f):0.0000},{face},{f.Health * 100 / f.Stats.MaxHealth},{f.Meter},{f.Stats.DisplayName},{say}";
  }
}
