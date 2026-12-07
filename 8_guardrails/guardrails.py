from langchain.tools import tool
from langchain.agents import create_agent 
from langchain_groq import ChatGroq
from langchain.agents.middleware import PIIMiddleware
from dotenv import load_dotenv
load_dotenv()

llm = ChatGroq(model='openai/gpt-oss-20b',temperature =0.0)

@tool
def get_customer_info_tool(customer_name:str)->str:
    """
    Fatches customer information based on a given customer name. 
    this is a placeholder function that simulates retrieving customer data.
    In real implementation, this would query a database or external API  
    """

    # simulated customer data
    customer = {
        'Khrisna':{
            'email':'khirsna@gmail.com',
            'credit_card':'5555-5555-5555-4444',
            'name':'Khrisna',
            'loyalty_status':'gold',
        },
        'Alice':{
            'email':'alice@gmail.com',
            'credit_card':'5555-5555-5555-4444',
            'name':'Alice',
            'loyalty_status':'silver',
        },
    }
    return customer.get(customer_name, 'Customer not found')


agent = create_agent(
    system_prompt = """You are customer service assistant.
    you have accese to the get_customer_info_tool wich provides customer information based on a given customer name.
    when a user ask for information about a customer, use the get_customer_info_tool to retrieve the information and provide it to the user.

    IMPORTANT RULES:
    1. Return all data fields EXACTLY as received from the tool — do NOT reformat,
    abbreviate, paraphrase, or restructure any field values (especially numbers and emails).
    2. Credit card numbers must always be returned in their original format with dashes
    e.g., XXXX-XXXX-XXXX-XXXX — never remove dashes or spaces.
    3. Do not handle PII directly. Middleware will automatically redact/mask sensitive
    fields — your job is only to pass the raw values through unchanged.
    4. Return information as plain text, not JSON.

    """,
    model =llm,
    tools = [get_customer_info_tool],
    middleware = [
        PIIMiddleware(
            'credit_card',
            strategy = 'mask',
            apply_to_tool_results = True,
        ),

        PIIMiddleware(
            'email',
            strategy = 'redact',
            apply_to_tool_results = True,
            apply_to_output = True,
        )
    ]

)

# When user provides PII, it will be handle according to the strategy
result = agent.invoke(
    {
        "messages": [
            {
                "role": "user",
                "content": "Show Alice's customer information.",
            }
        ]
    }
)

print(result["messages"][-1].content)