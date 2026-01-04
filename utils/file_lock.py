# utils/file_lock.py
# the main purpose of this file is to provide a file lock mechanism for the user pool when running in parallel.
# it will be used to ensure that only one instance of the user pool is running at a time.
# it will be used to ensure that the user pool is not corrupted by multiple instances running at the same time.


from filelock import FileLock, Timeout
from pathlib import Path

class AtomicLock:
    def __init__(self, lock_file_path, timeout=10):
        self.lock_file_path = str(lock_file_path)
        self.timeout = timeout
        self.lock = FileLock(self.lock_file_path, timeout=self.timeout)

    def acquire(self):
        try:
            self.lock.acquire()
        except Timeout:
            raise TimeoutError(f"Failed to acquire lock after {self.timeout} seconds")
    
    def release(self):
        self.lock.release()

    #using context manager to acquire and release the lock
    #we can definte this enter and exit for several operations
    #different purposes like database connection, file reading, writing, etc.
    def __enter__(self):
        self.acquire()
        return self
    
    def __exit__(self, exc_type, exc_value, traceback):
        self.release()