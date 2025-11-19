# 🍽️ Recipes Explorer – Full Stack FastAPI + SQLite Project  
A modern, fast, and interactive full-stack web application that allows users to explore 8,451+ recipes with advanced filtering, search, and detailed nutritional breakdown.

---

## 🚀 Project Overview
Recipes Explorer is a **Full-Stack Web Application** built using  
**FastAPI (Backend)** + **SQLite (Database)** + **HTML/CSS/JavaScript (Frontend)**.

The application allows users to:
- Search recipes by **title, cuisine, calories, rating**
- Filter recipes by **total time**, **servings**, and **top-rated**
- View full recipe details such as **ingredients, instructions, nutrients, calories**
- Navigate through paginated results
- Access a modern and responsive UI

The frontend is single-page and fully dynamic, communicating with the backend via **REST APIs**.

---

## 🛠️ Tech Stack

### **Backend**
- FastAPI (Python)
- SQLite database
- Uvicorn server
- Pydantic models
- REST API architecture

### **Frontend**
- HTML5  
- CSS3 (custom modern UI design)  
- Vanilla JavaScript (Fetch API)  
- Responsive Layout

### **Tools**
- Python 3.10+  
- Virtual Environment  
- Git / GitHub  
- Swagger UI (Auto API Docs)

---

## 📂 Folder Structure
recipes_project/
│
├── app_sqlite.py # FastAPI backend (API + static UI server)
├── parse_and_insert_sqlite.py # Loads 8451 recipes into SQLite
├── create_tables_sqlite.sql # Database schema
├── recipes.db # SQLite database
│
└── static/
└── index.html # Frontend UI (HTML + CSS + JS)