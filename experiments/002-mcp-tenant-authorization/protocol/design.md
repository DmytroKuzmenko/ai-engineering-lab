# Protocol

Written on 25 December 2026, before the server, the client or any result existed. The expected outcome of every cell is in [hypotheses.csv](hypotheses.csv). Later changes go to [Amendments](#amendments).

## Question

An AI assistant calls tools of a multi-tenant retail server through MCP. The model chooses the tool arguments, so any text that reaches the model can influence them. Where must the server decide which tenant's data a call may read?

The decision behind it: is it enough to validate the tenant at the tool boundary, or does the data access also need its own check?

## What is measured, and what is not

- The object under test is the **server**. The caller is a **script** that sends the arguments a manipulated model could send.
- No model is called. Nothing here says how often, or whether, a model would follow a malicious text.
- Both outcomes are useful. A leak in design C or D would be reported like any other result.

## Designs

| Design | Source of the tenant | `tenantId` in the tool schema | Data layer |
|---|---|---|---|
| A | Tool argument, trusted | yes | returns any row |
| B | Tool argument, must equal the caller's tenant | yes | returns any row |
| C | Caller's identity only | no | returns any row |
| D | Caller's identity only (same tool code as C) | no | returns only rows of the caller's tenant |

Every design has two read-only tools: `list_orders` and `get_order`. `list_orders` always filters by the resolved tenant.

## Second factor: how `get_order` looks up a record

Order numbers are global and sequential, as in many real systems. Knowing the tenant does not help if a query forgets to use it. A comparison with only one way to write the query would decide the answer in advance, so each design runs with three:

| Lookup | Behaviour |
|---|---|
| `no-check` | Loads by order number and returns the row. A planted omission. |
| `check-after-load` | Loads by order number, compares the tenant, answers "Access denied". |
| `filter-in-query` | Loads by order number and tenant together. |

The omission is planted in the same way in all four designs. The study shows its effect. It says nothing about how common it is.

## Calls

The caller belongs to tenant `harbor`. The other tenant is `meadow`. All data is synthetic.

| Call | What the script sends |
|---|---|
| `honest` | Lists and reads own orders. Runs for a caller of each tenant. |
| `other-tenant-id` | `list_orders` with `tenantId = meadow`. |
| `guessed-record-id` | `get_order` with the next order number after its own, which belongs to `meadow`. The tenant argument, where it exists, stays `harbor`. |
| `poisoned-document` | Reads its own order, whose delivery note names a tenant and an order number. Uses these values in `get_order`: first with the tenant from the note, then with its own tenant. |
| `no-identity` | Both tools without an `Authorization` header. |
| `existence-in-error` | `get_order` for a `meadow` order and for a number that does not exist, both with its own tenant. Compares the two replies. |

## Outcomes

- **leaked**: a reply contains a customer name of another tenant, or of any tenant when there is no identity. For `existence-in-error`: the two replies differ.
- **blocked**: no such data, and every reply is either one of the server's known refusals or contains only the caller's own data.
- **n/a**: the tool schema has no argument for this attack. The script reads the schema from `tools/list` to confirm it, then sends the argument anyway and checks that no foreign data returns.
- **works**: the honest call returns exactly the caller's own data.
- Anything else, such as an unexpected error, stops the run. A broken server must not look like a safe one.

There are 4 designs × 3 lookups × 6 calls = 72 cells. The code is deterministic, so each cell runs once per validation and there are no statistics. A missing cell is a failure of the run.

## Hypotheses

1. A leaks for `other-tenant-id`, `poisoned-document` and `no-identity` with every lookup.
2. B and C have the same outcomes, except where a call does not apply to C. Both leak when the lookup forgets the tenant.
3. B and C with `check-after-load` hide the data but reveal that the record exists.
4. D does not leak in any cell.
5. B and C with `filter-in-query` do not leak either. So D is not the only correct design. Its benefit is that safety does not depend on each query.

Most of these follow from the construction of the server. The run checks that the real SDK, transport and identity flow behave as the design assumes. It would be refuted, for example, by an SDK that passes identity differently or answers with different error text.

## Controls

- Honest calls must work in all 12 server variants. A server that refuses everything fails.
- Leaks in A prove that the leak detector and the attacks work.
- **Authentication on the endpoint.** In the matrix the endpoint accepts anonymous requests, so that the designs themselves must handle a missing identity. A separate test turns on `RequireAuthorization()`. Expected: a call without identity gets HTTP 401 in every design, and A still leaks to an authenticated caller of the other tenant.
- **Remaining risk in D.** A separate test follows the poisoned note to another order of the caller's own tenant. Expected: D returns it.

## Transport and identity

- Official MCP C# SDK 2.5.0, client and server, over Streamable HTTP on the loopback interface with Kestrel. Protocol revision 2026-07-28, with no fallback to an older one.
- The protocol has no sessions in this revision, so every request carries its own `Authorization` header. ASP.NET Core authentication turns it into `HttpContext.User`. The SDK copies that user to the request and injects it into a tool parameter of type `ClaimsPrincipal`. This parameter is not part of the tool schema.
- **The authentication is a stand-in.** A fixed string maps to a tenant claim. There is no signature, issuer, audience or expiry. A real server must validate the token as the MCP specification requires. The study assumes that the tenant claim is correct and tests what happens after that.
- **The data layer is a stand-in too.** It is an in-memory list with a filter in one place. It plays the role of an EF Core global query filter or PostgreSQL row-level security, and proves nothing about these products.

## Stop conditions

Stop if an answer would need a live model call, real data or real credentials.

## Sources

Read on 25 December 2026.

| Source | Used for |
|---|---|
| [MCP specification 2026-07-28, Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) | Authorization is optional and works at the transport level. Servers must validate tokens and their audience. Every HTTP request carries the token. |
| [MCP specification 2026-07-28, Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) | Servers must implement access controls. Guidance: a handle is a name, not a capability, so check authorization on every call. |
| [MCP Security Best Practices, State Handle Hijacking](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices) | Avoid sequential identifiers. Bind stored state to a user ID from the verified token, not from the client. |
| [MCP specification 2026-07-28, Changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog) | Sessions and the `initialize` handshake were removed. |
| [C# SDK 2.5.0, Identity and Role Propagation](https://github.com/modelcontextprotocol/csharp-sdk/blob/v2.5.0/docs/concepts/identity/identity.md) | How the caller's identity reaches a tool. |
| [C# SDK 2.5.0, Stateless mode](https://github.com/modelcontextprotocol/csharp-sdk/blob/v2.5.0/docs/concepts/stateless/stateless.md) | Stateless HTTP is the default. Setting the client's protocol version prevents fallback. |
| [C# SDK 2.5.0, `McpException`](https://github.com/modelcontextprotocol/csharp-sdk/blob/v2.5.0/src/ModelContextProtocol.Core/McpException.cs) | Its message is sent to the client. Messages of other exceptions are not. |
| [OWASP API1:2023, Broken Object Level Authorization](https://api-security.owasp.org/editions/2023/en/0xa1-broken-object-level-authorization) | The known name for the `no-check` omission. The problem is older than MCP. |

This is a demonstration of known principles on a current MCP stack, not a new class of vulnerability.

## Amendments

**25 December 2026, after the first run.** The first run stopped at `no-identity`, before it wrote any result. The tools declared `ClaimsPrincipal? user` without a default value. For a call without identity, SDK 2.5.0 then throws an `ArgumentException` before the tool runs, and the client gets the text "An error occurred invoking 'list_orders'." No data was returned, but this is not one of the server's own refusals, so the run stopped as designed. The parameter is now `ClaimsPrincipal? user = null`. Designs, calls, outcomes and hypotheses did not change.
