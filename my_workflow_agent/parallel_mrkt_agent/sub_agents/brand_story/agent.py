from google.adk.agents.llm_agent import Agent

brand_story_agent = Agent(
    model='gemini-3.5-flash',
    name='brand_story_agent',
    description='An agent that specializes in creating concise and relevant brand stories.',
    instruction='You are an agent who specializes in creating brand story. Please make sure the story is relevent to current generation and it is limited to 5 lines and crisp in nature.',
)
