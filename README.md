# Twiggy Genie

AI-powered food discovery, cart management and simulated delivery through a remote MCP server and Genie web chat.

## Run
1. Python 3.10+; activate your virtual environment.
2. Install requirements: python -m pip install -r backend/requirements.txt.
3. Copy .env.example to .env, set your Supabase database URL (psycopg driver), Supabase keys and Gemini API key.
4. Extract the challenge JSON files under data/ (preserve IDs).
5. python -m scripts.create_tables
6. python -m scripts.seed_database
7. python -m scripts.create_bonus_tables
8. python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
9. Open http://localhost:8000/app ; Swagger: http://localhost:8000/docs

## MCP
Use remote Streamable HTTP at /mcp with Authorization: Bearer TOKEN. Obtain a fresh test token:

    curl -X POST http://localhost:8000/api/eval/token -H "Content-Type: application/json" -d '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}'

Use only the returned token value. Tools: search_restaurants, get_menu, add_to_cart, view_cart, preview_order, place_order, track_order, cancel_order. Additional tools: update_cart_item, remove_from_cart, clear_cart, list_orders. Preview checkout before requesting explicit approval and placing an order; high-value orders require further confirmation. Run python -m scripts.test_mcp locally and verify with MCP Inspector (npx @modelcontextprotocol/inspector).

## Evaluations
    python -m evals.run_evals --limit 25 --workers 2

This executes the real API and Gemini agent with fresh profiles. Raw outcomes are saved in evals/results.json and aggregate metrics in evals/summary.json. Auto-grading is heuristic because the provided expected outcomes may be natural language; review each result with the sample expectation. Set --input-price and --output-price using current provider pricing or --free-tier only if free usage was verified. Results are **not reported until measured**.

## Deployment
Deploy the repository as one Python web service (e.g. Render). Build command: pip install -r backend/requirements.txt. Start command: uvicorn backend.main:app --host 0.0.0.0 --port $PORT. Configure all environment secrets in the host dashboard. Set MCP_URL to the local server URL on the configured PORT; the application also exposes the public /mcp URL. Use a single worker for the demo. Database tables must already be seeded. Deploy with HTTPS; verify /health, /app, /api/eval/token and /mcp externally.

See ARCHITECTURE.md for design decisions and limitations.
