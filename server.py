"""SQLite-backed Employee MCP server.

Run with: python server.py
The default database is employee_db.sqlite3 beside this file.
"""

import os
import sqlite3
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("EMPLOYEE_DB_PATH", str(BASE_DIR / "employee_db.sqlite3")))

mcp = FastMCP("SQLite Employee Database")

EMPLOYEE_FIELDS = {
    "first_name", "last_name", "email", "phone", "gender", "date_of_birth",
    "hire_date", "department_id", "job_title", "employment_type",
    "employment_status", "salary_inr", "manager_id", "city", "state", "country",
}


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


@mcp.tool()
def database_summary() -> dict[str, Any]:
    """Return database counts and available department names."""
    with connect() as conn:
        employee_count = conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
        departments = conn.execute(
            "SELECT department_id, department_name, division FROM departments ORDER BY department_name"
        ).fetchall()
    return {
        "database": DB_PATH.name,
        "employee_count": employee_count,
        "department_count": len(departments),
        "departments": [dict(r) for r in departments],
    }


@mcp.tool()
def list_employees(
    name: str | None = None,
    email: str | None = None,
    department: str | None = None,
    job_title: str | None = None,
    employment_status: str | None = None,
    city: str | None = None,
    min_salary_inr: int | None = None,
    max_salary_inr: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """Search employees using optional filters. Results are paginated (max 200 per call)."""
    if not 1 <= limit <= 200:
        raise ValueError("limit must be between 1 and 200")
    if offset < 0:
        raise ValueError("offset cannot be negative")
    if min_salary_inr is not None and max_salary_inr is not None and min_salary_inr > max_salary_inr:
        raise ValueError("min_salary_inr cannot exceed max_salary_inr")

    conditions, params = [], []
    if name:
        conditions.append("(e.first_name LIKE ? OR e.last_name LIKE ? OR (e.first_name || ' ' || e.last_name) LIKE ?)")
        term = f"%{name}%"
        params.extend([term, term, term])
    if email:
        conditions.append("e.email LIKE ?")
        params.append(f"%{email}%")
    if department:
        conditions.append("d.department_name LIKE ?")
        params.append(f"%{department}%")
    if job_title:
        conditions.append("e.job_title LIKE ?")
        params.append(f"%{job_title}%")
    if employment_status:
        conditions.append("e.employment_status = ?")
        params.append(employment_status)
    if city:
        conditions.append("e.city LIKE ?")
        params.append(f"%{city}%")
    if min_salary_inr is not None:
        conditions.append("e.salary_inr >= ?")
        params.append(min_salary_inr)
    if max_salary_inr is not None:
        conditions.append("e.salary_inr <= ?")
        params.append(max_salary_inr)

    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    sql = f"""SELECT e.employee_id, e.first_name, e.last_name, e.email, e.phone,
                     e.job_title, e.employment_type, e.employment_status,
                     e.salary_inr, e.city, e.state, d.department_name
              FROM employees e JOIN departments d ON d.department_id = e.department_id
              {where} ORDER BY e.employee_id LIMIT ? OFFSET ?"""
    with connect() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM employees e JOIN departments d ON d.department_id=e.department_id{where}",
            params,
        ).fetchone()[0]
        rows = conn.execute(sql, params + [limit, offset]).fetchall()
    return {"total_matches": total, "limit": limit, "offset": offset, "employees": [dict(r) for r in rows]}


@mcp.tool()
def get_employee(employee_id: int) -> dict[str, Any]:
    """Get one employee's complete record by employee ID."""
    with connect() as conn:
        row = conn.execute("SELECT * FROM employees WHERE employee_id = ?", (employee_id,)).fetchone()
    if row is None:
        return {"success": False, "message": f"Employee {employee_id} was not found."}
    return {"success": True, "employee": row_to_dict(row)}


@mcp.tool()
def add_employee(
    first_name: str,
    last_name: str,
    email: str,
    hire_date: str,
    department_id: int,
    job_title: str,
    employment_type: str,
    employment_status: str,
    salary_inr: int,
    phone: str | None = None,
    gender: str | None = None,
    date_of_birth: str | None = None,
    manager_id: int | None = None,
    city: str | None = None,
    state: str | None = None,
    country: str = "India",
) -> dict[str, Any]:
    """Insert a new employee. Required fields are explicitly listed in the arguments."""
    if salary_inr < 0:
        raise ValueError("salary_inr cannot be negative")
    fields = ["first_name", "last_name", "email", "phone", "gender", "date_of_birth",
              "hire_date", "department_id", "job_title", "employment_type",
              "employment_status", "salary_inr", "manager_id", "city", "state", "country"]
    values = [first_name, last_name, email, phone, gender, date_of_birth, hire_date,
              department_id, job_title, employment_type, employment_status, salary_inr,
              manager_id, city, state, country]
    placeholders = ", ".join("?" for _ in fields)
    with connect() as conn:
        cur = conn.execute(
            f"INSERT INTO employees ({', '.join(fields)}) VALUES ({placeholders})", values
        )
        new_id = cur.lastrowid
    return {"success": True, "message": "Employee created.", "employee_id": new_id}


@mcp.tool()
def update_employee(employee_id: int, updates: dict[str, Any]) -> dict[str, Any]:
    """Update an employee. Supply updates as field/value pairs; employee_id cannot be changed."""
    if not updates:
        raise ValueError("Provide at least one field to update")
    invalid = set(updates) - EMPLOYEE_FIELDS
    if invalid:
        raise ValueError(f"Unsupported or protected fields: {', '.join(sorted(invalid))}")
    if "salary_inr" in updates and int(updates["salary_inr"]) < 0:
        raise ValueError("salary_inr cannot be negative")
    assignments = ", ".join(f"{field} = ?" for field in updates)
    values = list(updates.values()) + [employee_id]
    with connect() as conn:
        cur = conn.execute(f"UPDATE employees SET {assignments} WHERE employee_id = ?", values)
        if cur.rowcount == 0:
            return {"success": False, "message": f"Employee {employee_id} was not found."}
    return {"success": True, "message": "Employee updated.", "employee_id": employee_id, "updated_fields": list(updates)}


@mcp.tool()
def delete_employee(employee_id: int, confirm: bool = False) -> dict[str, Any]:
    """Delete an employee by ID. Set confirm=true only after the user explicitly approves deletion."""
    if not confirm:
        return {"success": False, "requires_confirmation": True,
                "message": "Deletion not performed. Ask the user to confirm, then call again with confirm=true."}
    with connect() as conn:
        cur = conn.execute("DELETE FROM employees WHERE employee_id = ?", (employee_id,))
        if cur.rowcount == 0:
            return {"success": False, "message": f"Employee {employee_id} was not found."}
    return {"success": True, "message": "Employee deleted.", "employee_id": employee_id}


@mcp.tool()
def list_departments() -> list[dict[str, Any]]:
    """List all departments and their divisions."""
    with connect() as conn:
        rows = conn.execute(
            "SELECT department_id, department_name, division FROM departments ORDER BY department_name"
        ).fetchall()
    return [dict(r) for r in rows]


if __name__ == "__main__":
    mcp.run()
