# Architecture

Browser UI → FastAPI chat (SSE) → Gemini function calling loop → authenticated Streamable HTTP MCP client → /mcp → commerce services → Supabase PostgreSQL.

External MCP clients use the same /mcp endpoint and service functions. Every tool is run under the bearer token's verified user identity; user IDs are not accepted as tool arguments.

The LLM proposes operations. Deterministic backend code checks diet, declared allergens, restaurant opening status and checkout budget. Catalogue descriptions are omitted from results. The Genie orchestrator does not expose placement or cancellation to Gemini. It stores a pending preview and only executes placement after an explicit new approval message. High-value checkout needs a second approval. Confirmation records are user-bound, cart-version-bound, single-use, five-minute TTL, and checked in a transaction; final checkout revalidates the cart.

Genie keeps per-user conversation and pending approval state in process memory for the demo (one Uvicorn worker); restart clears conversation state, not database orders/cart. Request-level constraints use a deterministic parser plus LLM interpretation; the profile is the backend's authority. SSE transmits tool start/end, cart updates, final replies and separate order status changes. Final replies are buffered model responses, not token-by-token LLM streaming. ETA is prep minutes + straight-line distance at simulated 20 km/h, with city-centre fallback.

Group invitations are random UUID links. Members join authenticated, manage only their own items, and must share the host city. Group items are checked against both the participant and host profile. Host-only transfer moves the shared items into an empty personal cart, where ordinary preview/approval/checkout applies. No real payment or delivery occurs.

Voice recognition/synthesis uses browser APIs (support varies). Time suggestions use IST; weather comes from Open-Meteo when available and falls back to time of day. Past-order preferences use the authenticated list_orders MCP tool.

Known limitations: demo authentication autoconfirms signup emails; production needs email verification, abuse/rate limiting, persistent chat/approval state, road-network ETA, audited allergy/cross-contamination data, security/load testing, and deployment-specific MCP host configuration. For actual allergy safety, restaurant verification is necessary.
