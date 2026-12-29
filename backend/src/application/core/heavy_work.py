from threading import Lock

# Hold this lock during work that needs a lot of memory (data import, model loading), so
# that only one runs at a time. It only works within one process: the production server
# has 1 GB of RAM and must keep a single uvicorn worker
heavy_work_lock = Lock()
