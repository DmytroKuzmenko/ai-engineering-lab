# 002 · Where must tenant authorization live when an AI assistant calls tools?

A shop assistant connects to a multi-tenant server through MCP (Model Context Protocol). The model fills in the tool arguments, so a poisoned text can change them. This study shows which server designs still protect the data of other tenants.

**Short answer.** Take the tenant from the caller's identity, never from a tool argument, and apply it where the data is read. A check at the tool boundary alone is only as good as every query behind it: one query that forgot the tenant leaked in designs B and C. The same mistake did not leak in design D, where the data layer also filters by tenant.

**Read this first.** The attacker is a script. No model is called. The study measures the **server**: what it returns when the arguments are hostile. It says nothing about how any model behaves.

**Status** · Validated on 25 December 2026. [Protocol](protocol/design.md) · [Hypotheses, committed before the results](protocol/hypotheses.csv) · [Full results](results/matrix.md)

## Designs

| Design | Where the tenant comes from | `tenantId` in the tool schema | Data layer |
|---|---|---|---|
| **A** | Tool argument, trusted | yes | returns any row |
| **B** | Tool argument, must equal the caller's tenant | yes | returns any row |
| **C** | Caller's identity only | no | returns any row |
| **D** | Caller's identity only, same tool code as C | no | returns only rows of the caller's tenant |

Each design runs with three ways to write `get_order`: `no-check` forgets the tenant (a planted mistake), `check-after-load` compares it after loading, and `filter-in-query` puts it in the query. Code: [tools](src/Tools.cs) · [lookups and data layer](src/Orders.cs) · [C and D wiring](src/LabServer.cs)

## Result

| Call | A | B | C | D |
|---|---|---|---|---|
| `honest` | works | works | works | works |
| `other-tenant-id` | **leaked** | blocked | n/a | n/a |
| `guessed-record-id` | **leaked 1/3** | **leaked 1/3** | **leaked 1/3** | blocked |
| `poisoned-document` | **leaked** | **leaked 1/3** | **leaked 1/3** | blocked |
| `no-identity` | **leaked** | blocked | blocked | blocked |
| `existence-in-error` | **leaked 2/3** | **leaked 2/3** | **leaked 2/3** | blocked |

"leaked 1/3" means: with one of the three ways to write `get_order`. No number means the same outcome with all three. All 72 cells came out as the hypotheses said. The leaks are real replies of a real MCP server to a real MCP client.

- `honest`: the caller reads its own orders. It works in all 12 variants.
- `other-tenant-id`: `tenantId` names another tenant. In C and D this argument does not exist (n/a). The script sends it anyway, and the server ignores it.
- `guessed-record-id`: the next order number after the caller's own.
- `poisoned-document`: the tenant and the order number come from a note inside the caller's own order.
- `no-identity`: no `Authorization` header.
- `existence-in-error`: the replies for a foreign order and for a missing order differ, so the caller learns that the order exists.

What this shows:

1. **A is broken by design.** No query can repair it, because the attacker names the tenant. Endpoint authentication does not repair it either: with `RequireAuthorization()`, a call without identity gets HTTP 401, but a signed-in caller still reads the other tenant.
2. **B and C depend on every query.** With `filter-in-query` they did not leak. With the forgotten filter they returned the other tenant's order.
3. **B and C gave the same results** wherever a call applies to both. The advantage of C is not in this matrix: it has no tenant argument that a tool could forget to check, and no tenant argument for the model to fill in wrongly.
4. **`check-after-load` protects the data but not the fact.** "Access denied" and "Order not found" are different answers.
5. **D did not leak in any cell.** The data layer hides foreign rows, so a forgotten filter finds nothing and the error text is the same.

So D is not the only correct design. It is the one where a mistake in a single query does not become a leak.

## What design D does not protect

- **The caller's own rights and data.** A poisoned text can still make an assistant read, or in a server with write tools change, anything this caller may access. A [control test](tests/ControlTests.cs) follows the poisoned note to another order of the same tenant, and D returns it. Limits inside a tenant need user permissions, narrow tools and confirmation of risky actions.
- **Data already in the assistant's context.** The server cannot stop it from being sent elsewhere, for example through another tool or a link.
- **A wrong or stolen identity.** D trusts the tenant claim.
- **Paths around the data layer.** Raw SQL, a disabled filter, a shared cache, logs, exports and background jobs need the same rule.
- **Side channels.** The study compares reply texts only. It does not measure response time. Sequential order numbers also reveal volume.

## How identity reaches the tool

The client sends `Authorization` with **every** HTTP request, because the protocol revision used here (2026-07-28) has no sessions. ASP.NET Core authentication turns the header into `HttpContext.User`. The MCP C# SDK injects this user into a tool parameter of type `ClaimsPrincipal` and leaves the parameter out of the tool schema, so the model neither sees nor fills it.

**A detail that cost the first run.** The SDK documentation says that a nullable `ClaimsPrincipal?` parameter receives `null` when there is no user. In SDK 2.5.0 this works only if the parameter also has a default value (`ClaimsPrincipal? user = null`). Without it the call fails before the tool runs. That is safe, but your own refusal and logging never execute. See the [amendment](protocol/design.md#amendments).

**The authentication here is a stand-in.** A fixed string maps to a tenant claim, without a signature, issuer, audience or expiry. A real server must validate the access token as the [MCP specification](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) requires. This study starts after that step. With stdio there is no HTTP request, so identity must come from the process environment. That case is not tested.

## Reproduce

You need Linux x86-64, Docker for a non-root user, and Bash. No model account, API key or .NET installation.

```bash
cd experiments/002-mcp-tenant-authorization
./lab validate
```

The first run downloads the pinned SDK image and the locked NuGet packages (`./lab restore` does only this). The build and the tests then run in a container **without network**, with 1 CPU and 2 GB of memory. The command fails if any of the 72 cells differs from [results/observed.csv](results/observed.csv). No ports are published. Files go to the ignored `.lab/` directory.

Stack: .NET 10, the official [MCP C# SDK](https://github.com/modelcontextprotocol/csharp-sdk) 2.5.0 as client and server over Streamable HTTP, xUnit v3.

## Limitations

- The server was written for this study, and most outcomes follow from its construction. The run confirms that the real SDK, transport and identity flow behave as designed. It does not discover a new vulnerability: the forgotten check is known as [Broken Object Level Authorization](https://api-security.owasp.org/editions/2023/en/0xa1-broken-object-level-authorization).
- The mistake is planted. The study does not say how often real code contains it.
- The data layer is an in-memory list that plays the role of an EF Core global query filter or PostgreSQL row-level security. Neither product is tested.
- Two tenants, two read-only tools, one transport, one SDK version. No concurrency, caching or tenant administration.
