"""Launch the agent with a Groq account that has Free-plan access."""
import argparse
import getpass
import os

def main():
    p=argparse.ArgumentParser(description="Start BetaBlu using Groq GPT-OSS")
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--db",default="data/workspace.db")
    p.add_argument("--model",choices=["openai/gpt-oss-120b","openai/gpt-oss-20b"],default="openai/gpt-oss-120b")
    args=p.parse_args()
    key=os.getenv("GROQ_API_KEY") or getpass.getpass("Groq API key (hidden): ")
    if not key.strip():p.error("A Groq API key is required.")
    os.environ.update(BETABLU_BRAIN_ENABLED="1",
        BETABLU_BRAIN_URL="https://api.groq.com/openai/v1/chat/completions",
        BETABLU_BRAIN_MODEL=args.model,BETABLU_BRAIN_KEY=key)
    import uvicorn
    from .api import create_app
    from .brain import make_agent
    print("Starting BetaBlu via Groq. Stay on the Free plan to avoid usage charges.")
    uvicorn.run(create_app(make_agent(args.db),args.port),host="127.0.0.1",port=args.port,access_log=False)

if __name__=="__main__":main()
