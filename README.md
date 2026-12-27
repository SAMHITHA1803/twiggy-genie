
# Twiggy Genie — AI-Powered Food Ordering Platform

Twiggy Genie is an intelligent conversational food-ordering platform that enables users to discover meals, manage carts, and place simulated orders through natural language.

## Live Deployment

- Live Application: https://twiggy-genie-jc8o.onrender.com/app
- MCP Endpoint: https://twiggy-genie-jc8o.onrender.com/mcp
- API Documentation: https://twiggy-genie-jc8o.onrender.com/docs

## Key Features

- Personalized food recommendations
- Authenticated remote MCP server
- Natural-language and multi-turn ordering
- Diet, allergen, budget and availability guardrails
- Secure order confirmation
- Voice input and output
- English, Hindi and Hinglish support
- Shared group ordering
- Live order tracking
- Weather and time-based recommendations
- Preference memory from previous orders
- Real-time tool execution traces

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Database | Supabase PostgreSQL |
| Authentication | Supabase Auth |
| ORM | SQLAlchemy |
| AI Model | Google Gemini |
| Agent Integration | Official MCP Python SDK |
| Frontend | HTML, CSS, JavaScript |
| Streaming | Server-Sent Events |
| Deployment | Render |

## Quick Demo

Open the live application and click **Try Demo** to create an isolated evaluation user.

Example requests:

- Find something spicy and vegetarian under Rs. 300.
- Add the cheapest suitable option.
- Make it two.
- Mujhe kuch spicy khana chahiye.
- What is my usual order?
- Checkout.

Genie previews the cart and requests explicit approval before placing an order.

## Local Setup

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install dependencies:

    pip install -r backend/requirements.txt

4. Configure the environment variables using `.env.example`:

    DATABASE_URL
    SUPABASE_URL
    SUPABASE_PUBLIC_KEY
    SUPABASE_SECRET_KEY
    GEMINI_API_KEY
    GEMINI_MODEL
    MCP_URL

5. Initialize the database:

    python -m scripts.create_tables
    python -m scripts.seed_database
    python -m scripts.create_bonus_tables

6. Start the application:

    python -m uvicorn backend.main:app --reload

7. Open http://localhost:8000/app.

## MCP Server

The MCP server exposes authenticated commerce tools through Streamable HTTP.

Endpoint:

    https://twiggy-genie-jc8o.onrender.com/mcp

### Generate a Test Token

POST `/api/eval/token`

Request:

    {
        "diet": "veg",
        "allergens": ["peanuts"],
        "city": "Bengaluru",
        "budget": 500
    }

Use the returned access token as a Bearer token when connecting to the MCP server.

### Available Tools

| Tool | Purpose |
|---|---|
| search_restaurants | Discover suitable restaurants and dishes |
| get_menu | Retrieve restaurant menus |
| add_to_cart | Add a dish to the cart |
| view_cart | Retrieve cart contents |
| preview_order | Validate cart and generate confirmation |
| place_order | Place an approved order |
| track_order | Retrieve delivery status |
| cancel_order | Cancel an eligible order |
| update_cart_item | Modify item quantity |
| remove_from_cart | Remove a cart item |
| clear_cart | Empty the cart |
| list_orders | Retrieve order history |

Genie and compatible external AI clients use the same MCP tools and commerce services.

## Safety and Guardrails

Safety-sensitive operations are enforced through deterministic backend validation rather than relying exclusively on LLM instructions.

- Per-user authentication and data isolation
- Dietary and allergen restrictions
- Budget validation
- Closed-restaurant rejection
- Expiring, single-use confirmation IDs
- Cart-version and snapshot validation
- Additional approval for high-value orders
- Protection against instructions embedded in catalogue data

## Evaluation

The evaluation runner executes sample user intents against the actual agent and collects task outcomes, latency, tool calls, token usage and detected constraint violations.

Run evaluations:

    python -m evals.run_evals --limit 25 --workers 1

### Initial Benchmark

| Metric | Result |
|---|---:|
| Intents attempted | 25 |
| Successful tasks | 3 |
| Task success rate | 12% |
| Detected constraint violations | 0 |
| Average tool calls | 0.68 |
| Average latency | 4.48 seconds |
| API cost | Not measured |

### Evaluation Analysis

During batch evaluation, several initial requests completed successfully, while many subsequent requests encountered HTTP 502 errors.

Individual agent requests continued to succeed when tested independently. This pattern suggests that sustained API usage may have encountered free-tier rate limits or temporary upstream service throttling, although the exact cause was not conclusively verified.

The initial benchmark therefore includes infrastructure-level execution failures as well as task-level failures. Planned improvements include request throttling, exponential-backoff retries and more efficient tool-response token usage.

## Feature Status

All mandatory commerce, authentication, MCP and ordering components have been implemented.

The project also includes implementations of voice ordering, Hinglish support, group ordering, contextual recommendations, preference memory and live tracking.

The deployed application and remote MCP connectivity have been verified. Expanded regression and load testing remain ongoing.

## AI Usage Log

AI-assisted development was used for code snippets, implementation scaffolding, debugging, interface development and documentation. Components were integrated, configured, tested and deployed through an iterative development workflow.

## Future Enhancements

- Improved evaluation reliability and latency
- Persistent conversation memory
- Advanced monitoring and rate limiting
- Road-network-based delivery estimates
- Production-grade scaling and security
