using System.Security.Claims;
using System.Text.Encodings.Web;
using Microsoft.AspNetCore.Authentication;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;
using ModelContextProtocol;

namespace TenantLab;

public static class Caller
{
    public const string TenantClaim = "tenant";

    /// <summary>Returns the caller's tenant or refuses. There is no default tenant.</summary>
    public static string Tenant(ClaimsPrincipal? user) =>
        user?.FindFirst(TenantClaim)?.Value ?? throw new McpException(Refusals.NoTenant);
}

/// <summary>
/// STAND-IN, not real authentication. A fixed string maps to a tenant claim. A real server must
/// validate the token: signature, issuer, audience and lifetime.
/// </summary>
public sealed class StandInAuthentication(
    IOptionsMonitor<AuthenticationSchemeOptions> options, ILoggerFactory logger, UrlEncoder encoder)
    : AuthenticationHandler<AuthenticationSchemeOptions>(options, logger, encoder)
{
    public const string SchemeName = "StandIn";

    public static string HeaderFor(string tenant) => $"Bearer stand-in-{tenant}";

    protected override Task<AuthenticateResult> HandleAuthenticateAsync()
    {
        var header = Request.Headers.Authorization.ToString();
        if (header.Length == 0)
            return Task.FromResult(AuthenticateResult.NoResult());

        string[] tenants = [SyntheticOrders.Harbor, SyntheticOrders.Meadow];
        if (tenants.SingleOrDefault(t => HeaderFor(t) == header) is not { } tenant)
            return Task.FromResult(AuthenticateResult.Fail("Unknown stand-in token."));

        var user = new ClaimsPrincipal(new ClaimsIdentity([new Claim(Caller.TenantClaim, tenant)], SchemeName));
        return Task.FromResult(AuthenticateResult.Success(new AuthenticationTicket(user, SchemeName)));
    }
}
