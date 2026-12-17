from pathlib import Path
import sqlite3
import subprocess
from flask import Flask, jsonify, request, render_template, abort

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "transactions.db"
TABLE_NAME = "transactions"

app = Flask(__name__, static_folder="static", template_folder="templates")

ALLOWED_ORDER_COLUMNS = {
    "date": "date",
    "description": "description",
    "amount": "amount",
    "balance": "balance",
    "type": "type",
    "category": "category",
}


def dict_from_row(row: sqlite3.Row) -> dict:
    return {key: row[key] for key in row.keys()}


def get_previous_balance(conn, tx_date: str) -> float:
    """Get the balance of the most recent transaction before the given date."""
    cursor = conn.cursor()
    cursor.execute(
        f"SELECT balance FROM {TABLE_NAME} WHERE balance IS NOT NULL AND date < ? ORDER BY date DESC LIMIT 1",
        (tx_date,),
    )
    row = cursor.fetchone()
    return row[0] if row else 0.0


def calculate_balance(conn, tx_date: str, amount: float, provided_balance=None) -> float:
    """Calculate balance for a transaction.
    
    If balance is provided, use it. Otherwise, get previous balance and add the amount.
    """
    if provided_balance is not None:
        return provided_balance
    
    previous_balance = get_previous_balance(conn, tx_date)
    return previous_balance + amount


def ensure_database() -> None:
    if not DB_PATH.exists():
        DB_PATH.touch()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                description TEXT,
                amount REAL,
                balance REAL,
                type TEXT,
                note TEXT,
                category TEXT,
                UNIQUE(date, description, amount, type)
            )
            """
        )
        conn.commit()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/transactions", methods=["GET"])
def list_transactions():
    search = request.args.get("search", "").strip()
    tx_type = request.args.get("type", "").strip()
    year = request.args.get("year", "").strip()
    month = request.args.get("month", "").strip()
    order_by = request.args.get("order_by", "date")
    direction = request.args.get("direction", "desc").lower()
    offset = int(request.args.get("offset", 0))
    limit = int(request.args.get("limit", 100))

    order_column = ALLOWED_ORDER_COLUMNS.get(order_by, "date")
    order_direction = "ASC" if direction == "asc" else "DESC"

    where_clauses = []
    params = []

    if search:
        where_clauses.append("(description LIKE ? OR note LIKE ? OR category LIKE ?)")
        search_pattern = f"%{search}%"
        params.extend([search_pattern, search_pattern, search_pattern])

    if tx_type:
        where_clauses.append("LOWER(type) = ?")
        params.append(tx_type.lower())

    if year:
        where_clauses.append("SUBSTR(date,1,4) = ?")
        params.append(year)

    if month:
        where_clauses.append("SUBSTR(date,6,2) = ?")
        params.append(month)

    where_sql = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT COUNT(*) AS total FROM {TABLE_NAME} {where_sql}", tuple(params)
        )
        total = cursor.fetchone()[0]

        cursor.execute(
            f"SELECT * FROM {TABLE_NAME} {where_sql} ORDER BY {order_column} {order_direction} LIMIT ? OFFSET ?",
            tuple(params) + (limit, offset),
        )
        rows = [dict_from_row(row) for row in cursor.fetchall()]

    return jsonify({"total": total, "transactions": rows})


@app.route("/api/transactions/<int:item_id>", methods=["GET"])
def get_transaction(item_id: int):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(f"SELECT * FROM {TABLE_NAME} WHERE id = ?", (item_id,))
        row = cursor.fetchone()
        if not row:
            abort(404, description="Transaction not found")
        return jsonify(dict_from_row(row))


@app.route("/api/transactions", methods=["POST"])
def create_transaction():
    payload = request.get_json(force=True)
    if not payload:
        abort(400, description="JSON body required")

    date = payload.get("date")
    description = payload.get("description")
    amount = payload.get("amount")
    balance = payload.get("balance")
    tx_type = payload.get("type")
    note = payload.get("note")
    category = payload.get("category") or "Other"

    if not date or not description or amount is None:
        abort(400, description="date, description, and amount are required")

    with sqlite3.connect(DB_PATH) as conn:
        # Calculate balance if not provided
        calculated_balance = calculate_balance(conn, date, amount, balance)
        
        cursor = conn.cursor()
        cursor.execute(
            f"INSERT OR IGNORE INTO {TABLE_NAME} (date, description, amount, balance, type, note, category) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (date, description, amount, calculated_balance, tx_type, note, category),
        )
        conn.commit()
        if cursor.rowcount == 0:
            abort(409, description="Transaction already exists or was ignored")
        item_id = cursor.lastrowid

    return jsonify({"id": item_id, "balance": calculated_balance}), 201


@app.route("/api/transactions/<int:item_id>", methods=["PUT"])
def update_transaction(item_id: int):
    payload = request.get_json(force=True)
    if not payload:
        abort(400, description="JSON body required")

    fields = {}
    for key in ["date", "description", "amount", "balance", "type", "note", "category"]:
        if key in payload:
            fields[key] = payload[key]

    if not fields:
        abort(400, description="At least one field must be provided for update")

    set_clause = ", ".join([f"{key} = ?" for key in fields.keys()])
    values = tuple(fields.values()) + (item_id,)

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(f"UPDATE {TABLE_NAME} SET {set_clause} WHERE id = ?", values)
        conn.commit()
        if cursor.rowcount == 0:
            abort(404, description="Transaction not found")

    return jsonify({"updated": item_id})


@app.route("/api/transactions/<int:item_id>", methods=["DELETE"])
def delete_transaction(item_id: int):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(f"DELETE FROM {TABLE_NAME} WHERE id = ?", (item_id,))
        conn.commit()
        if cursor.rowcount == 0:
            abort(404, description="Transaction not found")
    return jsonify({"deleted": item_id})


@app.route("/api/summary", methods=["GET"])
def summary():
    year = request.args.get("year", "").strip()
    month = request.args.get("month", "").strip()

    # Build conditional WHERE fragments
    base_where = "WHERE 1=1"
    params = []
    if year:
        base_where += " AND SUBSTR(date,1,4) = ?"
        params.append(year)

    if month:
        base_where += " AND SUBSTR(date,6,2) = ?"
        params.append(month)

    # For monthly we always want date non-null
    month_where = "WHERE date IS NOT NULL"
    month_params = []
    if year:
        month_where += " AND SUBSTR(date,1,4) = ?"
        month_params.append(year)

    if month:
        month_where += " AND SUBSTR(date,6,2) = ?"
        month_params.append(month)

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute(
            f"SELECT COUNT(*) AS total_transactions,"
            f" SUM(CASE WHEN amount > 0 THEN amount ELSE 0 END) AS total_credit,"
            f" SUM(CASE WHEN amount < 0 THEN amount ELSE 0 END) AS total_debit,"
            f" AVG(amount) AS average_amount"
            f" FROM {TABLE_NAME} {base_where}",
            tuple(params),
        )
        totals = cursor.fetchone()

        cursor.execute(
            f"SELECT category, COUNT(*) AS count, SUM(amount) AS total FROM {TABLE_NAME} {base_where} GROUP BY category ORDER BY count DESC",
            tuple(params),
        )
        categories = [dict_from_row(row) for row in cursor.fetchall()]

        cursor.execute(
            f"SELECT type, COUNT(*) AS count, SUM(amount) AS total FROM {TABLE_NAME} {base_where} GROUP BY type ORDER BY SUM(amount) ASC"
            , tuple(params),
        )
        type_totals = [dict_from_row(row) for row in cursor.fetchall()]

        cursor.execute(
            f"SELECT DISTINCT type FROM {TABLE_NAME} WHERE type IS NOT NULL ORDER BY type"
        )
        types = [row[0] for row in cursor.fetchall()]

        cursor.execute(
            f"SELECT SUBSTR(date, 6, 2) AS month, COUNT(*) AS count, SUM(amount) AS total FROM {TABLE_NAME} {month_where} GROUP BY month ORDER BY month DESC LIMIT 12",
            tuple(month_params),
        )
        monthly = [dict_from_row(row) for row in cursor.fetchall()]

        cursor.execute(
            f"SELECT DISTINCT SUBSTR(date,1,4) AS year FROM {TABLE_NAME} WHERE date IS NOT NULL ORDER BY year DESC"
        )
        years = [row[0] for row in cursor.fetchall()]

        cursor.execute(
            f"SELECT DISTINCT SUBSTR(date,1,7) AS month FROM {TABLE_NAME} WHERE date IS NOT NULL ORDER BY month DESC"
        )
        months = [row[0] for row in cursor.fetchall()]

    return jsonify(
        {
            "totals": {
                "total_transactions": totals["total_transactions"],
                "total_credit": totals["total_credit"] or 0,
                "total_debit": totals["total_debit"] or 0,
                "net_total": (totals["total_credit"] or 0) + (totals["total_debit"] or 0),
                "average_amount": totals["average_amount"] or 0,
            },
            "categories": categories,
            "type_totals": type_totals,
            "types": types,
            "years": years,
            "months": months,
            "monthly": monthly,
        }
    )


@app.route("/api/recalculate-balances", methods=["POST"])
def recalculate_balances():
    """Recalculate all balances based on transaction amounts in date order."""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            
            # Get all transactions ordered by date
            cursor.execute(f"SELECT id, amount, date FROM {TABLE_NAME} ORDER BY date ASC")
            transactions = cursor.fetchall()
            
            running_balance = 0.0
            for tx_id, amount, tx_date in transactions:
                running_balance += amount
                cursor.execute(
                    f"UPDATE {TABLE_NAME} SET balance = ? WHERE id = ?",
                    (running_balance, tx_id)
                )
            
            conn.commit()
            return jsonify({
                "status": "success",
                "message": f"Recalculated balances for {len(transactions)} transactions"
            }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/launch-gui", methods=["POST"])
def launch_gui():
    try:
        gui_script = ROOT / "main.py"
        subprocess.Popen(
            ["python", str(gui_script), "gui"],
            cwd=str(ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return jsonify({"status": "launching"}), 202
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    ensure_database()
    app.run(debug=True, port=5000)
