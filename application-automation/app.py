# filename: app.py
import streamlit as st
import pandas as pd
import asyncio
from database import DatabaseManager
from scraper import JobScraper
from ai_evaluator import AIEvaluator
# from ai_evaluator import AIEvaluator # (Iko-connect natin ito sa Phase 3)

# 1. Initialize System State & Database
db = DatabaseManager()

if 'stop_process' not in st.session_state:
    st.session_state.stop_process = False

st.set_page_config(page_title="AI Job CRM", layout="wide", page_icon="💼")

# ==========================================
# SIDEBAR: Profile & Settings
# ==========================================
with st.sidebar:
    st.header("📄 Iyong Profile")
    st.markdown("I-paste ang text ng iyong resume dito para magamit ng AI sa pagsusuri.")
    
    resume_input = st.text_area("Resume Text:", height=400, placeholder="E.g., 4th Year IT Student with experience in React, Python, and Playwright...")
    if resume_input:
        st.session_state['resume_text'] = resume_input
    
    st.divider()
    st.header("⚙️ Danger Zone")
    st.markdown("Linisin ang database kung gusto mong magsimula ulit.")
    if st.button("🗑️ Burahin Lahat ng Data (Reset)", type="primary"):
        db.clear_all_data()
        st.success("✅ Database Wiped! Nagsisimula ka na sa zero.")
        st.rerun()

# ==========================================
# MAIN DASHBOARD
# ==========================================
st.title("🚀 Personal AI Job CRM")

# Gumamit tayo ng Tabs para malinis tingnan ang system
tab1, tab2, tab3 = st.tabs(["🔍 1. Job Sourcing & AI", "📋 2. CRM Tracker", "📊 3. Analytics (Soon)"])

# ------------------------------------------
# TAB 1: Sourcing & AI Filtering
# ------------------------------------------
with tab1:
    st.subheader("Target Job Parameters")
    
    # Input Row
    col1, col2, col3 = st.columns(3)
    with col1:
        job_keyword = st.text_input("Job Keyword", "React Developer")
    with col2:
        job_location = st.text_input("Location", "Philippines")
    with col3:
        # Platform Selector (Para sa Request #2 mo)
        platform = st.selectbox("Platform", ["LinkedIn", "JobStreet", "Indeed"])
        
    st.markdown("---")
    
    # Action Buttons Row
    act1, act2, act3 = st.columns(3)
    
    with act1:
        if st.button("🕸️ 1. Simulan ang Scrape", use_container_width=True):
            st.session_state.stop_process = False
            with st.status(f"Nag-i-scrape sa {platform}...", expanded=True) as status_box:
                scraper = JobScraper()
                # Papasa natin ang platform parameter mamaya sa scraper logic
                new_jobs = asyncio.run(scraper.scrape(job_keyword, job_location, platform, status_placeholder=status_box))
                status_box.update(label=f"✅ Scraping Done! {new_jobs} bagong trabaho ang nai-save.", state="complete")
            st.rerun()
            
    with act2:
        if st.button("🧠 2. Patakbuhin ang AI Matcher", use_container_width=True, type="primary"):
            if 'resume_text' not in st.session_state or not st.session_state['resume_text'].strip():
                st.error("⚠️ Ilagay muna ang iyong Resume sa Sidebar bago patakbuhin ang AI!")
            else:
                st.session_state.stop_process = False
                with st.status("Pinapagana ang AI Analyzer...", expanded=True) as ai_status_box:
                    evaluator = AIEvaluator(ollama_model="llama3") # Palitan kung ibang model ang naka-install sayo
                    scanned = evaluator.evaluate_jobs(st.session_state['resume_text'], status_placeholder=ai_status_box)
                    ai_status_box.update(label=f"✅ Pagsusuri Tapos! {scanned} na trabaho ang na-evaluate.", state="complete")
                st.rerun()
                
    with act3:
        # Cancellation Button (Para sa Request #5 mo)
        if st.button("🛑 3. Ikhansela ang Proseso", use_container_width=True):
            st.session_state.stop_process = True
            st.error("⚠️ Ipinadala ang Stop Signal. Hihinto ang proseso pagkatapos ng kasalukuyang loop.")

    st.markdown("---")
    st.subheader("Raw Data (Not Applied Yet)")
    
    # I-display lamang ang mga trabahong bagong scrape at hindi pa ina-applyan
    jobs = db.get_all_jobs(status_filter='Not Applied')
    if jobs:
        df = pd.DataFrame(jobs)
        # Ayusin ang pagkakasunod-sunod ng columns para mas madaling basahin
        display_df = df[['title', 'company', 'location', 'match_score', 'missing_skills', 'source', 'date_scraped']]
        st.dataframe(display_df, use_container_width=True)
    else:
        st.info("Walang nakitang trabaho sa database. Subukang mag-scrape!")

# ------------------------------------------
# TAB 2: Kanban CRM Tracker
# ------------------------------------------
with tab2:
    st.subheader("Application Pipeline")
    st.markdown("Dito mapupunta ang mga trabaho matapos mong i-approve at i-auto-apply.")
    
    # Kanban Board Layout
    k_col1, k_col2, k_col3, k_col4 = st.columns(4)
    
    with k_col1:
        st.markdown("### 📤 Applied")
        applied_jobs = pd.DataFrame(db.get_all_jobs(status_filter='Applied'))
        if not applied_jobs.empty:
            st.dataframe(applied_jobs[['title', 'company']], hide_index=True)
        else:
            st.caption("Walang laman.")
            
    with k_col2:
        st.markdown("### 🗣️ Interview")
        interview_jobs = pd.DataFrame(db.get_all_jobs(status_filter='Interview'))
        if not interview_jobs.empty:
            st.dataframe(interview_jobs[['title', 'company']], hide_index=True)
        else:
            st.caption("Walang laman.")
            
    with k_col3:
        st.markdown("### ❌ Rejected")
        rejected_jobs = pd.DataFrame(db.get_all_jobs(status_filter='Rejected'))
        if not rejected_jobs.empty:
            st.dataframe(rejected_jobs[['title', 'company']], hide_index=True)
        else:
            st.caption("Walang laman.")
            
    with k_col4:
        st.markdown("### 🗄️ Archived")
        archived_jobs = pd.DataFrame(db.get_all_jobs(status_filter='Archived'))
        if not archived_jobs.empty:
            st.dataframe(archived_jobs[['title', 'company']], hide_index=True)
        else:
            st.caption("Walang laman.")

# ------------------------------------------
# TAB 3: Analytics
# ------------------------------------------
with tab3:
    st.subheader("Job Market Insights")
    st.info("Bubuin natin ang mga graphs at salary average charts dito sa Phase 4!")