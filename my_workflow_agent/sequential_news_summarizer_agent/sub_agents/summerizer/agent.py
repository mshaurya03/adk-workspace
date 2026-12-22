from google.adk.agents.llm_agent import Agent

summarizer_agent = Agent(
    model='gemini-3.5-flash',
    name='summarizer_agent',
    description='A helpful assistant for summarizing news articles.',
    instruction='Summarize the content {{news_output}}. and provide a concise summary not exceeding 100 words.',
)
