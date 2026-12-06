import base64
import time
import requests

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
        "User-Agent": "JobsAnalyser/1.0"
    }

    def __init__(self, page_size=10, timeout=30):
        self.page_size = page_size
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(self.API_HEADERS)
        self.parser = JobParser()

    def _get(self, url, params=None):
        response = self.session.get(
            url,
            params=params,
            timeout=self.timeout
        )
        response.raise_for_status()
        return response.json()

    def fetch_search_page(self, query, location=None, page=1):
        url = f"{self.BASE_URL}/pc/v6/jobs"

        params = {
            "was": query,
            "angebotsart": 1,
            "page": page,
            "size": self.page_size
        }

        if location:
            params["wo"] = location

        return self._get(url, params)
    def fetch_search_results(
        self,
        query,
        location=None,
        max_pages=1
    ):
        all_results = []
        page = 1

        while True:
            print(
                f"Fetching search results: {query} | page {page}"
            )

            response_data = self.fetch_search_page(
                query=query,
                location=location,
                page=page
            )

            results = response_data.get("ergebnisliste", [])

            if not results:
                break

            all_results.extend(results)

            if max_pages is not None and page >= max_pages:
                break

            if len(all_results) >= response_data.get(
                "maxErgebnisse", float("inf")
            ):
                break

            page += 1

        return all_results

    def fetch_job_details(self, reference_number):
        encoded_reference = base64.b64encode(
            reference_number.encode("utf-8")
        ).decode("utf-8")

        url = f"{self.BASE_URL}/pc/v4/jobdetails/{encoded_reference}"

        return self._get(url)
    
    def fetch_details_for_jobs(self, search_jobs):
        raw_jobs = []

        for index, job in enumerate(search_jobs, start=1):

            reference_number = job.get("referenznummer")

            if not reference_number:
                continue

            print(
                f"Fetching details for job "
                f"{index}/{len(search_jobs)}: {reference_number}"
            )

            details = {}

            try:
                details = self.fetch_job_details(reference_number)
                time.sleep(0.2)

            except requests.exceptions.RequestException as error:
                print(
                    f"Could not retrieve details for "
                    f"{reference_number}: {error}"
                )

            raw_jobs.append({
                "search_result": job,
                "details": details
            })

        return raw_jobs

    def fetch_jobs(
        self,
        query="Software Engineer",
        location=None,
        max_pages=1
    ):
        raw_jobs = []
        page = 1

        while True:
            print(f"Fetching page {page}...")

            response_data = self.fetch_search_page(
                query=query,
                location=location,
                page=page
            )

            results = response_data.get("ergebnisliste", [])

            if not results:
                print("No jobs found on this page.")
                break

            for job in results:
                reference_number = job.get("referenznummer")
                details = {}

                if reference_number:
                    try:
                        details = self.fetch_job_details(reference_number)
                        time.sleep(0.2)
                    except requests.exceptions.RequestException as error:
                        print(
                            f"Could not retrieve details for "
                            f"{reference_number}: {error}"
                        )

                raw_jobs.append({
                    "search_result": job,
                    "details": details
                })

            print(f"Retrieved {len(results)} jobs from page {page}.")

            if max_pages is not None and page >= max_pages:
                break

            if len(raw_jobs) >= response_data.get(
                "maxErgebnisse", float("inf")
            ):
                break

            page += 1

        return raw_jobs

    def normalize_job(self, raw_record):
        listing = raw_record.get("search_result", {})
        details = raw_record.get("details", {})

        job = {**listing, **details}

        reference_number = job.get("referenznummer", "")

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

        location_text = ", ".join(cities)

        description_raw = (
            job.get("stellenangebotsBeschreibung") or ""
        )

        description_clean = self.parser.clean_text(description_raw)

        work_schedules = []

        schedule_fields = {
            "arbeitszeitVollzeit": "full-time",
            "arbeitszeitTeilzeitVormittag": "part-time morning",
            "arbeitszeitTeilzeitNachmittag": "part-time afternoon",
            "arbeitszeitTeilzeitAbend": "part-time evening",
            "arbeitszeitTeilzeitFlexibel": "flexible part-time",
            "arbeitszeitSchichtNachtWochenende": "shift/night/weekend"
        }

        for field, label in schedule_fields.items():
            if job.get(field) is True:
                work_schedules.append(label)

        return {
            "job_id": f"arbeitsagentur:{reference_number}",
            "source": "arbeitsagentur",
            "source_job_id": reference_number,
            "title": self.parser.clean_text(
                job.get("stellenangebotsTitel")
            ),
            "company": self.parser.clean_text(job.get("firma")),
            "occupation": self.parser.clean_text(
                job.get("hauptberuf")
            ),
            "location": location_text,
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
            "date_posted": job.get("datumErsteVeroeffentlichung"),
            "publication_date": (
                job.get("veroeffentlichungszeitraum") or {}
            ).get("von"),
            "last_modified": job.get("aenderungsdatum"),
            "url": None,
            "home_office_possible": job.get("homeofficemoeglich"),
            "home_office_type": job.get("homeofficetyp"),
            "contract_duration": job.get("vertragsdauer"),
            "salary_information": job.get("verguetungsangabe"),
            "work_schedules": work_schedules,
            "occupations": job.get("alleBerufe") or [],
            "employment_category": job.get("stellenangebotsart")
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