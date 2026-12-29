using System;
using NUnit.Framework;
using Revolusyon.Core;

namespace Revolusyon.Tests
{
    /// <summary>Skills, grabs, parries, dodges, boosts and dashes, and every fighter's named moves.</summary>
    public class MovesetTests
    {
        const Buttons N = Buttons.None, R = Buttons.Right, L = Buttons.Left, D = Buttons.Down, Block = Buttons.Block;

        static readonly Func<FighterStats>[] Cast = { FighterPresets.SugaRoll, FighterPresets.BoyBakal, FighterPresets.Marites, FighterPresets.LolaVolta, FighterPresets.Promptita, FighterPresets.TomasTagay, FighterPresets.Hoardencia, FighterPresets.MayorCashiano };

        static MatchSim Fight(int gap, FighterStats a = null, FighterStats b = null)
        {
            var s = new MatchSim(new MatchConfig { StartGap = gap, IntroSteps = 1 }, a ?? FighterPresets.SugaRoll(), b ?? FighterPresets.SugaRoll()); s.Step(N, N); return s;
        }
        static void Run(MatchSim s, int steps, Buttons p1 = N, Buttons p2 = N) { for (int i = 0; i < steps; i++) s.Step(p1, p2); }

        /// <summary>The buttons that ask for a slot, for a fighter who looks to the right.</summary>
        static Buttons[] Press(MoveSlot slot)
        {
            switch (slot)
            {
                case MoveSlot.ForwardLight: return new[] { R | Buttons.Light };
                case MoveSlot.ForwardHeavy: return new[] { R | Buttons.Heavy };
                case MoveSlot.CrouchHeavy: return new[] { D | Buttons.Heavy };
                case MoveSlot.Grab: return new[] { Block, Block | Buttons.Light };
                case MoveSlot.Parry: return new[] { Block, Block | Buttons.Heavy };
                case MoveSlot.Dodge: return new[] { Block, Block | Buttons.Up };
                case MoveSlot.SkillForward: return new[] { R | Buttons.Special };
                case MoveSlot.SkillBack: return new[] { L | Buttons.Special };
                case MoveSlot.SkillDown: return new[] { D | Buttons.Special };
                case MoveSlot.Super2: return new[] { Block, Block | Buttons.Special };
                case MoveSlot.Dash: return new[] { R, N, R };
                case MoveSlot.BackDash: return new[] { L, N, L };
                default: throw new ArgumentException(slot.ToString());
            }
        }

        [Test] public void Every_extra_move_starts_from_its_buttons_and_ends()
        {
            foreach (var make in Cast)
                foreach (var m in make().More)
                {
                    var s = Fight(6000, make()); s.Fighters[0].Meter = 100;
                    foreach (var b in Press(m.Slot)) s.Step(b, N);
                    string what = s.Fighters[0].Stats.Id + " " + m.Move.Name;
                    Assert.AreEqual(FighterAction.Attack, s.Fighters[0].Action, what); Assert.AreEqual(m.Slot, s.Fighters[0].MoveSlot, what);
                    Run(s, m.Move.Total + 2); Assert.IsTrue(s.Fighters[0].CanAct, what + " ends"); Assert.AreEqual(100 - m.Move.MeterCost + m.Move.SelfMeter > 100 ? 100 : 100 - m.Move.MeterCost + m.Move.SelfMeter, s.Fighters[0].Meter, what + " meter");
                }
        }

        [Test] public void Every_strike_and_grab_hits_someone_standing_close()
        {
            foreach (var make in Cast)
                foreach (var m in make().More)
                {
                    if (!m.Move.CanHit) continue;
                    foreach (var other in Cast)
                    {
                        var foe = other(); int gap = (make().Width + foe.Width) / 2 + 60;
                        var s = Fight(gap, make(), foe); s.Fighters[0].Meter = 100;
                        foreach (var b in Press(m.Slot)) s.Step(b, N);
                        Run(s, m.Move.Total);
                        Assert.Less(s.Fighters[1].Health, foe.MaxHealth, s.Fighters[0].Stats.Id + " " + m.Move.Name + " on " + foe.Id);
                    }
                }
        }

        [Test] public void Everyone_has_a_parry_a_dodge_a_grab_and_dashes()
        {
            foreach (var make in Cast)
                foreach (var slot in new[] { MoveSlot.Grab, MoveSlot.Parry, MoveSlot.Dodge, MoveSlot.SkillBack, MoveSlot.Dash, MoveSlot.BackDash }) Assert.IsTrue(make().Move(slot) != null, make().Id + " " + slot);
        }

        [Test] public void Thrown_things_reach_farther_than_they_start()
        {
            var s = Fight(2400); s.Step(R | Buttons.Special, N); Run(s, 60);
            Assert.AreEqual(1000 - s.Fighters[0].Stats.Move(MoveSlot.SkillForward).Damage, s.Fighters[1].Health);
            var far = Fight(4500); far.Step(R | Buttons.Special, N); Run(far, 60); Assert.AreEqual(1000, far.Fighters[1].Health);
        }

        [Test] public void Grab_goes_through_a_block_but_a_strike_beats_it()
        {
            var s = Fight(760); s.Step(Block, Block); s.Step(Block | Buttons.Light, Block); Run(s, 20, N, Block);
            Assert.AreEqual(1000 - s.Fighters[0].Stats.Move(MoveSlot.Grab).Damage, s.Fighters[1].Health);
            var fast = Fight(760); fast.Step(Block, N); fast.Step(Block | Buttons.Light, Buttons.Light); Run(fast, 20);
            Assert.AreEqual(1000, fast.Fighters[1].Health); Assert.Less(fast.Fighters[0].Health, 1000);
        }

        [Test] public void Grab_misses_a_jumping_opponent()
        {
            var s = Fight(760); s.Step(Block, Buttons.Up); s.Step(Block | Buttons.Light, N); Run(s, 20); Assert.AreEqual(1000, s.Fighters[1].Health);
        }

        [Test] public void Parry_stuns_the_attacker_and_costs_no_health()
        {
            var s = Fight(900); s.Step(Buttons.Heavy, Block); Run(s, 5); s.Step(N, Block | Buttons.Heavy); bool parried = false;
            for (int i = 0; i < 20; i++) { s.Step(N, N); foreach (var e in s.Events) parried |= e.Type == FightEventType.Parried && e.Player == 1; }
            Assert.IsTrue(parried); Assert.AreEqual(1000, s.Fighters[1].Health); Assert.AreEqual(FighterAction.Hitstun, s.Fighters[0].Action); Assert.IsTrue(s.Fighters[1].CanAct);
        }

        [Test] public void Parry_does_not_stop_a_grab()
        {
            var s = Fight(760); s.Step(Block, Block); s.Step(Block | Buttons.Light, N); s.Step(N, Block | Buttons.Heavy); Run(s, 20); Assert.Less(s.Fighters[1].Health, 1000);
        }

        [Test] public void Dodge_avoids_a_hit()
        {
            var s = Fight(900); s.Step(Buttons.Light, Block); s.Step(N, Block | Buttons.Up); Run(s, 20); Assert.AreEqual(1000, s.Fighters[1].Health);
        }

        [Test] public void Skills_lock_after_use_and_unlock_later()
        {
            var s = Fight(6000); s.Step(R | Buttons.Special, N); int wait = s.Fighters[0].LockLeft(MoveSlot.SkillForward); Assert.Greater(wait, 200);
            Run(s, 70); s.Step(R | Buttons.Special, N); Assert.IsTrue(!s.Fighters[0].Attacking, "locked"); Run(s, wait); Assert.IsTrue(s.Fighters[0].Ready(MoveSlot.SkillForward));
        }

        [Test] public void Boost_is_lost_when_interrupted()
        {
            var s = Fight(900); s.Step(L | Buttons.Special, N); s.Step(N, Buttons.Light); Run(s, 60); Assert.Less(s.Fighters[0].Meter, 20);
            var free = Fight(6000); free.Step(L | Buttons.Special, N); Run(free, 60); Assert.AreEqual(25, free.Fighters[0].Meter);
        }

        [Test] public void Shield_swallows_one_strike()
        {
            var s = Fight(1300, FighterPresets.SugaRoll(), FighterPresets.Promptita()); s.Step(N, R | Buttons.Special); Run(s, 61);
            Assert.Greater(s.Fighters[1].ShieldLeft, 0); s.Fighters[0].X = s.Fighters[1].X - 800;
            s.Step(Buttons.Light, N); Run(s, 25); Assert.AreEqual(1000, s.Fighters[1].Health); s.Step(Buttons.Light, N); Run(s, 25); Assert.AreEqual(950, s.Fighters[1].Health);
        }

        [Test] public void Overtime_adds_damage_for_a_while()
        {
            var s = Fight(1400, FighterPresets.BoyBakal()); s.Fighters[0].Meter = 100; s.Step(Block, N); s.Step(Block | Buttons.Special, N); Run(s, 95);
            Assert.AreEqual(30, s.Fighters[0].PowerPercent); s.Step(Buttons.Light, N); Run(s, 30); Assert.AreEqual(1000 - 78, s.Fighters[1].Health); Run(s, 420); Assert.AreEqual(0, s.Fighters[0].PowerPercent);
        }

        [Test] public void New_ordinance_locks_the_opponents_skills()
        {
            var s = Fight(5000, FighterPresets.MayorCashiano()); s.Fighters[0].Meter = 100; s.Step(Block, N); s.Step(Block | Buttons.Special, N); Run(s, 95);
            Assert.IsTrue(!s.Fighters[1].Ready(MoveSlot.SkillForward)); Assert.IsTrue(s.Fighters[1].Ready(MoveSlot.Heavy));
        }

        [Test] public void Dash_covers_ground_quickly()
        {
            var s = Fight(5000); int x = s.Fighters[0].X; foreach (var b in new[] { R, N, R }) s.Step(b, N); Run(s, 24); Assert.Greater(s.Fighters[0].X - x, 1500);
            var slow = Fight(5000); foreach (var b in new[] { R, N }) slow.Step(b, N); Run(slow, 20); slow.Step(R, N); Assert.IsTrue(!slow.Fighters[0].Attacking, "two slow presses are not a dash");
        }

        [Test] public void Computer_uses_the_new_moves_and_stays_repeatable()
        {
            foreach (var make in Cast)
            {
                var used = new System.Collections.Generic.HashSet<MoveSlot>(); int hash = 0;
                for (int again = 0; again < 2; again++)
                {
                    var s = new MatchSim(new MatchConfig(), make(), make()); var a = new AiController(AiLevel.Hard, 5); var b = new AiController(AiLevel.Normal, 9);
                    for (int i = 0; i < 9000; i++) { s.Step(a.Next(s, 0), b.Next(s, 1)); foreach (var f in s.Fighters) if (f.Attacking) used.Add(f.MoveSlot); }
                    if (again == 0) hash = s.StateHash(); else Assert.AreEqual(hash, s.StateHash());
                }
                Assert.Greater(used.Count, 9, make().Id + " uses " + string.Join(" ", used));
            }
        }
    }
}
