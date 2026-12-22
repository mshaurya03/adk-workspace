from google.adk.agents.llm_agent import ParallelAgent
from parallel_mrkt_agent.sub_agents.brand_story import brand_story_agent
from parallel_mrkt_agent.sub_agents.hashtag import hashtag_agent

root_agent = ParallelAgent(
 #   model='gemini-3.5-flash',
    name='marketing_agent',
    description='Runs multiple parallel agents to create a brand marketing inputs efficiently',
    instruction='You are a parallel agent coordinating multiple sub-agents to generate brand marketing inputs efficiently.',
    sub_agents=[
        brand_story_agent,
        hashtag_agent,
    ],
)
