# Event Ticket System Data Pipeline

This project implements the Data Pipeline Mini Project for an Event Ticket System. It creates a MySQL `sales` table, loads third-party ticket sales data from a CSV file, and displays the top-selling events from the past month.

## Project Structure

```text
event_ticket_pipeline/
├── data/
│   └── third_party_sales_sample.csv
├── logs/
│   └── successful_run_log.txt
├── sql/
│   └── create_sales_table.sql
├── src/
│   └── pipeline.py
├── .env.example
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Table Schema

The MySQL table is named `sales` and contains these columns:

| Column | Type |
|---|---|
| ticket_id | INT |
| trans_date | INT |
| event_id | INT |
| event_name | VARCHAR(50) |
| event_date | DATE |
| event_type | VARCHAR(10) |
| event_city | VARCHAR(20) |
| customer_id | INT |
| price | DECIMAL(10,2) |
| num_tickets | INT |

## Prerequisites

Install these before running the project:

- Docker Desktop
- Python 3.9 or later

## Setup Instructions Using Docker Compose

### 1. Start MySQL with Docker Compose

From the project root, run:

```bash
docker compose up -d
```

This starts a MySQL 8.0 database with these default values:

```text
Host: localhost
Port: 3306
Database: ticket_system
User: ticket_user
Password: ticket_password
Root password: rootpassword
```

Check that the MySQL container is running:

```bash
docker compose ps
```

### 2. Create and activate a Python virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure database connection


The default `.env` already matches the Docker Compose MySQL settings:

```text
DB_HOST=localhost
DB_PORT=3306
DB_USER=ticket_user
DB_PASSWORD=ticket_password
DB_NAME=ticket_system
CSV_FILE_PATH=data/third_party_sales_sample.csv
```

Use the actual third-party CSV file path if your course provided a different CSV file.

## Run the Pipeline

From the project root, run:

```bash
python src/pipeline.py
```

The script will:

1. Connect to the Docker MySQL database.
2. Create the `sales` table using `sql/create_sales_table.sql`.
3. Load CSV records into the `sales` table.
4. Query the top three popular events from the past month.
5. Print the results.

## Verify the Result in MySQL

You can connect to MySQL inside the Docker container:

```bash
docker exec -it event_ticket_mysql mysql -uticket_user -pticket_password ticket_system
```

Then run:

```sql
SELECT COUNT(*) FROM sales;
SELECT * FROM sales LIMIT 10;
```

To manually check popular events:

```sql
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
```

Exit MySQL:

```sql
exit;
```

## Example Output

```text
Sales table created successfully.
Loaded 5 records from data/third_party_sales_sample.csv.

Here are the most popular tickets in the past month:
- Washington Spirits vs Sky Blue FC (11 tickets sold)
- The North American International Auto Show (6 tickets sold)
- Carlisle Ford Nationals (3 tickets sold)

Database connection closed.
```

## Stop or Reset the Database

Stop the MySQL container but keep the database volume:

```bash
docker compose down
```

Stop MySQL and delete the database volume for a clean reset:

```bash
docker compose down -v
```

After resetting, run the pipeline again to recreate and reload the `sales` table.

## Notes

- The `docker-compose.yml` file provides a local MySQL database so the pipeline can be run without manually installing MySQL.
- The `query_popular_tickets()` function uses the latest `trans_date` in the table as the anchor date. This works better for historical course datasets than using the current system date.
- The project uses `mysql-connector-python` to connect to MySQL and insert CSV records programmatically.
