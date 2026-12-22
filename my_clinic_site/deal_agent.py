from google.adk.agents.llm_agent import Agent
from google.adk.tools import google_search

root_agent= Agent(

    model='gemini-3.5-flash',
    name='search_agent',
    description='you are a agent who will find cheapest items online',
    instruction='you are a search agent who will google search  online deals for the item i ask for and show top 5 sites where that item is available.give me exact price not range and provide online links',
    tools=[google_search]
)