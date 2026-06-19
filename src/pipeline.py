"""Event Ticket System data pipeline.

Creates the sales table, loads third-party CSV sales records into MySQL,
and displays the most popular ticket events from the past month.
"""

import csv
from datetime import datetime
import os
from pathlib import Path
from typing import Iterable, List, Tuple

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import Error

BASE_DIR = Path(__file__).resolve().parents[1]


def get_db_connection():
    """Create and return a MySQL database connection."""
    # env_path = Path(__file__).resolve().parent.parent / ".env"
    # load_dotenv(dotenv_path=env_path)
    load_dotenv()
    try:
        user = os.getenv("DB_USER")
        print(user)
        password = os.getenv("DB_PASSWORD")
        print(password)
        host = os.getenv("DB_HOST")
        print(host)
        port = os.getenv("DB_PORT")
        print(port)
        database = os.getenv("DB_NAME")
        print(database)
        connection = mysql.connector.connect(
            user = user,
            password = password,
            host = host,
            port=int(port),
            database=database
        )

        return connection
    except Error as error:
        print("Error while connecting to database for ticket pipeline:", error)
        raise


def create_sales_table(connection) -> None:
    """Create the sales table using the DDL script."""
    ddl_path = BASE_DIR / "sql" / "create_sales_table.sql"
    ddl_script = ddl_path.read_text()

    cursor = connection.cursor()
    try:
        for statement in ddl_script.split(";"):
            statement = statement.strip()
            if statement:
                cursor.execute(statement)
        connection.commit()
        print("Sales table created successfully.")
    finally:
        cursor.close()


def normalize_row(row: dict) -> Tuple:
    """Convert CSV string values into database-ready values."""
    return (
        int(row["ticket_id"]),
        int(datetime.strptime(row["trans_date"], "%Y-%m-%d").strftime("%Y%m%d")),
        # int(row["trans_date"]),
        int(row["event_id"]),
        row["event_name"].strip(),
        row["event_date"].strip(),
        row["event_type"].strip(),
        row["event_city"].strip(),
        int(row["customer_id"]),
        float(row["price"]),
        int(row["num_tickets"])
    )


def load_third_party(connection, file_path_csv: str) -> int:
    """Load third-party vendor CSV records into the sales table."""
    csv_path = Path(file_path_csv)
    if not csv_path.is_absolute():
        csv_path = BASE_DIR / csv_path

    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    insert_statement = """
        INSERT INTO sales (
            ticket_id, trans_date, event_id, event_name, event_date,
            event_type, event_city, customer_id, price, num_tickets
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    cursor = connection.cursor()
    loaded_count = 0
    try:
        with csv_path.open(newline="", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file, fieldnames=[
            "ticket_id",
            "trans_date",
            "event_id",
            "event_name",
            "event_date",
            "event_type",
            "event_city",
            "customer_id",
            "price",
            "num_tickets",
        ])
            records = [normalize_row(row) for row in reader]

        if records:
            cursor.executemany(insert_statement, records)
            loaded_count = cursor.rowcount

        connection.commit()
        print(f"Loaded {loaded_count} records from {csv_path}.")
        return loaded_count
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()


def query_popular_tickets(connection) -> List[Tuple[str, int]]:
    """Return the most popular events based on total tickets sold in the past month.

    Uses the latest transaction date in the table as the anchor date. This makes the
    query work with historical project datasets instead of depending on today's date.
    """
    sql_statement = """
        SELECT
            event_name,
            SUM(num_tickets) AS total_tickets_sold
        FROM sales
        WHERE STR_TO_DATE(CAST(trans_date AS CHAR), '%Y%m%d') >= (
            SELECT DATE_SUB(MAX(STR_TO_DATE(CAST(trans_date AS CHAR), '%Y%m%d')), INTERVAL 1 MONTH)
            FROM sales
        )
        GROUP BY event_name
        ORDER BY total_tickets_sold DESC, event_name ASC
        LIMIT 3;
    """

    cursor = connection.cursor()
    try:
        cursor.execute(sql_statement)
        return cursor.fetchall()
    finally:
        cursor.close()


def display_popular_tickets(records: Iterable[Tuple[str, int]]) -> None:
    """Print popular ticket results in a user-friendly format."""
    print("\nHere are the most popular tickets in the past month:")
    for event_name, total_tickets_sold in records:
        print(f"- {event_name} ({total_tickets_sold} tickets sold)")


def main() -> None:
    csv_file_path = os.getenv("CSV_FILE_PATH", "data/third_party_sales_1.csv")

    connection = get_db_connection()
    try:
        create_sales_table(connection)
        load_third_party(connection, csv_file_path)
        popular_tickets = query_popular_tickets(connection)
        display_popular_tickets(popular_tickets)
    finally:
        if connection and connection.is_connected():
            connection.close()
            print("\nDatabase connection closed.")


if __name__ == "__main__":
    main()
