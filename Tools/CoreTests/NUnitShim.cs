// Just enough of NUnit to run the Unity EditMode tests with `dotnet run`, with nothing to download.
using System;
using System.Linq;
using System.Reflection;

namespace NUnit.Framework
{
    [AttributeUsage(AttributeTargets.Method)] public class TestAttribute : Attribute { }

    public class AssertionException : Exception { public AssertionException(string m) : base(m) { } }

    public static class Assert
    {
        static void Check(bool ok, string text, string m) { if (!ok) throw new AssertionException(text + (m == null ? "" : " - " + m)); }
        public static void AreEqual(object a, object b, string m = null) => Check(Equals(a, b), $"expected {a}, got {b}", m);
        public static void AreNotEqual(object a, object b, string m = null) => Check(!Equals(a, b), $"did not expect {a}", m);
        public static void IsTrue(bool v, string m = null) => Check(v, "expected true", m);
        public static void IsFalse(bool v, string m = null) => Check(!v, "expected false", m);
        public static void Greater(int a, int b, string m = null) => Check(a > b, $"expected {a} > {b}", m);
        public static void Less(int a, int b, string m = null) => Check(a < b, $"expected {a} < {b}", m);
        public static void LessOrEqual(int a, int b, string m = null) => Check(a <= b, $"expected {a} <= {b}", m);
        public static T Throws<T>(Action f) where T : Exception
        {
            try { f(); } catch (T e) { return e; }
            throw new AssertionException("expected " + typeof(T).Name);
        }
    }

    static class Runner
    {
        static int Main()
        {
            int bad = 0, n = 0;
            foreach (var t in Assembly.GetExecutingAssembly().GetTypes())
                foreach (var m in t.GetMethods().Where(x => x.GetCustomAttribute<TestAttribute>() != null))
                {
                    n++;
                    try { m.Invoke(Activator.CreateInstance(t), null); Console.WriteLine("ok    " + m.Name); }
                    catch (TargetInvocationException e) { bad++; Console.WriteLine("FAIL  " + m.Name + ": " + e.InnerException.GetType().Name + " " + e.InnerException.Message); }
                }
            Console.WriteLine($"{n - bad} of {n} passed");
            return bad == 0 && n > 0 ? 0 : 1;
        }
    }
}
