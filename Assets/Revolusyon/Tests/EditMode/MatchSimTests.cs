using System;
using NUnit.Framework;
using Revolusyon.Core;

namespace Revolusyon.Tests
{
    public class MatchSimTests
    {
        const Buttons N = Buttons.None;

        static MatchSim Fight(int gap = 3000, Action<MatchConfig> cfg = null, FighterStats a = null, FighterStats b = null)
        {
            var c = new MatchConfig { IntroSteps = 1, StartGap = gap };
            cfg?.Invoke(c);
            var s = new MatchSim(c, a ?? new FighterStats(), b ?? new FighterStats());
            s.Step(N, N);
            Assert.AreEqual(MatchPhase.Fighting, s.Phase);
            return s;
        }

        static void Run(MatchSim s, int steps, Buttons p1 = N, Buttons p2 = N) { for (int i = 0; i < steps; i++) s.Step(p1, p2); }

        [Test] public void Intro_ignores_input()
        {
            var s = new MatchSim(new MatchConfig { IntroSteps = 30 }, new FighterStats(), new FighterStats());
            int x = s.Fighters[0].X;
            Run(s, 29, Buttons.Right | Buttons.Light);
            Assert.AreEqual(x, s.Fighters[0].X);
            Assert.AreEqual(MatchPhase.Intro, s.Phase);
        }

        [Test] public void Walks_forward_faster_than_back()
        {
            var s = Fight(); int x = s.Fighters[0].X;
            Run(s, 10, Buttons.Right); int fwd = s.Fighters[0].X - x; x = s.Fighters[0].X;
            Run(s, 10, Buttons.Left); int back = x - s.Fighters[0].X;
            Assert.Greater(fwd, back); Assert.Greater(back, 0);
        }

        [Test] public void Left_and_right_together_do_not_move()
        {
            var s = Fight(); int x = s.Fighters[0].X;
            Run(s, 20, Buttons.Left | Buttons.Right);
            Assert.AreEqual(x, s.Fighters[0].X);
            Assert.AreEqual(FighterAction.Idle, s.Fighters[0].Action);
        }

        [Test] public void Jump_leaves_the_ground_and_lands()
        {
            var s = Fight(); s.Step(Buttons.Up, N); Run(s, 10);
            Assert.Greater(s.Fighters[0].Y, 500);
            Run(s, 60);
            Assert.AreEqual(0, s.Fighters[0].Y); Assert.IsFalse(s.Fighters[0].Airborne); Assert.IsTrue(s.Fighters[0].CanAct);
        }

        [Test] public void Bodies_never_overlap_and_stay_in_the_arena()
        {
            var s = Fight();
            for (int i = 0; i < 900; i++)
            {
                s.Step(Buttons.Right | (i % 50 == 0 ? Buttons.Up : N), i < 400 ? Buttons.Left : Buttons.Right);
                var a = s.Fighters[0]; var b = s.Fighters[1];
                foreach (var f in s.Fighters) Assert.LessOrEqual(Math.Abs(f.X) + f.Stats.Width / 2, s.Config.ArenaHalfWidth);
                if (!a.Airborne && !b.Airborne) Assert.LessOrEqual((a.Stats.Width + b.Stats.Width) / 2, Math.Abs(a.X - b.X) + 1, "step " + i);
            }
        }

        [Test] public void Fighters_turn_after_a_cross_over()
        {
            var s = Fight(900); s.Step(Buttons.Up | Buttons.Right, N);
            Run(s, 60, Buttons.Right);
            Assert.Greater(s.Fighters[0].X, s.Fighters[1].X);
            Assert.AreEqual(-1, s.Fighters[0].Facing); Assert.AreEqual(1, s.Fighters[1].Facing);
        }

        [Test] public void Light_hits_once_for_its_damage()
        {
            var s = Fight(900); s.Step(Buttons.Light, N); Run(s, 40);
            Assert.AreEqual(950, s.Fighters[1].Health);
            Assert.AreEqual(8, s.Fighters[0].Meter);
        }

        [Test] public void Attack_out_of_range_misses()
        {
            var s = Fight(3000); s.Step(Buttons.Light, N); Run(s, 40);
            Assert.AreEqual(1000, s.Fighters[1].Health);
        }

        [Test] public void Held_attack_button_attacks_once()
        {
            var s = Fight(3000); int starts = 0; bool was = false;
            for (int i = 0; i < 200; i++) { s.Step(Buttons.Light, N); bool now = s.Fighters[0].Attacking; if (now && !was) starts++; was = now; }
            Assert.AreEqual(1, starts);
        }

        [Test] public void Early_press_is_remembered()
        {
            var s = Fight(3000); s.Step(Buttons.Light, N); Run(s, 14);
            s.Step(Buttons.Heavy, N); Run(s, 6);
            Assert.IsTrue(s.Fighters[0].Attacking); Assert.AreEqual(MoveSlot.Heavy, s.Fighters[0].MoveSlot);
        }

        [Test] public void Block_takes_only_chip_damage()
        {
            var s = Fight(900); s.Step(N, Buttons.Block); s.Step(Buttons.Light, Buttons.Block); Run(s, 30, N, Buttons.Block);
            Assert.AreEqual(995, s.Fighters[1].Health);
        }

        [Test] public void Low_attack_beats_a_standing_block_only()
        {
            var stand = Fight(900); stand.Step(Buttons.Down, Buttons.Block); stand.Step(Buttons.Down | Buttons.Light, Buttons.Block); Run(stand, 30, N, Buttons.Block);
            Assert.AreEqual(960, stand.Fighters[1].Health);
            var low = Buttons.Block | Buttons.Down;
            var crouch = Fight(900); crouch.Step(Buttons.Down, low); crouch.Step(Buttons.Down | Buttons.Light, low); Run(crouch, 30, N, low);
            Assert.AreEqual(995, crouch.Fighters[1].Health);
        }

        [Test] public void Jump_attack_beats_a_crouching_block()
        {
            Buttons guard = Buttons.Block | Buttons.Down;
            var s = Fight(2400); s.Step(Buttons.Up | Buttons.Right, guard); Run(s, 22, Buttons.Right, guard);
            s.Step(Buttons.Light, guard); Run(s, 40, N, guard);
            Assert.AreEqual(920, s.Fighters[1].Health);
        }

        [Test] public void Mashing_light_is_not_an_endless_combo()
        {
            var s = Fight(900); int hits = 0;
            for (int i = 0; i < 600; i++)
            {
                s.Step(i % 2 == 0 ? Buttons.Light : N, hits > 0 ? Buttons.Block : N);
                foreach (var e in s.Events) if (e.Type == FightEventType.Hit) hits++;
            }
            Assert.AreEqual(1, hits);
        }

        [Test] public void Special_needs_and_spends_meter()
        {
            var s = Fight(3000); s.Step(Buttons.Special, N); Run(s, 3);
            Assert.IsFalse(s.Fighters[0].Attacking);
            var rich = new FighterStats(); rich.Light.MeterGain = 60;
            s = Fight(900, null, rich); s.Step(Buttons.Light, N); Run(s, 60);
            Assert.AreEqual(60, s.Fighters[0].Meter);
            s.Step(Buttons.Special, N); Run(s, 2);
            Assert.AreEqual(MoveSlot.Special, s.Fighters[0].MoveSlot); Assert.AreEqual(10, s.Fighters[0].Meter);
        }

        [Test] public void Trades_hurt_both()
        {
            var s = Fight(900); s.Step(Buttons.Light, Buttons.Light); Run(s, 40);
            Assert.AreEqual(950, s.Fighters[0].Health); Assert.AreEqual(950, s.Fighters[1].Health);
        }

        static FighterStats Deadly() { var f = new FighterStats(); f.Light.Damage = 5000; return f; }

        [Test] public void Two_knock_outs_win_the_match()
        {
            var s = Fight(900, c => c.RoundEndSteps = 5, Deadly()); int rounds = 0, matches = 0;
            for (int i = 0; i < 600; i++)
            {
                s.Step(i % 2 == 0 ? Buttons.Light : N, N);
                foreach (var e in s.Events) { if (e.Type == FightEventType.RoundOver) { rounds++; Assert.AreEqual(0, e.Player); } if (e.Type == FightEventType.MatchOver) matches++; }
            }
            Assert.AreEqual(2, rounds); Assert.AreEqual(1, matches);
            Assert.AreEqual(MatchPhase.MatchEnd, s.Phase); Assert.AreEqual(0, s.Winner); Assert.AreEqual(0, s.Fighters[1].Health);
        }

        [Test] public void Double_knock_out_is_a_draw()
        {
            var s = Fight(900, c => c.RoundEndSteps = 5, Deadly(), Deadly());
            for (int i = 0; i < 600; i++) { var b = i % 2 == 0 ? Buttons.Light : N; s.Step(b, b); }
            Assert.AreEqual(MatchPhase.MatchEnd, s.Phase); Assert.AreEqual(-1, s.Winner);
        }

        [Test] public void Time_out_goes_to_the_healthier_fighter()
        {
            var s = Fight(900, c => { c.RoundSteps = 60; c.RoundEndSteps = 5; }); s.Step(N, Buttons.Light);
            Run(s, 80);
            Assert.AreEqual(1, s.Fighters[1].RoundsWon); Assert.AreEqual(0, s.Fighters[0].RoundsWon);
        }

        [Test] public void Every_match_ends_even_if_nobody_moves()
        {
            var s = Fight(3000, c => { c.RoundSteps = 60; c.RoundEndSteps = 5; }); Run(s, 400);
            Assert.AreEqual(MatchPhase.MatchEnd, s.Phase); Assert.AreEqual(-1, s.Winner);
        }

        [Test] public void Same_inputs_give_the_same_fight()
        {
            var a = Fight(); var b = Fight(); var r = new Random(7); bool changed = false; int first = a.StateHash();
            for (int i = 0; i < 6000; i++)
            {
                var p1 = (Buttons)r.Next(256); var p2 = (Buttons)r.Next(256); a.Step(p1, p2); b.Step(p1, p2);
                Assert.AreEqual(a.StateHash(), b.StateHash(), "step " + i); changed |= a.StateHash() != first;
            }
            Assert.IsTrue(changed);
        }

        [Test] public void Random_play_never_breaks_the_rules()
        {
            for (int seed = 0; seed < 40; seed++)
            {
                var s = Fight(); var r = new Random(seed); Buttons p1 = N, p2 = N;
                for (int i = 0; i < 4000; i++)
                {
                    if (i % 4 == 0) { p1 = (Buttons)r.Next(256); p2 = (Buttons)r.Next(256); }
                    s.Step(p1, p2);
                    foreach (var f in s.Fighters)
                        Assert.IsTrue(f.Health >= 0 && f.Health <= f.Stats.MaxHealth && f.Meter >= 0 && f.Meter <= 100 && f.Y >= 0, $"seed {seed} step {i}");
                }
            }
        }

        [Test] public void Broken_fighter_data_is_refused_with_a_reason()
        {
            var bad = new FighterStats { MaxHealth = 0 }; bad.Heavy.Active = 0;
            Assert.AreEqual(2, bad.Problems().Count); Assert.AreEqual(0, new FighterStats().Problems().Count);
            Assert.Throws<ArgumentException>(() => new MatchSim(new MatchConfig(), bad, new FighterStats()));
        }
    }

    public class ControllerTests
    {
        [Test] public void Computer_beats_a_player_who_does_nothing()
        {
            foreach (AiLevel level in Enum.GetValues(typeof(AiLevel)))
            {
                var s = new MatchSim(new MatchConfig(), new FighterStats(), new FighterStats()); var ai = new AiController(level, 5);
                for (int i = 0; i < 20000 && s.Phase != MatchPhase.MatchEnd; i++) s.Step(Buttons.None, ai.Next(s, 1));
                Assert.AreEqual(1, s.Winner, level.ToString());
            }
        }

        [Test] public void Hard_computer_usually_beats_easy()
        {
            int hard = 0;
            for (uint seed = 1; seed <= 20; seed++)
            {
                var s = new MatchSim(new MatchConfig(), new FighterStats(), new FighterStats()); var a = new AiController(AiLevel.Hard, seed); var b = new AiController(AiLevel.Easy, seed + 100);
                for (int i = 0; i < 20000 && s.Phase != MatchPhase.MatchEnd; i++) s.Step(a.Next(s, 0), b.Next(s, 1));
                if (s.Winner == 0) hard++;
            }
            Assert.Greater(hard, 13);
        }

        [Test] public void Attack_clip_strikes_exactly_when_the_move_can_hit()
        {
            var m = new FighterStats().Heavy; float last = -1f;
            Assert.AreEqual(AttackTiming.StrikeStart, AttackTiming.ClipTime(m, m.Startup));
            Assert.AreEqual(AttackTiming.StrikeEnd, AttackTiming.ClipTime(m, m.Startup + m.Active));
            Assert.AreEqual(1f, AttackTiming.ClipTime(m, m.Total + 5));
            for (int i = 0; i <= m.Total; i++) { float t = AttackTiming.ClipTime(m, i); Assert.IsTrue(t > last, "step " + i); last = t; }
        }

        [Test] public void Clock_runs_sixty_steps_a_second_and_limits_catch_up()
        {
            var c = new StepClock(); int n = 0;
            for (int i = 0; i < 144; i++) n += c.Advance(1f / 144f);
            Assert.IsTrue(n >= 59 && n <= 60, n.ToString());
            Assert.AreEqual(5, c.Advance(3f)); Assert.LessOrEqual(c.Advance(0f), 0);
        }
    }
}
