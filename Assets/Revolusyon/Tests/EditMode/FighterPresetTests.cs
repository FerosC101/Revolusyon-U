using NUnit.Framework;
using Revolusyon.Core;

namespace Revolusyon.Tests
{
    /// <summary>Each fighter's numbers must be safe to fight with and match how the fighter is meant to feel.</summary>
    public class FighterPresetTests
    {
        const Buttons N = Buttons.None;

        static MatchSim Fight(FighterStats a, FighterStats b, int gap)
        {
            var s = new MatchSim(new MatchConfig { StartGap = gap }, a, b);
            while (s.Phase == MatchPhase.Intro) s.Step(N, N);
            return s;
        }

        static int Reach(MoveData m) => m.BoxForward + m.BoxWidth;
        static int JumpHeight(FighterStats f) => f.JumpSpeed * f.JumpSpeed / (2 * f.Gravity);

        [Test] public void Every_preset_is_valid()
        {
            foreach (var f in new[] { FighterPresets.SugaRoll(), FighterPresets.BoyBakal(), FighterPresets.Marites(), FighterPresets.LolaVolta(), FighterPresets.Promptita(), FighterPresets.TomasTagay(), FighterPresets.Hoardencia(), FighterPresets.MayorCashiano() }) Assert.AreEqual(0, f.Problems().Count, string.Join(" ", f.Problems()));
        }

        [Test] public void Boy_Bakal_hits_harder_and_farther_but_is_slower()
        {
            var suga = FighterPresets.SugaRoll(); var boy = FighterPresets.BoyBakal();
            foreach (var slot in new[] { MoveSlot.Light, MoveSlot.Heavy, MoveSlot.CrouchLight, MoveSlot.Air, MoveSlot.Special })
            {
                var a = boy.Move(slot); var b = suga.Move(slot);
                Assert.Greater(a.Damage, b.Damage, slot + " damage"); Assert.Greater(Reach(a), Reach(b), slot + " reach"); Assert.Greater(a.Startup, b.Startup, slot + " start-up");
            }
            Assert.Less(boy.WalkForward, suga.WalkForward); Assert.Less(JumpHeight(boy), JumpHeight(suga));
        }

        [Test] public void Pipe_jab_wins_at_range_and_loses_up_close()
        {
            var far = Fight(FighterPresets.SugaRoll(), FighterPresets.BoyBakal(), 1450); far.Step(Buttons.Light, Buttons.Light);
            for (int i = 0; i < 40; i++) far.Step(N, N);
            Assert.AreEqual(940, far.Fighters[0].Health); Assert.AreEqual(1000, far.Fighters[1].Health);

            var close = Fight(FighterPresets.SugaRoll(), FighterPresets.BoyBakal(), 900); close.Step(Buttons.Light, Buttons.Light);
            for (int i = 0; i < 40; i++) close.Step(N, N);
            Assert.AreEqual(1000, close.Fighters[0].Health); Assert.AreEqual(950, close.Fighters[1].Health);
        }

        [Test] public void Groundbreaker_can_be_jumped()
        {
            foreach (bool jump in new[] { false, true })
            {
                var s = Fight(FighterPresets.BoyBakal(), FighterPresets.SugaRoll(), 1500);
                s.Step(Buttons.Down | Buttons.Light, N);
                for (int i = 0; i < 60; i++) s.Step(Buttons.Down, jump && i > 5 && i < 9 ? Buttons.Up : N);
                Assert.AreEqual(jump ? 1000 : 880, s.Fighters[1].Health);
            }
        }

        [Test] public void Marites_slaps_first_but_softly()
        {
            var marites = FighterPresets.Marites();
            foreach (var other in new[] { FighterPresets.SugaRoll(), FighterPresets.BoyBakal() })
            {
                Assert.Less(marites.Light.Startup, other.Light.Startup); Assert.Less(marites.Light.Damage, other.Light.Damage); Assert.Greater(marites.WalkForward, other.WalkForward);
                var s = Fight(marites, other, 900); s.Step(Buttons.Light, Buttons.Light);
                for (int i = 0; i < 40; i++) s.Step(N, N);
                Assert.AreEqual(1000, s.Fighters[0].Health); Assert.AreEqual(960, s.Fighters[1].Health);
            }
        }

        [Test] public void Laundry_day_is_quicker_and_shorter_than_demolition_day()
        {
            var a = FighterPresets.Marites().Special; var b = FighterPresets.BoyBakal().Special;
            Assert.AreEqual(100, a.MeterCost); Assert.Less(a.Startup, b.Startup); Assert.Less(Reach(a), Reach(b));
        }

        [Test] public void Mecha_Lola_is_big_and_slow_and_jumps_low()
        {
            var lola = FighterPresets.LolaVolta();
            foreach (var other in new[] { FighterPresets.SugaRoll(), FighterPresets.BoyBakal(), FighterPresets.Marites(), FighterPresets.Promptita(), FighterPresets.TomasTagay(), FighterPresets.Hoardencia(), FighterPresets.MayorCashiano() })
            {
                Assert.Less(lola.WalkForward, other.WalkForward); Assert.Greater(lola.StandHeight, other.StandHeight); Assert.Less(JumpHeight(lola), JumpHeight(other)); Assert.Greater(lola.Width, other.Width);
                foreach (MoveSlot slot in System.Enum.GetValues(typeof(MoveSlot))) if (lola.Move(slot) != null && lola.Move(slot).CanHit) Assert.Greater(Reach(lola.Move(slot)), lola.Width / 2, slot + " reaches past her own body");
            }
        }

        [Test] public void Everyone_can_still_jump_over_Mecha_Lola()
        {
            foreach (var other in new[] { FighterPresets.SugaRoll(), FighterPresets.BoyBakal(), FighterPresets.Marites(), FighterPresets.Promptita(), FighterPresets.TomasTagay(), FighterPresets.Hoardencia(), FighterPresets.MayorCashiano() }) Assert.Greater(JumpHeight(other), FighterPresets.LolaVolta().StandHeight * 6 / 10, other.DisplayName);
        }

        [Test] public void High_voltage_wheel_reaches_farthest_and_can_be_jumped()
        {
            var lola = FighterPresets.LolaVolta(); Assert.AreEqual(100, lola.Special.MeterCost);
            foreach (var other in new[] { FighterPresets.SugaRoll(), FighterPresets.BoyBakal(), FighterPresets.Marites(), FighterPresets.Promptita(), FighterPresets.TomasTagay(), FighterPresets.Hoardencia(), FighterPresets.MayorCashiano() }) Assert.Greater(Reach(lola.Special), Reach(other.Special));
            lola.Special.MeterCost = 0; // the meter is not what this test is about
            foreach (bool jump in new[] { false, true })
            {
                var s = Fight(lola, FighterPresets.SugaRoll(), 3000); s.Step(Buttons.Special, N);
                for (int i = 0; i < 80; i++) s.Step(N, jump && i > 18 && i < 22 ? Buttons.Up : N);
                Assert.AreEqual(jump ? 1000 : 640, s.Fighters[1].Health);
            }
        }

        [Test] public void Masterpiece_is_slow_and_wide_and_cannot_be_jumped()
        {
            var p = FighterPresets.Promptita(); Assert.AreEqual(100, p.Special.MeterCost);
            foreach (var other in new[] { FighterPresets.SugaRoll(), FighterPresets.BoyBakal(), FighterPresets.Marites(), FighterPresets.LolaVolta(), FighterPresets.TomasTagay(), FighterPresets.Hoardencia(), FighterPresets.MayorCashiano() }) Assert.Greater(p.Special.Startup, other.Special.Startup, other.DisplayName);
            p.Special.MeterCost = 0; // the meter is not what this test is about
            foreach (bool jump in new[] { false, true })
            {
                var s = Fight(p, FighterPresets.SugaRoll(), 2400); s.Step(Buttons.Special, N);
                for (int i = 0; i < 80; i++) s.Step(N, jump && i > 22 && i < 26 ? Buttons.Up : N);
                Assert.AreEqual(640, s.Fighters[1].Health);
            }
        }

        [Test] public void Phone_flash_is_quick_and_heel_drop_is_slow()
        {
            var p = FighterPresets.Promptita(); Assert.Less(p.Light.Startup * 3, p.Heavy.Startup); Assert.Less(p.Light.Damage * 4, p.Heavy.Damage);
            var s = Fight(p, FighterPresets.BoyBakal(), 900); s.Step(Buttons.Light, Buttons.Light);
            for (int i = 0; i < 40; i++) s.Step(N, N);
            Assert.AreEqual(1000, s.Fighters[0].Health); Assert.AreEqual(960, s.Fighters[1].Health);
        }

        [Test] public void Tomas_is_heavy_and_hops_low()
        {
            var t = FighterPresets.TomasTagay();
            foreach (var other in new[] { FighterPresets.SugaRoll(), FighterPresets.BoyBakal(), FighterPresets.Marites(), FighterPresets.Promptita(), FighterPresets.Hoardencia() })
            {
                Assert.Less(t.WalkForward, other.WalkForward, other.DisplayName); Assert.Less(JumpHeight(t), JumpHeight(other), other.DisplayName); Assert.Greater(t.Width, other.Width, other.DisplayName);
            }
            Assert.Less(t.Light.Startup * 4, t.Heavy.Startup); Assert.AreEqual(t.Light.Damage * 4, t.Heavy.Damage);
        }

        [Test] public void Belly_flop_lands_and_karaoke_night_fills_the_room()
        {
            var t = FighterPresets.TomasTagay(); Assert.AreEqual(100, t.Special.MeterCost);
            var s = Fight(t, FighterPresets.SugaRoll(), 1000); s.Step(Buttons.Heavy, N);
            for (int i = 0; i < 60; i++) s.Step(N, N);
            Assert.AreEqual(800, s.Fighters[1].Health);
            t.Special.MeterCost = 0; // the meter is not what this test is about
            foreach (bool jump in new[] { false, true })
            {
                s = Fight(t, FighterPresets.SugaRoll(), 2200); s.Step(Buttons.Special, N);
                for (int i = 0; i < 80; i++) s.Step(N, jump && i > 20 && i < 24 ? Buttons.Up : N);
                Assert.AreEqual(660, s.Fighters[1].Health);
            }
        }

        [Test] public void Elbow_out_is_quick_and_family_size_is_slow_and_heavy()
        {
            var h = FighterPresets.Hoardencia(); Assert.Less(h.Light.Startup * 4, h.Heavy.Startup);
            var s = Fight(h, FighterPresets.SugaRoll(), 700); s.Step(Buttons.Light, N);
            for (int i = 0; i < 40; i++) s.Step(N, N);
            Assert.AreEqual(950, s.Fighters[1].Health);
            s = Fight(h, FighterPresets.SugaRoll(), 1000); s.Step(Buttons.Heavy, N);
            for (int i = 0; i < 60; i++) s.Step(N, N);
            Assert.AreEqual(820, s.Fighters[1].Health);
        }

        [Test] public void Warehouse_avalanche_covers_the_ground_and_the_air()
        {
            var h = FighterPresets.Hoardencia(); Assert.AreEqual(100, h.Special.MeterCost);
            h.Special.MeterCost = 0; // the meter is not what this test is about
            foreach (bool jump in new[] { false, true })
            {
                var s = Fight(h, FighterPresets.SugaRoll(), 2300); s.Step(Buttons.Special, N);
                for (int i = 0; i < 80; i++) s.Step(N, jump && i > 22 && i < 26 ? Buttons.Up : N);
                Assert.AreEqual(630, s.Fighters[1].Health);
            }
        }

        [Test] public void Ring_jab_is_quick_and_rubber_stamp_is_slow_and_heavy()
        {
            var m = FighterPresets.MayorCashiano(); Assert.Less(m.Light.Startup * 4, m.Heavy.Startup);
            var s = Fight(m, FighterPresets.SugaRoll(), 800); s.Step(Buttons.Light, N);
            for (int i = 0; i < 40; i++) s.Step(N, N);
            Assert.AreEqual(950, s.Fighters[1].Health);
            s = Fight(m, FighterPresets.SugaRoll(), 1050); s.Step(Buttons.Heavy, N);
            for (int i = 0; i < 65; i++) s.Step(N, N);
            Assert.AreEqual(800, s.Fighters[1].Health);
        }

        [Test] public void Approved_covers_the_ground_and_the_air()
        {
            var m = FighterPresets.MayorCashiano(); Assert.AreEqual(100, m.Special.MeterCost);
            m.Special.MeterCost = 0; // the meter is not what this test is about
            foreach (bool jump in new[] { false, true })
            {
                var s = Fight(m, FighterPresets.SugaRoll(), 2400); s.Step(Buttons.Special, N);
                for (int i = 0; i < 80; i++) s.Step(N, jump && i > 22 && i < 26 ? Buttons.Up : N);
                Assert.AreEqual(600, s.Fighters[1].Health);
            }
        }

        [Test] public void Mecha_punch_hits_crouching_fighters()
        {
            foreach (var other in new[] { FighterPresets.SugaRoll(), FighterPresets.Marites(), FighterPresets.Hoardencia() })
            {
                var s = Fight(FighterPresets.LolaVolta(), other, 1200);
                s.Step(Buttons.Light, Buttons.Down);
                for (int i = 0; i < 30; i++) s.Step(N, Buttons.Down);
                Assert.Less(s.Fighters[1].Health, other.MaxHealth, other.DisplayName);
            }
        }

        [Test] public void Every_special_needs_a_full_meter()
        {
            foreach (var f in new[] { FighterPresets.SugaRoll(), FighterPresets.BoyBakal(), FighterPresets.Marites(), FighterPresets.LolaVolta(), FighterPresets.Promptita(), FighterPresets.TomasTagay(), FighterPresets.Hoardencia(), FighterPresets.MayorCashiano() })
                Assert.AreEqual(100, f.Special.MeterCost, f.DisplayName);
        }

        [Test] public void Demolition_day_needs_a_full_meter()
        {
            var s = Fight(FighterPresets.BoyBakal(), FighterPresets.SugaRoll(), 1500);
            s.Step(Buttons.Special, N); s.Step(N, N);
            Assert.IsFalse(s.Fighters[0].Attacking);
        }
    }
}
