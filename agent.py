import sqlite3 # Import sqlite3 for database management.
import json # Import json for data formatting.
import os # Import os to access environment variables.
from dotenv import load_dotenv # Import load_dotenv to load .env files.
load_dotenv() # Load the environment variables from the .env file.
from typing import TypedDict, Annotated, List, Union # Import type hinting utilities.
from langgraph.graph import StateGraph, END # Import LangGraph components.
from langgraph.prebuilt import ToolNode # Import ToolNode to execute tools.
from langchain_ollama import ChatOllama # Import Ollama LLM wrapper.
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage # Import message types.
from langchain_core.tools import tool # Import the tool decorator for AI functions.

# Define the state for our LangGraph agent to store message history.
class AgentState(TypedDict):
    # messages stores the entire conversation context.
    messages: Annotated[List[BaseMessage], "The messages in the conversation"]

# --- Database & Inventory Tools ---

@tool
def get_inventory():
    """Fetches the current inventory from the SQLite database."""
    conn = sqlite3.connect('business_management.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM inventory")
    rows = cursor.fetchall()
    conn.close()
    return json.dumps([{"name": r[1], "sku": r[2], "price": r[3], "quantity": r[4], "category": r[5]} for r in rows], indent=2)

@tool
def add_inventory_item(name: str, sku: str, price: float, quantity: int, category: str):
    """Adds a completely new product to the inventory. Use this when the user mentions adding a new item like a 'TV'."""
    conn = sqlite3.connect('business_management.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO inventory (name, sku, price, quantity, category) VALUES (?, ?, ?, ?, ?)", 
                   (name, sku, price, quantity, category))
    conn.commit()
    conn.close()
    return f"Successfully added {name} (SKU: {sku}) to the inventory."

@tool
def update_inventory(sku: str, quantity_change: int):
    """Updates the quantity of an item. Use positive numbers for restock, negative for sales."""
    conn = sqlite3.connect('business_management.db')
    cursor = conn.cursor()
    cursor.execute("UPDATE inventory SET quantity = quantity + ? WHERE sku = ?", (quantity_change, sku))
    conn.commit()
    conn.close()
    return f"Successfully updated inventory for SKU {sku}."

@tool
def delete_inventory_item(sku: str):
    """Permanently removes an item from the database using its SKU."""
    conn = sqlite3.connect('business_management.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM inventory WHERE sku = ?", (sku,))
    conn.commit()
    conn.close()
    return f"Item with SKU {sku} has been removed from the database."

# --- Automated Communication Tools ---

@tool
def check_pending_emails():
    """Checks the business inbox for pending messages that need attention."""
    business_email = os.getenv("BUSINESS_EMAIL", "dummy@example.com")
    pending_emails = [
        {"id": "e1", "sender": "client@web.com", "subject": "Stock Check", "content": "Hi, do you have Laptop Pros in stock?"},
        {"id": "e2", "sender": "support@tech.com", "subject": "Refund Request", "content": "I need a refund for my last mouse order."}
    ]
    return json.dumps(pending_emails, indent=2)

@tool
def send_email(recipient: str, subject: str, body: str):
    """Sends a professional email response to the specified recipient."""
    sender = os.getenv("BUSINESS_EMAIL", "dummy@example.com")
    print(f"ACTION: Sending email FROM {sender} TO {recipient}")
    return f"Email successfully sent to {recipient}."

@tool
def send_whatsapp_message(phone_number: str, message: str):
    """Sends a customer support message via WhatsApp."""
    business_number = os.getenv("BUSINESS_WHATSAPP", "+1234567890")
    print(f"ACTION: Sending WhatsApp message to {phone_number}")
    return f"WhatsApp message sent to {phone_number}."

# --- Analytics Tool ---

@tool
def get_analytics():
    """Fetches key business performance metrics and recent transaction data."""
    conn = sqlite3.connect('business_management.db')
    cursor = conn.cursor()
    cursor.execute("SELECT SUM(quantity) FROM transactions WHERE type='sale'")
    items_sold = cursor.fetchone()[0] or 0
    cursor.execute("SELECT SUM(amount) FROM transactions WHERE type='sale'")
    total_profit = cursor.fetchone()[0] or 0
    conn.close()
    return json.dumps({"summary": {"itemsSold": items_sold, "totalProfit": total_profit}}, indent=2)

# --- LangGraph Orchestration ---

# Initialize the Local Ollama model with Llama 3.2.
model = ChatOllama(model="llama3.2:1b", temperature=0)

# List of all available tools.
tools = [
    get_inventory, 
    add_inventory_item,
    update_inventory, 
    delete_inventory_item,
    get_analytics,
    send_email,
    send_whatsapp_message,
    check_pending_emails
]

# Bind all defined tools to the model.
model_with_tools = model.bind_tools(tools)

# Define the node that actually executes the tools.
tool_node = ToolNode(tools)

# Define the node function that calls the LLM.
def call_model(state: AgentState):
    messages = state['messages']
    # Add a professional system message.
    if len(messages) == 1:
        messages = [SystemMessage(content="You are a professional Business Management Assistant. Use your tools to manage inventory, check emails, and provide analytics.")] + messages
    # Invoke the model.
    response = model_with_tools.invoke(messages)
    # Return updated state.
    return {"messages": messages + [response]}

# Define conditional logic for tools.
def should_continue(state: AgentState):
    last_message = state['messages'][-1]
    # If the LLM requested a tool, route to the 'tools' node.
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "tools"
    # Otherwise, stop.
    return END

# Initialize the State Graph.
workflow = StateGraph(AgentState)

# Add the nodes.
workflow.add_node("agent", call_model)
workflow.add_node("tools", tool_node)

# Set entry point.
workflow.set_entry_point("agent")

# Add edges.
workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
workflow.add_edge("tools", "agent")

# Compile the workflow.
app_graph = workflow.compile()

# Entry point for the API.
async def run_agent(query: str, history: List[BaseMessage] = []):
    state = {"messages": history + [HumanMessage(content=query)]}
    result = await app_graph.ainvoke(state)
    return result['messages'][-1].content
