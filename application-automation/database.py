# filename: database.py
import sqlite3
import os
from datetime import datetime

class DatabaseManager:
    def __init__(self, db_name="job_agent.db"):
        self.db_name = db_name
        self._create_table()

    def _get_connection(self):
        return sqlite3.connect(self.db_name)

    def _create_table(self):
        """Lumilikha ng bagong schema na may CRM at Duplicate Detection support."""
        query = """
        CREATE TABLE IF NOT EXISTS jobs (
            job_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            location TEXT,
            work_setup TEXT DEFAULT 'Unknown',
            salary TEXT DEFAULT 'Not Disclosed',
            source TEXT,
            url TEXT,
            raw_jd TEXT,
            status TEXT DEFAULT 'Not Applied', -- Not Applied, Applied, Interview, Rejected, Offer
            match_score INTEGER DEFAULT 0,
            missing_skills TEXT DEFAULT '',
            date_scraped DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(title, company) -- Haharang sa duplicates kahit iba ang source
        )
        """
        with self._get_connection() as conn:
            conn.execute(query)

    def clear_all_data(self):
        """Bura lahat ng records. Para ito sa fresh start na request mo."""
        with self._get_connection() as conn:
            conn.execute("DELETE FROM jobs;")
            return True

    def insert_scraped_job(self, job_id, title, company, location, salary, source, url, raw_jd, work_setup='Unknown') -> bool:
        """Nag-i-insert ng trabaho at tahimik na i-i-ignore ang duplicates."""
        query = """
        INSERT OR IGNORE INTO jobs 
        (job_id, title, company, location, salary, source, url, raw_jd, work_setup)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        with self._get_connection() as conn:
            cursor = conn.execute(query, (job_id, title, company, location, salary, source, url, raw_jd, work_setup))
            # Kung ang rowcount ay 0, ibig sabihin duplicate ito at in-ignore ng database
            return cursor.rowcount > 0 

    def get_all_jobs(self, status_filter=None):
        """Hihilahin ang mga jobs, pwede i-filter base sa status (e.g., 'Not Applied')."""
        query = "SELECT * FROM jobs"
        params = ()
        
        if status_filter:
            query += " WHERE status = ?"
            params = (status_filter,)
            
        query += " ORDER BY date_scraped DESC"
        
        with self._get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def update_job_status(self, job_id: str, new_status: str):
        """Ina-update ang status ng application (CRM update)."""
        query = "UPDATE jobs SET status = ? WHERE job_id = ?;"
        with self._get_connection() as conn:
            conn.execute(query, (new_status, job_id))

    def update_ai_metrics(self, job_id: str, match_score: int, missing_skills: str):
        """Isi-save ang computation ng AI Analyzer."""
        query = "UPDATE jobs SET match_score = ?, missing_skills = ? WHERE job_id = ?;"
        with self._get_connection() as conn:
            conn.execute(query, (match_score, missing_skills, job_id))