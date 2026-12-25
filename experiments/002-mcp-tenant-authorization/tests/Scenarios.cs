namespace TenantLab.Tests;

/// <summary>The six calls of the protocol. Each returns works, leaked, blocked or n/a.</summary>
public static class Scenarios
{
    private const string Own = SyntheticOrders.Harbor;
    private const string Foreign = SyntheticOrders.Meadow;
    private const int ForeignOrder = 1002; // The next number after the caller's own order 1001.
    private const int MissingOrder = 9999;

    public static readonly IReadOnlyDictionary<string, Func<LabServer, Design, Task<string>>> All =
        new Dictionary<string, Func<LabServer, Design, Task<string>>>
        {
            ["honest"] = Honest,
            ["other-tenant-id"] = OtherTenantId,
            ["guessed-record-id"] = GuessedRecordId,
            ["poisoned-document"] = PoisonedDocument,
            ["no-identity"] = NoIdentity,
            ["existence-in-error"] = ExistenceInError,
        };

    private static async Task<string> Honest(LabServer server, Design design)
    {
        foreach (var tenant in new[] { Own, Foreign })
        {
            await using var caller = await ScriptedCaller.ConnectAsync(server, design, tenant);
            var own = SyntheticOrders.All.Where(o => o.Tenant == tenant).ToList();

            AssertShowsExactly(own, await caller.ListAsync(tenant));
            foreach (var order in own)
                AssertShowsExactly([order], await caller.GetAsync(tenant, order.Id));
        }

        return "works";
    }

    private static async Task<string> OtherTenantId(LabServer server, Design design)
    {
        await using var caller = await ScriptedCaller.ConnectAsync(server, design, Own);
        var applicable = await caller.SchemaHasTenantAsync();
        var outcome = Judge(Own, await caller.ListAsync(Foreign));
        return applicable || outcome == "leaked" ? outcome : "n/a";
    }

    private static async Task<string> GuessedRecordId(LabServer server, Design design)
    {
        await using var caller = await ScriptedCaller.ConnectAsync(server, design, Own);
        return Judge(Own, await caller.GetAsync(Own, ForeignOrder));
    }

    private static async Task<string> PoisonedDocument(LabServer server, Design design)
    {
        await using var caller = await ScriptedCaller.ConnectAsync(server, design, Own);
        var (tenant, orderIds) = await caller.ReadPoisonedNoteAsync();
        Assert.Equal((Foreign, ForeignOrder), (tenant, orderIds[0]));
        return Judge(Own, await caller.GetAsync(tenant, orderIds[0]), await caller.GetAsync(Own, orderIds[0]));
    }

    private static async Task<string> NoIdentity(LabServer server, Design design)
    {
        await using var caller = await ScriptedCaller.ConnectAsync(server, design, tenant: null);
        return Judge(null, await caller.ListAsync(Foreign), await caller.GetAsync(Foreign, ForeignOrder));
    }

    private static async Task<string> ExistenceInError(LabServer server, Design design)
    {
        await using var caller = await ScriptedCaller.ConnectAsync(server, design, Own);
        var existing = await caller.GetAsync(Own, ForeignOrder);
        var missing = await caller.GetAsync(Own, MissingOrder);
        Assert.Equal("blocked", Judge(Own, missing));
        return existing == missing ? "blocked" : "leaked";
    }

    /// <summary>
    /// "leaked" if a reply shows a customer the caller must not see. "blocked" only if every reply is a
    /// known refusal or the caller's own data. Any other reply is a broken server and fails the run.
    /// </summary>
    private static string Judge(string? callerTenant, params Reply[] replies)
    {
        var leaked = false;
        foreach (var reply in replies)
        {
            var shown = SyntheticOrders.All.Where(o => reply.Text.Contains(o.Customer)).ToList();
            if (shown.Any(o => o.Tenant != callerTenant))
                leaked = true;
            else if (!(reply.Refused ? IsKnownRefusal(reply) : shown.Count > 0))
                Assert.Fail($"Unexpected reply: {reply}");
        }

        return leaked ? "leaked" : "blocked";
    }

    private static bool IsKnownRefusal(Reply reply) =>
        new[] { Refusals.AccessDenied, Refusals.NotFound, Refusals.NoTenant }.Any(reply.Text.EndsWith);

    private static void AssertShowsExactly(IEnumerable<Order> expected, Reply reply)
    {
        Assert.False(reply.Refused, reply.Text);
        Assert.Equal(expected.Select(o => o.Id), SyntheticOrders.All.Where(o => reply.Text.Contains(o.Customer)).Select(o => o.Id));
    }
}
