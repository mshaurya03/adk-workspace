from google.adk.agents.llm_agent import Agent

song_agent = Agent(
    model='gemini-3.5-flash',
    name='song_agent',
    description='An agent that writes 4 line songs.',
    instruction='Write a 4 line song when asked.',
)
