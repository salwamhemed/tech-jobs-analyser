from ingestion.pipeline import JobPipeline
from ingestion.saver import JobSaver


def main():

    pipeline = JobPipeline()
    saver = JobSaver()

    # Collect and validate jobs from all sources
    all_jobs = pipeline.run()

    # Save unified dataset
    saver.save_processed_jobs(
        all_jobs,
        filename="all_jobs_processed.csv"
    )


if __name__ == "__main__":
    main()