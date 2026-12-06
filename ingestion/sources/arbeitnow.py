from ingestion.client import JobAPIClient
from ingestion.fetcher import JobFetcher
from ingestion.parser import JobParser
from models.job import Job


class ArbeitnowSource:

    BASE_URL = "https://www.arbeitnow.com/api/job-board-api"

    def __init__(self):

        self.client = JobAPIClient(self.BASE_URL)
        self.fetcher = JobFetcher(self.client)
        self.parser = JobParser()

    def fetch_jobs(self):

        return self.fetcher.fetch_jobs()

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