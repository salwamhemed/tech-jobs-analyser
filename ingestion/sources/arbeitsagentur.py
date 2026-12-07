
import base64
import time
import requests

from config.search_terms import SEARCH_TERMS
from ingestion.parser import JobParser
from models.job import Job


class ArbeitsagenturSource:

    BASE_URL = (
        "https://rest.arbeitsagentur.de/"
        "jobboerse/jobsuche-service"
    )

    API_HEADERS = {
        "X-API-Key": "jobboerse-jobsuche",
        "Accept": "application/json",
        "User-Agent": "TechJobsAnalyser/1.0"
    }

    def __init__(
        self,
        page_size=100,
        timeout=30,
        max_pages=1,
        max_jobs=20
    ):
        self.page_size = page_size
        self.timeout = timeout
        self.max_pages = max_pages
        self.max_jobs = max_jobs

        self.session = requests.Session()
        self.session.headers.update(self.API_HEADERS)

        self.parser = JobParser()

    # ==========================================
    # API REQUESTS
    # ==========================================

    def _get(self, url, params=None):

        response = self.session.get(
            url,
            params=params,
            timeout=self.timeout
        )

        response.raise_for_status()

        return response.json()

    def fetch_search_page(self, query, page=1):

        url = f"{self.BASE_URL}/pc/v6/jobs"

        params = {
            "was": query,
            "angebotsart": 1,
            "page": page,
            "size": self.page_size
        }

        return self._get(url, params)

    # ==========================================
    # SEARCH AND PAGINATION
    # ==========================================

    def fetch_search_results(self, query):

        all_results = []
        page = 1

        while True:

            print(f"  Searching page {page}: {query}")

            response = self.fetch_search_page(
                query=query,
                page=page
            )

            results = response.get("ergebnisliste", [])

            if not results:
                break

            all_results.extend(results)

            max_results = response.get("maxErgebnisse", 0)

            if max_results and len(all_results) >= max_results:
                break

            if (
                self.max_pages is not None
                and page >= self.max_pages
            ):
                break

            page += 1

        return all_results

    # ==========================================
    # JOB DETAILS
    # ==========================================

    def fetch_job_details(self, reference_number):

        encoded_reference = base64.b64encode(
            reference_number.encode("utf-8")
        ).decode("utf-8")

        url = (
            f"{self.BASE_URL}/pc/v4/jobdetails/"
            f"{encoded_reference}"
        )

        return self._get(url)

    # ==========================================
    # COLLECT AND DEDUPLICATE
    # ==========================================

    def collect_search_results(self):

        all_jobs = []

        for term in SEARCH_TERMS:

            print(f"\nSearching for: {term}")

            try:

                results = self.fetch_search_results(term)

                print(f"  Retrieved: {len(results)}")

                all_jobs.extend(results)

            except requests.exceptions.RequestException as error:

                print(f"  Search failed: {error}")

            time.sleep(2)

        unique_jobs = {
            job["referenznummer"]: job
            for job in all_jobs
            if job.get("referenznummer")
        }

        print("\n========== DEDUPLICATION ==========")
        print("Search results:", len(all_jobs))
        print("Unique jobs:", len(unique_jobs))
        print(
            "Duplicates removed:",
            len(all_jobs) - len(unique_jobs)
        )

        return list(unique_jobs.values())

    # ==========================================
    # COMPLETE COLLECTION
    # ==========================================

    def fetch_jobs(self):

        search_jobs = self.collect_search_results()

        if self.max_jobs is not None:
            search_jobs = search_jobs[:self.max_jobs]

        print("\n========== FETCHING JOB DETAILS ==========")
        print("Jobs selected:", len(search_jobs))

        raw_jobs = []

        for index, job in enumerate(search_jobs, start=1):

            reference = job["referenznummer"]

            print(
                f"Fetching details {index}/{len(search_jobs)}"
            )

            details = {}

            try:

                details = self.fetch_job_details(reference)

            except requests.exceptions.RequestException as error:

                print(
                    f"Could not retrieve {reference}: {error}"
                )

            raw_jobs.append({
                "search_result": job,
                "details": details
            })

            time.sleep(0.2)

        return raw_jobs

    # ==========================================
    # NORMALIZATION
    # ==========================================

    def normalize_job(self, raw_record):

        listing = raw_record.get("search_result", {})
        details = raw_record.get("details", {})

        job = {**listing, **details}

        reference = job.get("referenznummer", "")

        locations = []

        for item in job.get("stellenlokationen") or []:

            address = item.get("adresse") or {}

            locations.append({
                "city": address.get("ort"),
                "region": address.get("region"),
                "postal_code": address.get("plz"),
                "country": address.get("land"),
                "latitude": item.get("breite"),
                "longitude": item.get("laenge")
            })

        cities = list(dict.fromkeys(
            item["city"]
            for item in locations
            if item.get("city")
        ))

        description_raw = (
            job.get("stellenangebotsBeschreibung") or ""
        )

        description_clean = self.parser.clean_text(
            description_raw
        )

        schedule_fields = {
            "arbeitszeitVollzeit": "full-time",
            "arbeitszeitTeilzeitVormittag": "part-time morning",
            "arbeitszeitTeilzeitNachmittag": "part-time afternoon",
            "arbeitszeitTeilzeitAbend": "part-time evening",
            "arbeitszeitTeilzeitFlexibel": "flexible part-time",
            "arbeitszeitSchichtNachtWochenende": "shift/night/weekend"
        }

        work_schedules = [
            label
            for field, label in schedule_fields.items()
            if job.get(field) is True
        ]

        return {
            "job_id": f"arbeitsagentur:{reference}",
            "source": "arbeitsagentur",
            "source_job_id": reference,
            "title": self.parser.clean_text(
                job.get("stellenangebotsTitel")
            ),
            "company": self.parser.clean_text(
                job.get("firma")
            ),
            "occupation": self.parser.clean_text(
                job.get("hauptberuf")
            ),
            "location": ", ".join(cities),
            "countries": list(dict.fromkeys(
                item["country"]
                for item in locations
                if item.get("country")
            )),
            "locations": locations,
            "description_raw": description_raw,
            "description_clean": description_clean,
            "description": description_clean,
            "detected_language": self.parser.detect_language(
                description_clean
            ),
            "date_posted": job.get(
                "datumErsteVeroeffentlichung"
            ),
            "publication_date": (
                job.get("veroeffentlichungszeitraum") or {}
            ).get("von"),
            "last_modified": job.get("aenderungsdatum"),
            "url": None,
            "home_office_possible": job.get(
                "homeofficemoeglich"
            ),
            "home_office_type": job.get("homeofficetyp"),
            "contract_duration": job.get("vertragsdauer"),
            "salary_information": job.get("verguetungsangabe"),
            "work_schedules": work_schedules,
            "occupations": job.get("alleBerufe") or [],
            "employment_category": job.get(
                "stellenangebotsart"
            )
        }

    def normalize_jobs(self, raw_jobs):

        validated_jobs = []

        for raw_job in raw_jobs:

            normalized_job = self.normalize_job(raw_job)

            validated_job = Job(**normalized_job)

            validated_jobs.append(
                validated_job.model_dump()
            )

        return validated_jobs
