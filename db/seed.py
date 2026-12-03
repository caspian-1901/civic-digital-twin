import random
from services.api.db import get_connection

random.seed(42)

ISSUES = ["pothole", "waterlogging", "garbage"]
SEVERITIES = ["low", "medium", "high"]


def seed_reports():
    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT
                    id,
                    ST_Y(ST_PointOnSurface(geom)) AS lat,
                    ST_X(ST_PointOnSurface(geom)) AS lng
                FROM wards
                ORDER BY id
            """)

            wards = cur.fetchall()

            if len(wards) != 24:
                raise ValueError("Expected 24 Mumbai wards")

            cur.execute("""
                SELECT COUNT(*) AS total
                FROM reports
                WHERE image_path LIKE 'synthetic_seed/%'
            """)

            if cur.fetchone()["total"] > 0:
                print("Seed reports already exist.")
                return

            for i in range(50):
                ward = wards[i % len(wards)]
                issue = random.choice(ISSUES)
                severity = random.choice(SEVERITIES)
                report_count = random.randint(1, 8)

                resolved = i < 15
                age_hours = random.randint(48, 720)

                hours_open = (
                    random.randint(2, age_hours)
                    if resolved else None
                )

                cur.execute("""
                    INSERT INTO reports (
                        ward_id, issue_class, severity,
                        report_count, lat, lng,
                        location, image_path,
                        resolved, created_at, resolved_at
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s,
                        ST_SetSRID(ST_Point(%s, %s), 4326),
                        %s, %s,
                        NOW() - %s * INTERVAL '1 hour',
                        CASE WHEN %s THEN
                            NOW() - %s * INTERVAL '1 hour'
                        ELSE NULL END
                    )
                    RETURNING id, resolved_at
                """, (
                    ward["id"], issue, severity,
                    report_count, ward["lat"], ward["lng"],
                    ward["lng"], ward["lat"],
                    f"synthetic_seed/{i + 1}",
                    resolved, age_hours, resolved,
                    age_hours - (hours_open or 0)
                ))

                report = cur.fetchone()

                if resolved:
                    cur.execute("""
                        INSERT INTO report_resolutions (
                            report_id, resolved_at, hours_open
                        )
                        VALUES (%s, %s, %s)
                    """, (
                        report["id"],
                        report["resolved_at"],
                        hours_open
                    ))

            conn.commit()

            print("Successfully inserted 50 synthetic reports")
            print("Unresolved: 35")
            print("Resolved: 15")
            print("Ward coverage: 24/24")


if __name__ == "__main__":
    seed_reports()
