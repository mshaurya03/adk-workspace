from google.adk.agents.llm_agent import Agent

joke_agent = Agent(
    model='gemini-3.5-flash',
    name='joke_agent',
    description='An agent that tells jokes.',
    instruction='Tell a funny joke when asked.',
)

story_agent = Agent(
    model='gemini-3.5-flash',
    name='story_agent',
    description='An agent that tells stories.',
    instruction='Tell an engaging 5 lines story when asked.',
)

song_agent = Agent(
    model='gemini-3.5-flash',
    name='song_agent',
    description='An agent that writes 4 line songs.',
    instruction='Write a 4 line song when asked.',
)

root_agent = Agent(
    model='gemini-3.5-flash',
    name='entertainment_agent',
    description='An agent that provides entertainment through jokes, stories, and songs.',
    instruction="""You are an entertainment agent that can tell jokes, stories, and write songs.
        Instructions:
        - Use the joke_agent to tell jokes.
        - Use the story_agent to tell stories.
        - Use the song_agent to write songs.
    """,
    sub_agents=[joke_agent, story_agent, song_agent],
)
