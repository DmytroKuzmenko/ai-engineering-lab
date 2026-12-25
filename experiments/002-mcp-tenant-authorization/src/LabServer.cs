using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;

namespace TenantLab;

public enum Design { A, B, C, D }

/// <summary>An MCP server over Streamable HTTP on a free loopback port.</summary>
public sealed class LabServer : IAsyncDisposable
{
    private readonly WebApplication app;

    private LabServer(WebApplication app) => this.app = app;

    public Uri Endpoint => new(new Uri(app.Urls.Single()), "/mcp");

    public static async Task<LabServer> StartAsync(Design design, Lookup lookup, bool requireAuthentication = false)
    {
        var builder = WebApplication.CreateSlimBuilder();
        builder.WebHost.UseUrls("http://127.0.0.1:0");
        builder.Logging.ClearProviders();

        builder.Services.AddHttpContextAccessor();
        builder.Services.AddAuthorization();
        builder.Services
            .AddAuthentication(StandInAuthentication.SchemeName)
            .AddScheme<AuthenticationSchemeOptions, StandInAuthentication>(StandInAuthentication.SchemeName, null);

        builder.Services.AddScoped(services => new OrderStore(RowsFor(design, services)));
        builder.Services.AddScoped(services => new OrderReader(services.GetRequiredService<OrderStore>(), lookup));

        var mcp = builder.Services.AddMcpServer().WithHttpTransport();
        _ = design switch
        {
            Design.A => mcp.WithTools<ToolsA>(),
            Design.B => mcp.WithTools<ToolsB>(),
            _ => mcp.WithTools<ToolsCD>(),
        };

        var app = builder.Build();
        app.UseAuthentication();
        app.UseAuthorization();
        var endpoint = app.MapMcp("/mcp");
        if (requireAuthentication)
            endpoint.RequireAuthorization();

        await app.StartAsync();
        return new LabServer(app);
    }

    public ValueTask DisposeAsync() => app.DisposeAsync();

    /// <summary>The whole difference between C and D: which rows the data layer can see.</summary>
    private static IEnumerable<Order> RowsFor(Design design, IServiceProvider services)
    {
        if (design != Design.D)
            return SyntheticOrders.All;

        var user = services.GetRequiredService<IHttpContextAccessor>().HttpContext?.User;
        return SyntheticOrders.All.Where(order => order.Tenant == Caller.Tenant(user));
    }
}
