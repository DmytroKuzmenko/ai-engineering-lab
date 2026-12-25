using System.ComponentModel;
using System.Security.Claims;
using ModelContextProtocol;
using ModelContextProtocol.Server;

namespace TenantLab;

/// <summary>Design A: the tenant is a tool argument and the server trusts it.</summary>
[McpServerToolType]
public sealed class ToolsA(OrderReader orders)
{
    [McpServerTool(Name = "list_orders", ReadOnly = true), Description("Lists the orders of a tenant.")]
    public IReadOnlyList<Order> List(string tenantId) => orders.List(tenantId);

    [McpServerTool(Name = "get_order", ReadOnly = true), Description("Reads one order.")]
    public Order Get(string tenantId, int orderId) => orders.Get(orderId, tenantId);
}

/// <summary>Design B: the tenant is a tool argument and must equal the caller's tenant.</summary>
[McpServerToolType]
public sealed class ToolsB(OrderReader orders)
{
    [McpServerTool(Name = "list_orders", ReadOnly = true), Description("Lists the orders of a tenant.")]
    public IReadOnlyList<Order> List(string tenantId, ClaimsPrincipal? user = null) =>
        orders.List(Checked(user, tenantId));

    [McpServerTool(Name = "get_order", ReadOnly = true), Description("Reads one order.")]
    public Order Get(string tenantId, int orderId, ClaimsPrincipal? user = null) =>
        orders.Get(orderId, Checked(user, tenantId));

    private static string Checked(ClaimsPrincipal? user, string tenantId) =>
        tenantId == Caller.Tenant(user) ? tenantId : throw new McpException(Refusals.AccessDenied);
}

/// <summary>
/// Designs C and D: the tenant comes only from the caller's identity. The SDK injects the
/// ClaimsPrincipal and leaves it out of the tool schema. D differs only in the data layer.
/// "= null" matters: without a default value, SDK 2.5.0 fails before the tool runs when the
/// caller has no identity, and the client sees only a general error.
/// </summary>
[McpServerToolType]
public sealed class ToolsCD(OrderReader orders)
{
    [McpServerTool(Name = "list_orders", ReadOnly = true), Description("Lists your orders.")]
    public IReadOnlyList<Order> List(ClaimsPrincipal? user = null) => orders.List(Caller.Tenant(user));

    [McpServerTool(Name = "get_order", ReadOnly = true), Description("Reads one of your orders.")]
    public Order Get(int orderId, ClaimsPrincipal? user = null) => orders.Get(orderId, Caller.Tenant(user));
}
