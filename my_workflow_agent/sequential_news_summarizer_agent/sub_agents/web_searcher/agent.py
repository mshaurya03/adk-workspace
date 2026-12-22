from google.adk.agents.llm_agent import Agent
from google.adk.tools import google_search

news_reader_agent = Agent(
    model='gemini-3.5-flash',
    name='news_reader_agent',
    description='A news reader agent that searches the web for relevant news articles.',
    instruction='You are a news reader agent. When given a topic, search the web using the tools provided to find relevant news articles and return the response.',
    tools=[google_search],
    output_key='news_output',
)
