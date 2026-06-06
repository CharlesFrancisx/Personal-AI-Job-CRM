# filename: scraper.py
import asyncio
import uuid
import os
import streamlit as st
from playwright.async_api import async_playwright
from playwright_stealth import Stealth
from database import DatabaseManager

class JobScraper:
    def __init__(self):
        self.db = DatabaseManager()

    async def scrape(self, keyword: str, location: str, platform: str, status_placeholder=None):
        def log_status(message: str):
            print(message)
            if status_placeholder:
                status_placeholder.write(message)

        async with async_playwright() as p:
            log_status(f"🌐 Kumokonekta sa secure browser para sa {platform}...")
            
            project_dir = os.path.dirname(os.path.abspath(__file__))
            user_data_dir = os.path.join(project_dir, "secure_bot_profile")

            browser_context = await p.chromium.launch_persistent_context(
                user_data_dir=user_data_dir,
                channel="chrome", 
                headless=False,   
                ignore_default_args=["--enable-automation"],
                args=[
                    "--start-maximized",
                    "--profile-directory=Default",
                    "--disable-blink-features=AutomationControlled"
                ]
            )
            
            page = browser_context.pages[0] if browser_context.pages else await browser_context.new_page()
            await Stealth().apply_stealth_async(page)

            formatted_keyword = keyword.replace(' ', '%20')
            formatted_location = location.replace(' ', '%20')
            
            count = 0

            if platform == "LinkedIn":
                search_url = f"https://www.linkedin.com/jobs/search/?keywords={formatted_keyword}&location={formatted_location}"
                log_status(f"🔍 Naghahanap sa LinkedIn para sa '{keyword}'...")
                await page.goto(search_url)
                await page.wait_for_timeout(3000) 

                # ==========================================
                # AUTO-SCROLL LOGIC (Para ma-load lahat)
                # ==========================================
                log_status("🔄 Ini-scroll pababa ang listahan para i-trigger ang lazy-loading...")
                for _ in range(5): # Mag-scroll ng 5 beses para umabot sa ilalim ng pahina
                    await page.evaluate("""
                        const container = document.querySelector('.jobs-search-results-list') || document.querySelector('.scaffold-layout__list-container');
                        if (container) {
                            container.scrollTo(0, container.scrollHeight);
                        }
                    """)
                    await page.wait_for_timeout(1500) # Maghintay sa network na i-load ang bagong batch

                # Kuhanin na ang lahat ng nag-load (Target: ~25 na trabaho)
                job_items = await page.query_selector_all('.scaffold-layout__list-container .jobs-search-results__list-item')
                if not job_items:
                    job_items = await page.query_selector_all('.job-card-container')

                log_status(f"📋 Nakahanap ng {len(job_items)} postings. Nagsisimula ng extraction...")
                
                # Tinanggal na ang [:5] limit. Ipoproseso na ang lahat.
                for index, item in enumerate(job_items, start=1): 
                    
                    if hasattr(st.session_state, 'stop_process') and st.session_state.stop_process:
                        log_status("🛑 SIGNAL RECEIVED: Itinigil ng user ang scraping. Ligtas na isinasara...")
                        break

                    try:
                        await item.scroll_into_view_if_needed() # Siguraduhing kita ang element bago i-click
                        await item.click()
                        await page.wait_for_timeout(2500) 

                        title_elem = await page.query_selector('.job-details-jobs-unified-top-card__job-title')
                        company_elem = await page.query_selector('.job-details-jobs-unified-top-card__company-name')
                        metadata_elem = await page.query_selector('.job-details-jobs-unified-top-card__job-insight')
                        description_panel = await page.query_selector('#job-details')

                        title = (await title_elem.inner_text()).strip() if title_elem else "Unknown Title"
                        company = (await company_elem.inner_text()).strip() if company_elem else "Unknown Company"
                        raw_jd = (await description_panel.inner_text()).strip() if description_panel else "Description text could not be processed."
                        
                        salary_text = "Not Disclosed"
                        work_setup = "Unknown"

                        if metadata_elem:
                            meta_text = await metadata_elem.inner_text()
                            if "₱" in meta_text or "PHP" in meta_text:
                                salary_text = meta_text.strip()
                            if "Remote" in meta_text: work_setup = "Remote"
                            elif "Hybrid" in meta_text: work_setup = "Hybrid"
                            elif "On-site" in meta_text: work_setup = "On-site"

                        current_url = page.url
                        job_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{title}{company}"))

                        inserted = self.db.insert_scraped_job(
                            job_id=job_id, title=title, company=company, location=location,
                            salary=salary_text, source=platform, url=current_url, raw_jd=raw_jd, work_setup=work_setup
                        )
                        
                        if inserted:
                            count += 1
                            log_status(f"[{index}/{len(job_items)}] ✅ BAGO: {title} sa {company}")
                        else:
                            log_status(f"[{index}/{len(job_items)}] ⏭️ DUPLICATE: {title} sa {company} (Nilagpasan)")

                    except Exception as card_error:
                        log_status(f"[{index}/{len(job_items)}] ⚠️ May problema sa card: {card_error}")
                        continue

            elif platform == "Indeed":
                log_status("🚧 Ang Indeed module ay naka-standby.")
                await page.wait_for_timeout(2000)

            elif platform == "JobStreet":
                log_status("🚧 Ang JobStreet module ay naka-standby.")
                await page.wait_for_timeout(2000)

            log_status("🔒 Isinasara ang bot browser...")
            await browser_context.close()
            return count