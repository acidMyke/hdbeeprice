WORKER_CALLBACK_BASE_PATH = "api/ml-worker"
WORKER_CALLBACK_HEARTBEAT_PATH = "/{machine_id}/heartbeat"
WORKER_CALLBACK_CLAIMJOB_PATH = "/{machine_id}/claimjob"

WORKER_CALLBACK_STATUS_PATH = "/{job_id}/status/{status}"
WORKER_CALLBACK_PROGRESS_PATH = "/{job_id}/progress"
WORKER_CALLBACK_ARTIFACTS_PATH = "/{job_id}/artifacts"
WORKER_CALLBACK_ARTIFACT_PATH = "/{job_id}/artifacts/{filepath}"

WORKER_MACHINE_ID_HEADER = "x-machine-id"

WORKER_DATA_PATH = "api/ml-data/"
WORKER_GET_DATA_PATH = "/{dataset_id}"
