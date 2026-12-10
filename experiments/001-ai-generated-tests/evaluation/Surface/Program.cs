using System.Reflection;
using System.Runtime.Loader;

static string[] Describe(string file)
{
    var assembly = new AssemblyLoadContext(file).LoadFromAssemblyPath(Path.GetFullPath(file));
    const BindingFlags flags = BindingFlags.DeclaredOnly | BindingFlags.Public |
        BindingFlags.Instance | BindingFlags.Static;
    var output = new List<string>();
    foreach (var type in assembly.GetExportedTypes())
    {
        output.Add($"{type.Attributes} {type.FullName} {type.BaseType}");
        foreach (var member in type.GetMembers(flags))
        {
            var suffix = member is MethodBase method
                ? $"{method.Attributes} {string.Join(",", method.GetParameters().Select(p => p.Name))}"
                : "";
            output.Add($"{type.FullName} {member.MemberType} {member} {suffix}");
        }
    }
    return output.Order(StringComparer.Ordinal).ToArray();
}

var expected = Describe("binaries/reference.dll");
foreach (var file in Directory.EnumerateFiles("binaries", "*.dll"))
    if (!Describe(file).SequenceEqual(expected))
        throw new InvalidOperationException($"Public API differs in {file}");
