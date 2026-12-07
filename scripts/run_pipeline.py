
from ingestion.pipeline import JobPipeline
from ingestion.saver import JobSaver
from ingestion.bigquery_client import BigQueryClient


def main():

    pipeline = JobPipeline()
    saver = JobSaver()
    bigquery_client = BigQueryClient()

    all_jobs = []

    for source in pipeline.sources:

        print(f"\nCollecting {source.__class__.__name__}...")

        raw_jobs = source.fetch_jobs()

        # Save raw records locally.
        filename = (
            f"{source.__class__.__name__.lower()}_raw.json"
        )

        saver.save_raw_jobs(
            raw_jobs,
            filename=filename
        )

        # Normalize and validate records.
        processed_jobs = source.normalize_jobs(raw_jobs)

        print("Retrieved:", len(raw_jobs))
        print("Validated:", len(processed_jobs))

        all_jobs.extend(processed_jobs)

    # Save processed records locally.
    saver.save_processed_jobs(
        all_jobs,
        filename="all_jobs_processed.csv"
    )

    # Upload processed records to BigQuery.
    print("\n========== BIGQUERY UPLOAD ==========")

    bigquery_client.upload_jobs(all_jobs)

    print("\nPipeline completed successfully.")
    print("Total validated jobs:", len(all_jobs))


if __name__ == "__main__":
    main()
