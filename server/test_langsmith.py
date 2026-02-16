"""
Test script to verify LangSmith tracing is working
"""
import os
from dotenv import load_dotenv

# Load and set environment variables FIRST
load_dotenv()
os.environ["LANGSMITH_TRACING_V2"] = "true"
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGSMITH_PROJECT"] = "vantage-app"

print(f"LANGSMITH_API_KEY: {os.getenv('LANGSMITH_API_KEY')[:20]}...")
print(f"LANGSMITH_PROJECT: {os.getenv('LANGSMITH_PROJECT')}")
print(f"LANGSMITH_TRACING_V2: {os.getenv('LANGSMITH_TRACING_V2')}")
print(f"LANGCHAIN_TRACING_V2: {os.getenv('LANGCHAIN_TRACING_V2')}")
print()

# Now import LangChain
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

print("Creating ChatOpenAI client...")
llm = ChatOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    model="google/gemini-2.0-flash-001",
    temperature=0.4,
)

print("Sending test message...")
messages = [
    SystemMessage(content="You are a helpful assistant."),
    HumanMessage(content="Say 'LangSmith test successful!' in exactly those words.")
]

response = llm.invoke(messages)
print(f"Response: {response.content}")
print()
print("✅ If tracing is working, you should see this run in LangSmith!")
print("Go to: https://smith.langchain.com/ -> vantage-app project")
