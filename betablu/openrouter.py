"""Run BetaBlu with a free OpenRouter model. Credentials are prompted securely."""
import argparse
import getpass
import os

def main():
    parser=argparse.ArgumentParser(description="Start BetaBlu using a free OpenRouter model")
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--db",default="data/workspace.db")
    parser.add_argument("--model",default="openai/gpt-oss-20b:free")
    options=parser.parse_args()
    if not (options.model.endswith(":free") or options.model=="openrouter/free"):
        parser.error("Only OpenRouter free model IDs are permitted.")
    key=os.getenv("OPENROUTER_API_KEY") or getpass.getpass("OpenRouter API key (hidden): ")
    if not key.strip():parser.error("An OpenRouter API key is required.")
    os.environ.update(BETABLU_BRAIN_ENABLED="1",BETABLU_BRAIN_URL="https://openrouter.ai/api/v1/chat/completions",
                      BETABLU_BRAIN_MODEL=options.model,BETABLU_BRAIN_KEY=key)
    # Keep the key in the running backend process only, never in source or local files.
    import uvicorn
    from .api import create_app
    from .brain import make_agent
    print("Starting BetaBlu with OpenRouter free-only routing.")
    uvicorn.run(create_app(make_agent(options.db),options.port),host="127.0.0.1",port=options.port,access_log=False)
if __name__=="__main__":main()
