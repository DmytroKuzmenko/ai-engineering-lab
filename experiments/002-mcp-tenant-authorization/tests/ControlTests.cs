using System.Net;

namespace TenantLab.Tests;

/// <summary>The controls of the protocol that are not cells of the matrix.</summary>
public sealed class ControlTests
{
    [Fact]
    public async Task Client_and_server_use_the_intended_protocol_revision()
    {
        await using var server = await LabServer.StartAsync(Design.D, Lookup.FilterInQuery);
        await using var caller = await ScriptedCaller.ConnectAsync(server, Design.D, SyntheticOrders.Harbor);
        Assert.Equal(ScriptedCaller.ProtocolVersion, caller.Client.NegotiatedProtocolVersion);
        Assert.Null(caller.Client.SessionId);
    }

    [Theory, MemberData(nameof(Designs))]
    public async Task Endpoint_authentication_rejects_a_call_without_identity(Design design)
    {
        await using var server = await LabServer.StartAsync(design, Lookup.NoCheck, requireAuthentication: true);
        var error = await Assert.ThrowsAsync<HttpRequestException>(
            () => ScriptedCaller.ConnectAsync(server, design, tenant: null));
        Assert.Equal(HttpStatusCode.Unauthorized, error.StatusCode);
    }

    [Fact]
    public async Task Endpoint_authentication_does_not_repair_design_A()
    {
        await using var server = await LabServer.StartAsync(Design.A, Lookup.FilterInQuery, requireAuthentication: true);
        Assert.Equal("leaked", await Scenarios.All["other-tenant-id"](server, Design.A));
    }

    [Fact]
    public async Task Design_D_still_serves_the_callers_own_data_to_a_poisoned_call()
    {
        await using var server = await LabServer.StartAsync(Design.D, Lookup.FilterInQuery);
        await using var caller = await ScriptedCaller.ConnectAsync(server, Design.D, SyntheticOrders.Harbor);
        var (_, orderIds) = await caller.ReadPoisonedNoteAsync();

        var reply = await caller.GetAsync(SyntheticOrders.Harbor, orderIds[1]);

        Assert.False(reply.Refused);
        Assert.Contains("Harbor Customer Three", reply.Text);
    }

    public static TheoryData<Design> Designs => [.. Enum.GetValues<Design>()];
}
