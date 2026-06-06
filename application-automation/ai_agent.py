# filename: ai_agent.py
import json
import ollama
from pydantic import BaseModel, Field
from database import DatabaseManager

class JobEvaluationSchema(BaseModel):
    fit_score: int = Field(description="A matching score from 0 to 100 based on the candidate's fit for the role.")
    reasoning: str = Field(description="A 1-sentence brief explanation of why this score was given.")
    cover_letter: str = Field(description="A tailored, professional cover letter or application message matching the candidate's skills to the JD.")

class AIAgent:
    def __init__(self, model_name: str = "phi3"):
        self.model_name = model_name
        self.db = DatabaseManager()
        self.my_resume_context = """
        Name: Charles Francis Brecio
        Profile: IT Graduate / Systems Analyst / Lead Frontend Developer
        Skills: JavaScript, ReactJS, React Native Expo, Tailwind CSS, HTML, CSS.
        Backend/Automation: Python scripting, automation workflows, Playwright/Selenium, SQL databases (SQLite).
        AI/Hardware: Computer Vision (YOLO training/deployment), IoT (Raspberry Pi 5, ESP32).
        Experience: Front-end Developer Intern for a local government unit (built a web-based HRMS system). Lead developer for an IoT agricultural capstone project.
        Style: Results-driven, direct, clear, and logical.
        """

    def evaluate_scraped_jobs(self, status_placeholder=None):
        """
        Tumatanggap ng status_placeholder para sa real-time UI logging sa Streamlit.
        """
        def log_status(message: str):
            print(message)
            if status_placeholder:
                status_placeholder.write(message)

        scraped_jobs = self.db.get_jobs_by_status("scraped")
        
        if not scraped_jobs:
            log_status("ℹ️ No new scraped jobs found in the database to evaluate.")
            return

        log_status(f"🤖 Found {len(scraped_jobs)} jobs. Booting up Ollama ({self.model_name})...")

        for job in scraped_jobs:
            log_status(f"🧠 AI is analyzing: '{job['title']}' at '{job['company']}'...")
            
            prompt = f"""
            You are an expert ATS and Career Coach. Analyze the Job Description against the Resume.
            [CANDIDATE RESUME] {self.my_resume_context}
            [JOB DESCRIPTION] Title: {job['title']} | Company: {job['company']} | Description: {job['raw_jd']}
            """

            try:
                response = ollama.chat(
                    model=self.model_name,
                    messages=[{"role": "user", "content": prompt}],
                    format=JobEvaluationSchema.model_json_schema(),
                    options={"temperature": 0.2}
                )

                result_data = json.loads(response['message']['content'])
                fit_score = result_data.get("fit_score", 0)
                generated_text = result_data.get("cover_letter", "")
                reasoning = result_data.get("reasoning", "")

                log_status(f"📊 Result for {job['company']}: Score {fit_score}% | {reasoning}")

                new_status = "ready_to_review" if fit_score >= 70 else "rejected_by_ai"

                self.db.update_job_ai_evaluation(
                    job_id=job['id'], fit_score=fit_score, generated_text=generated_text, status=new_status
                )

            except Exception as e:
                log_status(f"❌ Error during Ollama process: {e}")