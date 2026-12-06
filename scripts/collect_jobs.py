import time
import requests

from ingestion.sources.arbeitsagentur import ArbeitsagenturSource
from config.search_terms import SEARCH_TERMS
from ingestion.saver import JobSaver


def main():

    source = ArbeitsagenturSource(page_size=10)
    saver = JobSaver()

    all_jobs = []

    print("\n========== SEARCHING FOR JOBS ==========")

    # STEP 1: Collect search results for all terms
    for term in SEARCH_TERMS:

        print(f"\nSearching for: {term}")

        try:
            results = source.fetch_search_results(
                query=term,
                location=None,
                max_pages=3
            )

            print(f"Search results retrieved: {len(results)}")
            all_jobs.extend(results)

        except requests.exceptions.RequestException as error:
            print(f"Search failed for '{term}': {error}")

        time.sleep(2)

    # STEP 2: Deduplicate search results
    print("\n========== DEDUPLICATION ==========")

    unique_jobs = {}

    for job in all_jobs:
        reference = job.get("referenznummer")

        if reference:
            unique_jobs[reference] = job

    unique_jobs = list(unique_jobs.values())

    print("Raw results:", len(all_jobs))
    print("Unique jobs:", len(unique_jobs))
    print("Duplicates removed:", len(all_jobs) - len(unique_jobs))

    # STEP 3: Fetch details only for unique jobs
    print("\n========== FETCHING JOB DETAILS ==========")

    raw_jobs = source.fetch_details_for_jobs(unique_jobs)

    print("Jobs with detail records:", len(raw_jobs))

    # STEP 4: Normalize jobs
    print("\n========== NORMALIZATION ==========")

    processed_jobs = source.normalize_jobs(raw_jobs)

    print("Processed jobs:", len(processed_jobs))

    # STEP 5: Save data
    print("\n========== SAVING DATA ==========")

    saver.save_raw_jobs(
        raw_jobs,
        filename="arbeitsagentur_jobs_raw.json"
    )

    saver.save_processed_jobs(
        processed_jobs,
        filename="arbeitsagentur_jobs_processed.csv"
    )

    print("\nPipeline completed successfully!")


if __name__ == "__main__":
    main()