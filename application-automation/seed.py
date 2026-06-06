# filename: seed.py
from database import DatabaseManager

db = DatabaseManager()

# May kasama na itong Location at Salary parameters para sa bagong schema
mock_data = [
    {
        "id": "ind-001",
        "title": "Junior Front-end Developer (React)",
        "company": "Quantum Tech Manila",
        "location": "Quezon City",
        "salary": "PHP 30,000 - 45,000",
        "source": "Indeed",
        "url": "https://indeed.com/sample-1",
        "raw_jd": "Looking for a fresh graduate proficient in ReactJS, Tailwind CSS, and core JavaScript. Knowledge of Git is required."
    }
]

for job in mock_data:
    inserted = db.insert_scraped_job(
        job_id=job["id"],
        title=job["title"],
        company=job["company"],
        location=job["location"],
        salary=job["salary"],
        source=job["source"],
        url=job["url"],
        raw_jd=job["raw_jd"]
    )
    if inserted:
        print(f"Successfully inserted: {job['title']}")

# I-simulate ang AI evaluation
db.update_job_ai_evaluation(
    job_id="ind-001",
    fit_score=88,
    generated_text="Dear Quantum Tech,\n\nI am writing to express interest...",
    status="ready_to_review"
)

print("New database file created with updated schema successfully.")