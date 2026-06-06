# filename: ai_evaluator.py
import json
import requests
import streamlit as st
from database import DatabaseManager

class AIEvaluator:
    # Siguraduhing mayroon kang 'llama3' sa Ollama, o palitan ito ng model na gamit mo (e.g., 'mistral', 'phi3')
    def __init__(self, ollama_model="llama3"):
        self.db = DatabaseManager()
        self.ollama_model = ollama_model
        self.api_url = "http://localhost:11434/api/generate"

    def evaluate_jobs(self, resume_text: str, status_placeholder=None):
        def log_status(message: str):
            print(message)
            if status_placeholder:
                status_placeholder.write(message)

        # Hihilahin lamang ang mga hindi pa na-scan (match_score == 0) para maiwasan ang redundancy
        jobs = self.db.get_all_jobs(status_filter='Not Applied')
        jobs_to_scan = [job for job in jobs if job['match_score'] == 0]
        
        if not jobs_to_scan:
            log_status("ℹ️ Walang bagong trabaho na kailangang i-scan.")
            return 0

        log_status(f"🧠 Sisimulan ang pagsusuri sa {len(jobs_to_scan)} na trabaho gamit ang Ollama...")
        
        scanned_count = 0
        for index, job in enumerate(jobs_to_scan, start=1):
            
            # Cancellation Button Hook
            if hasattr(st.session_state, 'stop_process') and st.session_state.stop_process:
                log_status("🛑 SIGNAL RECEIVED: Itinigil ng user ang AI evaluation.")
                break

            log_status(f"[{index}/{len(jobs_to_scan)}] Sinusuri ang {job['title']} sa {job['company']}...")

            # Formatting ng prompt payload 
            prompt = f"""
            Ikaw ay isang mahigpit na ATS (Applicant Tracking System).
            Suriin ang Resume laban sa Job Description.
            Mag-output LAMANG ng valid JSON. Huwag magdagdag ng ibang text o markdown tags.
            
            Format na kailangan:
            {{
                "match_score": <integer from 0 to 100>,
                "missing_skills": "<comma separated string ng mga kulang na skills sa resume ko base sa JD>"
            }}

            Job Title: {job['title']}
            Job Description: {job['raw_jd']}

            Resume: {resume_text}
            """

            # Dito binubuo ang JSON data structure sa memorya bago ipadala
            payload = {
                "model": self.ollama_model,
                "prompt": prompt,
                "format": "json", # Pinipilit ang Ollama na mag-output ng JSON
                "stream": False
            }

            try:
                # POST request papunta sa localhost Ollama
                response = requests.post(self.api_url, json=payload, timeout=120)
                
                # BAGONG LOGIC: Kunin ang totoong mensahe ng Ollama kapag 404 Model Not Found
                if response.status_code == 404:
                    error_msg = response.json().get('error', 'Not Found')
                    log_status(f"❌ Ollama API Error: {error_msg}")
                    log_status("⚠️ Pahiwatig: Patakbuhin ang 'ollama pull llama3' sa iyong terminal.")
                    break # Itigil na agad ang loop para hindi mag-error sa lahat ng trabaho

                response.raise_for_status()
                
                # I-parse ang JSON string na ibinalik ng Ollama
                result_data = json.loads(response.json()['response'])
                
                match_score = int(result_data.get('match_score', 0))
                missing_skills = str(result_data.get('missing_skills', 'None'))

                # I-save sa database
                self.db.update_ai_metrics(job['job_id'], match_score, missing_skills)
                scanned_count += 1
                
                log_status(f"   └─ ✅ Resulta: Score: {match_score}% | Missing: {missing_skills[:40]}...")

            except requests.exceptions.ConnectionError:
                log_status("❌ Error: Hindi ma-contact ang Ollama. Siguraduhing nakabukas ang Ollama app.")
                break
            except json.JSONDecodeError:
                log_status(f"⚠️ Error: Hindi sumunod sa JSON format ang AI para sa {job['title']}. Skipped.")
                continue
            except Exception as e:
                log_status(f"⚠️ Unexpected Error: {e}")
                continue

        return scanned_count