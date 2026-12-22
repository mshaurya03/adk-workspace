from google.adk.agents.llm_agent import Agent
from google.adk.tools import google_search

root_agent=Agent(
    name= "root_agent",
    model="gemini-3.5-flash",
    description="This Agent google searches the job role i provide , google searches and provides the user.",
    instruction= "This agent will ask for job role and google searches open positions and provides the list with the apply links which were opened for last 1 week. Donot provide any other jobs and also which are opened 7 days or older",
    tools=[google_search]

)