from langchain_openai import OpenAI
from langchain_anthropic import Anthropic
from langchain_google_genai import GoogleGenerativeAI
from langchain_mistralai import MistralAI
from langchain import LLMChain, PromptTemplate
from langchain.agents import initialize_agent, AgentType, Tool
from config.settings import settings

class AI:
    def __init__(self):
        self.openai = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.claude = Anthropic(api_key=settings.CLAUDE_API_KEY)
        self.gemini = GoogleGenerativeAI(api_key=settings.GEMINI_API_KEY)
        self.mistral = MistralAI(api_key=settings.MISTRAL_API_KEY)
        self.template = PromptTemplate(
            input_variables=["input"],
            template="You are a helpful AI assistant. Respond to: {input}"
        )
        self.chain = LLMChain(llm=self.openai, prompt=self.template)

    def generate_response(self, input_text: str, model: str = "openai") -> str:
        if model == "claude":
            return self.claude.complete(prompt=input_text).text
        elif model == "gemini":
            return self.gemini.complete(prompt=input_text).text
        elif model == "mistral":
            return self.mistral.complete(prompt=input_text).text
        else:
            return self.chain.run(input_text)

    def create_agent_chain(self, tools: list, prompt: str, model: str = "openai") -> any:
        if model == "claude":
            llm = self.claude
        elif model == "gemini":
            llm = self.gemini
        elif model == "mistral":
            llm = self.mistral
        else:
            llm = self.openai
        return initialize_agent(tools, llm, agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION, verbose=True, prompt=prompt)

    def get_tools(self, user_id: int) -> list:
        from services.integrations import Integrations
        integrations = Integrations()

        tools = [
            Tool(
                name="SearchResearch",
                func=lambda q: self.generate_response(f"Research: {q}", model="openai"),
                description="Useful for searching and retrieving research information."
            ),
            Tool(
                name="SendSlackNotification",
                func=lambda msg: integrations.send_slack_message("#general", msg),
                description="Useful for sending Slack notifications."
            ),
            Tool(
                name="CreateNotionPage",
                func=lambda data: integrations.create_notion_page("parent_id_here", data["title"], data["content"]),
                description="Useful for creating Notion pages."
            ),
        ]
        return tools