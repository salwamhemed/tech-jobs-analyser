
from ingestion.sources.arbeitsagentur import (
    ArbeitsagenturSource
)

from ingestion.saver import JobSaver


def main():

    source = ArbeitsagenturSource(
        page_size=10
    )

    print("\n========== FETCHING JOBS ==========")

    raw_jobs = source.fetch_jobs(
        query="Software Engineer",
        location=None,
        max_pages=1
    )

    print("\nRaw jobs retrieved:", len(raw_jobs))

    print("\n========== NORMALIZING JOBS ==========")

    processed_jobs = source.normalize_jobs(raw_jobs)

    print("Processed jobs:", len(processed_jobs))

    if processed_jobs:

        print("\n========== FIRST PROCESSED JOB ==========")

        first_job = processed_jobs[0]

        for key, value in first_job.items():
            print(f"{key}: {value}")

    print("\n========== SAVING DATA ==========")

    saver = JobSaver()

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
