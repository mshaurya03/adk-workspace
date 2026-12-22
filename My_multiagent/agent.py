from google.adk.agents import SequentialAgent
from google.adk.agents.llm_agent import Agent
from google.adk.tools import google_search
from google.genai import types

job_agent=Agent(
    name= "job_agent",
    model="gemini-3.5-flash",
    description="This Agent google searches the job role i provide , google searches and provides the user.",
    instruction= "This agent will ask for job role and google searches open positions and provides the list with the apply links which were opened for last 1 week. Donot provide any other jobs and also which are opened 7 days or older",
    tools=[google_search],
    output_key="job_results",
    generate_content_config=types.GenerateContentConfig(
        tool_config=types.ToolConfig(include_server_side_tool_invocations=True)
    ),

)

validate_agent=Agent(
    name= "validate_agent",
    model="gemini-3.5-flash",
    description="This agent validates the job role and provides the user with the list of jobs which are opened for last 1 week.",
    instruction= "Validate each job from job_agent's results below by checking the actual website, then return only jobs that are still open:\n\n{job_results}",

)


root_agent=SequentialAgent(
    name= "root_agent",
    description="Job search and validation",
    sub_agents=[job_agent,validate_agent],
)