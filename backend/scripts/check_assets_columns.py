import os

from sqlalchemy import create_engine, text


def main() -> None:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        raise SystemExit("DATABASE_URL is not set")

    engine = create_engine(url)
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'assets'
                ORDER BY ordinal_position
                """
            )
        ).fetchall()

    present = {r[0] for r in rows}
    wanted = {
        "inactive_reason",
        "inactive_reason_detail",
        "inactive_reason_updated_at",
        "inactive_reason_updated_by",
    }

    missing = sorted(wanted - present)
    print("assets columns:", len(rows))
    print("missing inactive_reason fields:", missing)


if __name__ == "__main__":
    main()

