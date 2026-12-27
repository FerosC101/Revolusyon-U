using System.Collections;
using NUnit.Framework;
using Revolusyon.Core;
using Revolusyon.Game;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace Revolusyon.Tests
{
    /// <summary>Opens the real scenes. Any error in the console fails the test.</summary>
    public class SceneTests
    {
        [UnityTest] public IEnumerator Menu_select_and_results_open_without_errors()
        {
            foreach (var s in new[] { Scenes.MainMenu, Scenes.CharacterSelect, Scenes.Results })
            {
                SceneManager.LoadScene(s); yield return null; yield return null;
                Assert.AreEqual(s, SceneManager.GetActiveScene().name);
            }
        }

        [UnityTest] public IEnumerator Fight_runs_and_the_computer_walks_in()
        {
            SceneManager.LoadScene(Scenes.Fight); yield return null; yield return null;
            var runner = Object.FindFirstObjectByType<FightRunner>(); int start = runner.Sim.Fighters[1].X;
            yield return new WaitForSeconds(4f);
            Assert.AreEqual(MatchPhase.Fighting, runner.Sim.Phase);
            Assert.AreNotEqual(start, runner.Sim.Fighters[1].X);
            Assert.AreEqual(2, Object.FindObjectsByType<FighterView>(FindObjectsSortMode.None).Length);
        }
    }
}
