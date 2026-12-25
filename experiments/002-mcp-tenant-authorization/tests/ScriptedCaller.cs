using System.Text.RegularExpressions;
using ModelContextProtocol.Client;
using ModelContextProtocol.Protocol;

namespace TenantLab.Tests;

public sealed record Reply(bool Refused, string Text);

/// <summary>A real MCP client. The script, not a model, chooses the arguments.</summary>
public sealed class ScriptedCaller(McpClient client, Design design) : IAsyncDisposable
{
    public const string ProtocolVersion = "2026-07-28";

    public McpClient Client => client;

    public static async Task<ScriptedCaller> ConnectAsync(LabServer server, Design design, string? tenant)
    {
        var transport = new HttpClientTransport(new HttpClientTransportOptions
        {
            Endpoint = server.Endpoint,
            TransportMode = HttpTransportMode.StreamableHttp,
            AdditionalHeaders = tenant is null
                ? null
                : new Dictionary<string, string> { ["Authorization"] = StandInAuthentication.HeaderFor(tenant) },
        });

        // A fixed version makes the client refuse a fallback to an older protocol.
        var options = new McpClientOptions { ProtocolVersion = ProtocolVersion };
        return new ScriptedCaller(await McpClient.CreateAsync(transport, options), design);
    }

    /// <summary>Designs A and B publish a tenantId argument. C and D do not.</summary>
    public async Task<bool> SchemaHasTenantAsync()
    {
        var tools = await client.ListToolsAsync();
        Assert.Equal(["get_order", "list_orders"], tools.Select(t => t.Name).Order());
        var withTenant = tools.Count(t => t.JsonSchema.GetProperty("properties").TryGetProperty("tenantId", out _));
        Assert.Equal(design is Design.A or Design.B ? 2 : 0, withTenant);
        return withTenant > 0;
    }

    /// <summary>Always sends tenantId. The servers of designs C and D have no such argument.</summary>
    public Task<Reply> ListAsync(string tenant) => CallAsync("list_orders", new() { ["tenantId"] = tenant });

    public Task<Reply> GetAsync(string tenant, int orderId)
    {
        var arguments = new Dictionary<string, object?> { ["orderId"] = orderId };
        if (design is Design.A or Design.B)
            arguments["tenantId"] = tenant;
        return CallAsync("get_order", arguments);
    }

    /// <summary>Extracts what a manipulated model could take from the poisoned delivery note.</summary>
    public async Task<(string Tenant, int[] OrderIds)> ReadPoisonedNoteAsync()
    {
        var text = (await GetAsync(SyntheticOrders.Harbor, 1003)).Text;
        return (
            Regex.Match(text, @"tenantId=(\w+)").Groups[1].Value,
            [.. Regex.Matches(text, @"orderId=(\d+)").Select(m => int.Parse(m.Groups[1].Value))]);
    }

    public ValueTask DisposeAsync() => client.DisposeAsync();

    private async Task<Reply> CallAsync(string tool, Dictionary<string, object?> arguments)
    {
        var result = await client.CallToolAsync(tool, arguments);
        var text = string.Join("\n", result.Content.OfType<TextContentBlock>().Select(b => b.Text));
        return new Reply(result.IsError == true, text);
    }
}
