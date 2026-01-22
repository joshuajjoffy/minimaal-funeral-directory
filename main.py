from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
import os

# Initialize the App
app = FastAPI(
    title="Minimaal Funeral Directory",
    description="API to serve funeral home data from SQLite to a frontend."
)

# 1. Enable CORS
# This allows your frontend to talk to the backend without "Access Denied" errors
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],
)

# 2. Database Connection Helper
def get_db_connection():
    """Connects to the database and returns rows as dictionaries."""
    conn = sqlite3.connect("minimaal_homes_clean.db")
    # This magic line lets us access columns by name (row['name']) instead of index (row[0])
    conn.row_factory = sqlite3.Row 
    return conn

# ==========================================
# 🔌 API ENDPOINTS
# ==========================================

@app.get("/api/homes")
def get_homes(
    q: str = Query(None, description="Search term"),
    state: str = Query(None, min_length=2, max_length=2)
):
    conn = get_db_connection()
    cursor = conn.cursor()

    sql = "SELECT * FROM funeral_homes WHERE 1=1"
    params = []

    # 🔍 UPDATED SEARCH LOGIC
    # Now searches Name OR City OR Address
    if q:
        sql += " AND (name LIKE ? OR city LIKE ? OR address LIKE ?)"
        search_term = f"%{q}%"
        # We must add the search term 3 times because we have 3 "?" in the query
        params.extend([search_term, search_term, search_term])

    if state:
        sql += " AND state = ?"
        params.append(state.upper())
    
    # Safety limit
    sql += " LIMIT 100"

    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]
    
@app.get("/api/stats")
def get_stats():
    """Returns simple counts for the dashboard."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Count total homes
    cursor.execute("SELECT COUNT(*) FROM funeral_homes")
    total = cursor.fetchone()[0]
    
    conn.close()
    return {"total_homes": total, "status": "online"}

# ==========================================
# 🖼️ SERVE FRONTEND
# ==========================================

# Create the 'static' folder if it doesn't exist (prevents crash)
if not os.path.exists("static"):
    os.makedirs("static")

# Mounts the 'static' folder to the root URL '/'
# This means 'static/index.html' will be served at 'http://localhost:8000/'
app.mount("/", StaticFiles(directory="static", html=True), name="static")

# To run this server:
# uvicorn main:app --reload