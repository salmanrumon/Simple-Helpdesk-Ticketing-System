# IT Ticketing System

A simple Flask web app for submitting IT issues and managing them as support staff.

## Features

- **Users**: Register, log in, submit tickets, view own tickets, add comments
- **Support staff**: View all tickets, assign/claim tickets, change status, add staff-only notes
- **Tickets**: Title, description, priority (Low/Medium/High/Critical), category (Hardware, Software, Network, etc.)
- **Status flow**: Open → In Progress → Resolved → Closed

## Setup

1. **Create virtual environment** (recommended):
   ```bash
   cd ticketing_system
   python -m venv venv
   venv\Scripts\activate    # Windows
   # or: source venv/bin/activate   # Linux/Mac
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the app**:
   ```bash
   python app.py
   ```

4. Open http://127.0.0.1:5000 in your browser.

## Demo accounts

On first run, demo accounts are created:

| Role  | Email              | Password |
|-------|--------------------|----------|
| Staff | staff@example.com  | staff123 |
| User  | user@example.com   | user123  |

## Project structure

```
ticketing_system/
├── app.py              # Flask app, models, routes
├── requirements.txt
├── README.md
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── new_ticket.html
│   └── view_ticket.html
└── instance/           # Created on first run
    └── tickets.db      # SQLite database
```

## Production notes

- Set `SECRET_KEY` environment variable
- Use a proper database (PostgreSQL/MySQL) instead of SQLite
- Add rate limiting and CSRF protection
- Use HTTPS
