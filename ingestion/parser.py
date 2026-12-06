import re
import html
import pandas as pd
from langdetect import detect, LangDetectException


class JobParser:

    def clean_text(self, text):
        """Remove HTML tags, decode HTML entities and normalize whitespace."""

        if text is None:
            return ""

        if not isinstance(text, str):
            text = str(text)

        if not text.strip():
            return ""

        # Decode HTML entities (including encoded HTML tags)
        for _ in range(2):
            decoded_text = html.unescape(text)

            if decoded_text == text:
                break

            text = decoded_text

        # Remove HTML tags
        text = re.sub(r"<[^>]+>", " ", text)

        # Decode remaining HTML entities
        text = html.unescape(text)

        # Normalize whitespace
        text = re.sub(r"\s+", " ", text)

        return text.strip()

    def detect_language(self, text):
        """Detect the language of a job description."""

        if len(text) < 50:
            return "unknown"

        try:
            return detect(text[:5000])

        except LangDetectException:
            return "unknown"

    def parse_job(self, job: dict) -> dict:
        """Convert an API job into our standardized job structure."""

        # Clean text fields
        title = self.clean_text(job.get("title"))
        company = self.clean_text(job.get("company_name"))
        location = self.clean_text(job.get("location"))
        description = self.clean_text(job.get("description"))

        # Build standardized record
        return {
            "job_id": str(job.get("slug", "")).strip(),
            "title": title,
            "company": company,
            "location": location,
            "description": description,
            "detected_language": self.detect_language(description),
            "date_posted": job.get("created_at"),
            "url": job.get("url"),
            "remote": job.get("remote", False),
            "tags": job.get("tags") or [],
            "job_types": job.get("job_types") or [],
        }

    def parse_jobs(self, jobs):
        """Process a list of job postings."""

        return [
            self.parse_job(job)
            for job in jobs
        ]