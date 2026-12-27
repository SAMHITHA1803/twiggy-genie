import os
from dotenv import load_dotenv
from google import genai
load_dotenv()
GEMINI_API_KEY=os.getenv("GEMINI_API_KEY")
GEMINI_MODEL=os.getenv("GEMINI_MODEL","gemini-2.5-flash")
MCP_URL=os.getenv("MCP_URL",f"http://127.0.0.1:{os.getenv('PORT','8000')}/mcp")
MAX_TOOL_CALLS=10
def get_gemini_client():
    if not GEMINI_API_KEY: raise RuntimeError("GEMINI_API_KEY is missing")
    return genai.Client(api_key=GEMINI_API_KEY)
