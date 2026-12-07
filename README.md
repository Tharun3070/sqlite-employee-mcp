<<<<<<< HEAD
# SQLite Employee MCP Server

A Python MCP server that lets an MCP-compatible AI assistant search and manage employee records in SQLite.

## Included database

`employee_db.sqlite3` is the supplied database. It contains:
- 10,000 employee records in `employees`
- 12 departments in `departments`

The server uses the existing schema and data; it does not recreate or overwrite the database on startup.

## Tools exposed

| Tool | Purpose |
|---|---|
| `database_summary` | Counts employees and lists departments |
| `list_employees` | Search by name, email, department, job title, status, city, or salary range; supports pagination |
| `get_employee` | Retrieve a complete employee record by ID |
| `add_employee` | Insert an employee |
| `update_employee` | Update selected employee fields |
| `delete_employee` | Delete by ID; requires `confirm=true` |
| `list_departments` | List department IDs, names, and divisions |

All database values are passed as SQL parameters. Updates use an allowlist of editable fields. Deletion is protected by an explicit confirmation argument.

## Setup (Windows PowerShell)

```powershell
cd path\to\sqlite_employee_mcp
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python server.py
```

Keep the server running when using it from an MCP host. The server communicates over stdio, as expected by desktop MCP clients.

## Configure an MCP client

For an MCP client that supports a local Python/stdio server, add a server entry similar to this (replace the paths with the absolute paths on your computer):

```json
{
  "mcpServers": {
    "employee-database": {
      "command": "C:\\full\\path\\to\\sqlite_employee_mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\full\\path\\to\\sqlite_employee_mcp\\server.py"]
    }
  }
}
```

Restart the MCP host after saving its configuration. The exact configuration file location depends on the host application.

## Use examples

Ask the connected assistant:
- "Show me 10 employees in the Engineering department."
- "Find employees named Priya in Bengaluru."
- "Get employee record 125."
- "Add a new employee named Ananya Rao ..."
- "Change employee 125's salary to 900000."
- "Delete employee 125." The assistant should request your approval before invoking the delete tool with `confirm=true`.

## Database location

By default, the database file beside `server.py` is used. To use another SQLite file, set `EMPLOYEE_DB_PATH` to its absolute path before starting the server.

PowerShell example:

```powershell
$env:EMPLOYEE_DB_PATH = "D:\\data\\employee_db.sqlite3"
python server.py
```

## Notes

- Dates should be supplied in ISO format (`YYYY-MM-DD`).
- `list_employees` returns at most 200 rows per call; use `offset` to fetch later pages.
- Back up the SQLite database before testing insert, update, or delete operations.
=======
# sqlite-employee-mcp
>>>>>>> e40fe10a343ceaf6316687cb1f3bc33a1a4f2338
