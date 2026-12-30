"""Step 2: build the star schema from the raw table."""
from src.db import connect, run_sql_file


def main() -> None:
    print("Building the star schema (this can take a few minutes)...")
    with connect() as conn:
        run_sql_file(conn, "02_star.sql")
    print("Done: mart.fact_complaint and its four dimension tables are ready.")


if __name__ == "__main__":
    main()
