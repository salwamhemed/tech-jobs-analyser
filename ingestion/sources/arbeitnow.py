
from ingestion.client import JobAPIClient
from ingestion.fetcher import JobFetcher
from ingestion.parser import JobParser
from models.job import Job
from config.search_terms import SEARCH_TERMS


class ArbeitnowSource:

    BASE_URL = "https://www.arbeitnow.com/api/job-board-api"

    def __init__(self):

        self.client = JobAPIClient(self.BASE_URL)
        self.fetcher = JobFetcher(self.client)
        self.parser = JobParser()

    def is_technical_job(self, job):

        searchable_text = " ".join([
            str(job.get("title") or ""),
            str(job.get("description") or ""),
            " ".join(job.get("tags") or [])
        ]).lower()

        return any(
            term.lower() in searchable_text
            for term in SEARCH_TERMS
        )

    def fetch_jobs(self):

        all_jobs = self.fetcher.fetch_jobs()

        technical_jobs = [
            job for job in all_jobs
            if self.is_technical_job(job)
        ]

        # Remove duplicate postings.
        unique_jobs = {
            job.get("slug"): job
            for job in technical_jobs
            if job.get("slug")
        }

        filtered_jobs = list(unique_jobs.values())

        print("\n========== ARBEITNOW FILTER ==========")
        print("Retrieved:", len(all_jobs))
        print("Technical jobs:", len(filtered_jobs))
        print("Filtered out:", len(all_jobs) - len(filtered_jobs))

        return filtered_jobs

    def normalize_jobs(self, jobs):

        normalized_jobs = self.parser.parse_jobs(jobs)

        validated_jobs = []

        for job in normalized_jobs:

            job["source"] = "arbeitnow"
            job["source_job_id"] = job["job_id"]
            job["job_id"] = f"arbeitnow:{job['job_id']}"

            validated_job = Job(**job)

            validated_jobs.append(
                validated_job.model_dump()
            )

        return validated_jobs
