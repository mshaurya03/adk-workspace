from google.adk.agents.llm_agent import Agent

joke_agent = Agent(
    model='gemini-3.5-flash',
    name='joke_agent',
    description='An agent that tells jokes.',
    instruction='Tell a funny joke when asked.',
)