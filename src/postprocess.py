import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from extract import make_solution  # noqa: E402

DB = ROOT / "data" / "db" / "questions.sqlite"


def main() -> None:
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    rows = list(conn.execute("SELECT * FROM questions"))
    for r in rows:
        d = dict(r)
        d["options"] = {
            "A": d["opt_a"],
            "B": d["opt_b"],
            "C": d["opt_c"],
            "D": d["opt_d"],
        }
        sol = make_solution(d)
        conn.execute("UPDATE questions SET solution=? WHERE id=?", (sol, d["id"]))
    conn.commit()
    cur = conn.execute(
        """
        DELETE FROM questions
        WHERE (stem IS NULL OR length(trim(stem)) < 8)
          AND (opt_a IS NULL OR length(trim(opt_a)) < 1)
          AND (opt_b IS NULL OR length(trim(opt_b)) < 1)
        """
    )
    print("deleted empty", cur.rowcount)
    conn.commit()
    print("remaining", conn.execute("SELECT count(*) FROM questions").fetchone()[0])
    print(
        "with ans",
        conn.execute(
            "SELECT count(*) FROM questions WHERE answer IS NOT NULL AND answer != ''"
        ).fetchone()[0],
    )
    print(
        "by year",
        conn.execute(
            "SELECT year, count(*) FROM questions GROUP BY year ORDER BY year"
        ).fetchall(),
    )
    print(
        "shifts",
        conn.execute(
            "SELECT count(DISTINCT exam_date || '_' || shift) FROM questions"
        ).fetchone()[0],
    )
    conn.close()


if __name__ == "__main__":
    main()
