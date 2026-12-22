from google.adk.agents.llm_agent import Agent
from .sub_agents.joke import joke_agent
from .sub_agents.story import story_agent
from .sub_agents.song import song_agent
from google.adk.tools.agent_tool import AgentTool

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
    tools=[AgentTool(agent=joke_agent),
           AgentTool(agent=story_agent),
           AgentTool(agent=song_agent)
           ],
)
