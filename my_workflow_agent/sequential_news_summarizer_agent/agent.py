from google.adk.agents.llm_agent import SequentialAgent
from .sub_agents.web_searcher import news_reader_agent
from .sub_agents.summerizer import summarizer_agent

root_agent = SequentialAgent(
   # model='gemini-3.5-flash',
    name='news_summarizer_agent',
    description='A helpful assistant for summarizing news articles.',
    instruction='You are a news summarizer agent. First, use the news reader agent to gather relevant news articles, then use the summarizer agent to provide concise summaries of the articles.',
    sub_agents=[news_reader_agent, summarizer_agent],
)
