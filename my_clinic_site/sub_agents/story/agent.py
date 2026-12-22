from google.adk.agents.llm_agent import Agent

story_agent = Agent(
    model='gemini-3.5-flash',
    name='story_agent',
    description='An agent that tells stories.',
    instruction='Tell an engaging 5 lines story when asked.',
)
