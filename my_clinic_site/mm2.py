from google.adk.agents.llm_agent import Agent
from .sub_agents.joke import joke_agent
from .sub_agents.story import story_agent
from .sub_agents.song import song_agent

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
