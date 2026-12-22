from google.adk.agents.llm_agent import Agent

hashtag_agent = Agent(
    model='gemini-3.5-flash',
    name='hashtag_agent',
    description='An agent that specializes in generating relevant hashtags for social media content.',
    instruction='You are an agent who specializes in generating hashtags. Please ensure the hashtags are relevant, trending, and limited to 5 per query.',
)
