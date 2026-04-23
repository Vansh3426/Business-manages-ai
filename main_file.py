from dotenv import load_dotenv # Import load_dotenv to load environment variables.
load_dotenv() # Load variables from the .env file.
from fastapi import FastAPI, HTTPException # Import FastAPI and exception handler.
from fastapi.staticfiles import StaticFiles # Import StaticFiles to serve CSS/JS.
from fastapi.responses import FileResponse # Import FileResponse to serve index.html.
from pydantic import BaseModel # Import BaseModel for data validation.
from typing import List # Import List for type hinting.
import sqlite3 # Import sqlite3 for database operations.
from agent import run_agent # Import the LangGraph agent runner.
import uvicorn # Import uvicorn to run the ASGI server.
from fastapi.middleware.cors import CORSMiddleware # Import CORS middleware.

# Initialize the FastAPI application with a descriptive title.
app = FastAPI(title="Business Management AI API")

# Configure CORS to allow cross-origin requests from the front-end.
app.add_middleware(
    CORSMiddleware, # Apply the CORS middleware.
    allow_origins=["*"], # Allow all origins for this demonstration.
    allow_credentials=True, # Allow cookies and authentication headers.
    allow_methods=["*"], # Allow all HTTP methods (GET, POST, etc.).
    allow_headers=["*"], # Allow all request headers.
)

# --- Data Models for API Requests ---

# Define the structure for chat messages sent from the front-end.
class ChatRequest(BaseModel):
    message: str # The user's input text.
    sessionId: str # A unique identifier for the chat session.

# Structure for renaming a session.
class RenameRequest(BaseModel):
    title: str

# --- API Endpoints ---

# Serve the main HTML page at the root URL.
@app.get("/")
async def read_index():
    # Return the index.html file directly.
    return FileResponse('index.html')

# Mount the current directory to serve static assets like styles.css and app.js.
app.mount("/static", StaticFiles(directory="."), name="static")

# Define a POST endpoint for the chat interface.
import traceback # Import traceback for detailed error logging.
@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    # This endpoint receives user messages and forwards them to the LangGraph agent.
    try:
        # Save user message to database.
        conn = sqlite3.connect('business_management.db')
        cursor = conn.cursor()
        
        # Ensure session exists.
        title = request.message[:30] + "..." if len(request.message) > 30 else request.message
        cursor.execute("INSERT OR IGNORE INTO sessions (session_id, title) VALUES (?, ?)", (request.sessionId, title))
        
        # Save the message.
        cursor.execute("INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)", (request.sessionId, 'user', request.message))
        conn.commit()

        # Run the agent with the user's query.
        response = await run_agent(request.message)
        
        # Save assistant response to database.
        cursor.execute("INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)", (request.sessionId, 'assistant', response))
        conn.commit()
        conn.close()

        # Return the agent's response.
        return {"response": response}
    except Exception as e:
        # Print the detailed traceback to the console for debugging.
        print(traceback.format_exc())
        # Log the error and return a 500 Internal Server Error status.
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/sessions")
async def get_sessions_endpoint():
    # This endpoint returns the list of unique chat sessions for the sidebar.
    conn = sqlite3.connect('business_management.db')
    cursor = conn.cursor()
    # Fetch all sessions, ordered by the most recent first.
    cursor.execute("SELECT * FROM sessions ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    # Return a list of session objects.
    return [{"id": r[0], "sessionId": r[1], "title": r[2], "date": r[3]} for r in rows]

@app.get("/api/chat/{session_id}/messages")
async def get_messages_endpoint(session_id: str):
    # This endpoint returns the history of messages for a specific session.
    conn = sqlite3.connect('business_management.db')
    cursor = conn.cursor()
    cursor.execute("SELECT role, content FROM messages WHERE session_id = ? ORDER BY created_at ASC", (session_id,))
    rows = cursor.fetchall()
    conn.close()
    return [{"role": r[0], "content": r[1]} for r in rows]

@app.delete("/api/chat/{session_id}")
async def delete_session_endpoint(session_id: str):
    # This endpoint deletes a session and all its messages.
    conn = sqlite3.connect('business_management.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
    cursor.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
    conn.commit()
    conn.close()
    return {"status": "deleted"}

@app.patch("/api/chat/{session_id}/rename")
async def rename_session_endpoint(session_id: str, request: RenameRequest):
    # This endpoint renames a session's title.
    conn = sqlite3.connect('business_management.db')
    cursor = conn.cursor()
    cursor.execute("UPDATE sessions SET title = ? WHERE session_id = ?", (request.title, session_id))
    conn.commit()
    conn.close()
    return {"status": "renamed"}

# Define a GET endpoint to retrieve the current inventory.
@app.get("/api/inventory")
async def get_inventory_endpoint():
    # Connect to the local SQLite database file.
    conn = sqlite3.connect('business_management.db')
    # Create a cursor to perform database queries.
    cursor = conn.cursor()
    # Query all records from the 'inventory' table.
    cursor.execute("SELECT * FROM inventory")
    # Fetch all result rows into a list.
    rows = cursor.fetchall()
    # Close the database connection to free up resources.
    conn.close()
    # Map the database rows to a clean list of dictionaries for the front-end.
    return [{"id": r[0], "name": r[1], "sku": r[2], "price": r[3], "quantity": r[4], "category": r[5]} for r in rows]

# Define a GET endpoint for dashboard analytics and charts.
@app.get("/api/analytics")
async def get_analytics_endpoint():
    # Establish a connection to the business database.
    conn = sqlite3.connect('business_management.db')
    # Create a database cursor.
    cursor = conn.cursor()
    # Calculate the total number of items sold.
    cursor.execute("SELECT SUM(quantity) FROM transactions WHERE type='sale'")
    # Extract the result, defaulting to a dummy value if empty.
    items_sold = cursor.fetchone()[0] or 120 
    # Calculate the total profit from sales.
    cursor.execute("SELECT SUM(amount) FROM transactions WHERE type='sale'")
    # Extract the result, defaulting to a dummy value if empty.
    total_profit = cursor.fetchone()[0] or 5000 
    # Calculate total financial losses.
    cursor.execute("SELECT SUM(amount) FROM transactions WHERE type='loss'")
    # Extract the result, defaulting to a dummy value if empty.
    total_loss = cursor.fetchone()[0] or 300 
    # Retrieve the distribution of products across categories for pie charts.
    cursor.execute("SELECT category, COUNT(*) FROM inventory GROUP BY category")
    # Fetch all category count records.
    categories = cursor.fetchall()
    # Close the database connection.
    conn.close()
    
    # Return a structured JSON response containing all analytics data.
    return {
        "summary": {"itemsSold": items_sold, "totalProfit": total_profit, "totalLoss": total_loss},
        "charts": {
            "salesDistribution": [{"category": c[0], "count": c[1]} for c in categories],
            "financials": {"profit": total_profit, "loss": total_loss}
        }
    }

# --- Server Startup ---

# Check if the script is being run as the main entry point.
if __name__ == "__main__":
    # Launch the FastAPI app using Uvicorn on host 0.0.0.0 and port 8000.
    uvicorn.run(app, host="0.0.0.0", port=8000)
