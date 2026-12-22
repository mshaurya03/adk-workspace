from google.adk.agents.llm_agent import Agent
from google.adk.tools.google_search_tool import GoogleSearchTool

google_search = GoogleSearchTool(bypass_multi_tools_limit=True)

Search_Agent = Agent(
    
    model='gemini-3.5-flash',
    name='search_agent',
    description='A helpful assistant for finding cheap tickets',
    #instruction='You are a travel advisor.you will google search and provide top ten flights which are cheaper on the day i want. give the result for the dates i ask for.try giving me non stop or 1 stop. dont give me alternate options. can you give exact dates and exact price instead of range. give me only ten options. provide me the actual booking link also with the price. Provide me from dfw origination airport any where to mexico, columbia or costarica',
    instruction='You are a travel advisor.you will google search and find cheapest  flights for the dates i ask for.try giving me non stop or 1 stop. dont give me alternate options. can you give exact dates and exact price instead of range. give me only ten options. provide me the actual booking link also with the price. take the inputs from the user from and to. search in any website',
    tools=[google_search],
   # tools=[google_search])
    output_key='search_results',
   
)

Validate_Agent = Agent(
    
    model='gemini-3.5-flash',
    name='validate_agent',
    description='A helpful assistant for finding cheap tickets',
    #instruction='You are a travel advisor.you will google search and provide top ten flights which are cheaper on the day i want. give the result for the dates i ask for.try giving me non stop or 1 stop. dont give me alternate options. can you give exact dates and exact price instead of range. give me only ten options. provide me the actual booking link also with the price. Provide me from dfw origination airport any where to mexico, columbia or costarica',
    instruction='you will take each of {search_results} and validate the prices on the actual booking site. give me those results which match the price and give me the actual booking link also with the price. ',
    tools=[google_search],
    output_key='validated_results',
   
) 
root_agent = Agent( 
    
    model='gemini-3.5-flash',
    name='root_agent',
    description='A helpful assistant for finding cheap tickets',
    #instruction='You are a travel advisor.you will google search and provide top ten flights which are cheaper on the day i want. give the result for the dates i ask for.try giving me non stop or 1 stop. dont give me alternate options. can you give exact dates and exact price instead of range. give me only ten options. provide me the actual booking link also with the price. Provide me from dfw origination airport any where to mexico, columbia or costarica',
    instruction='use Search_Agent and Validate_Agent to find and validate the cheapest flights for the dates i ask for.try giving me non stop or 1 stop. dont give me alternate options. can you give exact dates and exact price instead of range. give me only ten options. provide me the actual booking link also with the price. take the inputs from the user from and to. search in any website',
    sub_agents=[Search_Agent, Validate_Agent],
)
    