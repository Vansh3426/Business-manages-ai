import sqlite3

# This module handles the database connection and schema initialization for the business management system.

def init_db():
    # Connect to the SQLite database file (or create it if it doesn't exist).
    # Every line of code is commented as requested.
    conn = sqlite3.connect('business_management.db')
    cursor = conn.cursor()

    # Create the inventory table to store product information.
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            sku TEXT UNIQUE NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            category TEXT NOT NULL
        )
    ''')

    # Create the sessions table to track previous chat conversations.
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Create the transactions table to store sales and losses.
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            quantity INTEGER NOT NULL,
            amount REAL NOT NULL,
            type TEXT NOT NULL, -- 'sale' or 'loss'
            status TEXT NOT NULL
        )
    ''')

    # Create the messages table to store chat history for each session.
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL, -- 'user' or 'assistant'
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
        )
    ''')

    # Seed some initial data if the tables are empty.
    cursor.execute("SELECT COUNT(*) FROM inventory")
    if cursor.fetchone()[0] == 0:
        cursor.executemany('''
            INSERT INTO inventory (name, sku, price, quantity, category)
            VALUES (?, ?, ?, ?, ?)
        ''', [
            ('Laptop Pro', 'LP-001', 1200.00, 10, 'Electronics'),
            ('Wireless Mouse', 'WM-002', 25.00, 50, 'Accessories'),
            ('Mechanical Keyboard', 'MK-003', 75.00, 30, 'Accessories')
        ])

    # Commit the changes and close the connection.
    conn.commit()
    conn.close()

if __name__ == "__main__":
    # Run the initialization function when this script is executed directly.
    init_db()
