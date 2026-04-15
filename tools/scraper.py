import httpx
import os
from dotenv import load_dotenv

load_dotenv()

async def scrape_jobs(job_roles: list[str], max_per_role: int = 5) -> list[dict]:
    
    app_id = os.getenv("ADZUNA_APP_ID")
    app_key = os.getenv("ADZUNA_APP_KEY")
    
    if not app_id or not app_key:
        raise ValueError("ADZUNA_APP_ID and ADZUNA_APP_KEY must be set in .env")
    
    all_jobs = []
    
    async with httpx.AsyncClient() as client:
        for role in job_roles:
            url = (
                f"https://api.adzuna.com/v1/api/jobs/us/search/1"
                f"?app_id={app_id}"
                f"&app_key={app_key}"
                f"&what={role.replace(' ', '+')}"
                f"&results_per_page={max_per_role}"
                f"&content-type=application/json"
            )
            
            response = await client.get(url)
            data = response.json()
            
            if response.status_code != 200:
                print(f"[SCRAPER] Adzuna error for '{role}': {data}")
                continue


            for job in data.get("results", []):
                all_jobs.append({
                    "title": job.get("title", "Unknown"),
                    "company": job.get("company", {}).get("display_name", "Unknown"),
                    "url": job.get("redirect_url", ""),
                    "jd_text": job.get("description", "")
                })
    
    return all_jobs


if __name__ == "__main__":
    import asyncio

    async def test():
        jobs = await scrape_jobs(["AI Engineer"], max_per_role=2)
        print(f"\nFound {len(jobs)} jobs\n")
        for job in jobs:
            print("Title  :", job["title"])
            print("Company:", job["company"])
            print("URL    :", job["url"])
            print("JD     :", job["jd_text"][:100], "...")
            print("---")

    asyncio.run(test())


