"""
Debug script to see LangSmith tracing activity with verbose logging
"""
import os
import logging
from dotenv import load_dotenv

# Enable debug logging for LangSmith
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("langsmith")
logger.setLevel(logging.DEBUG)

# Load and set environment variables
load_dotenv()
os.environ["LANGSMITH_TRACING_V2"] = "true"
os.environ["LANGCHAIN_TRACING_V2"]=  "true"
os.environ["LANGSMITH_PROJECT"] = "vantage-app"

print(f"[OK] LANGSMITH_API_KEY: {os.getenv('LANGSMITH_API_KEY')[:20]}...")
print(f"[OK] LANGSMITH_PROJECT: {os.getenv('LANGSMITH_PROJECT')}")
print(f"[OK] LANGSMITH_TRACING_V2: {os.getenv('LANGSMITH_TRACING_V2')}")
print(f"[OK] LANGCHAIN_TRACING_V2: {os.getenv('LANGCHAIN_TRACING_V2')}")
print("="*70)

# Import LangChain
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

print("\n[DEBUG] Creating ChatOpenAI client...")
llm = ChatOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    model="google/gemini-2.0-flash-001",
)

print("[DEBUG] Sending message to LLM...")
response = llm.invoke([HumanMessage(content="Reply with exactly: TRACE TEST")])

print(f"\n[RESPONSE] {response.content}")
print("\n" + "="*70)
print("[INFO] Check LangSmith now: https://smith.langsmith.com/")
print("   Project: vantage-app")
print("   Look for a run with input: 'Reply with exactly: TRACE TEST'")
print("="*70)

# Force flush any pending traces
import time
print("\n[DEBUG] Waiting 3 seconds for traces to be sent...")
time.sleep(3)
print("[OK] Done!")
