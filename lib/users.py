import json
from pathlib import Path
from _pytest._code.code import TracebackStyle
import pytest
from utils.file_lock import AtomicLock

CONFIG_DIR = Path(__file__).parent / "config"
CONFIG_PATH = CONFIG_DIR / "user_pool.json"
STATE_PATH = CONFIG_DIR / "user_state.json"
LOCK_PATH = CONFIG_DIR / "user_pool.lock"

# UserLease class is used to manage the user lease for the test execution.
# it will be used to ensure that only one instance of the user is used for the test execution.
class UserLease:
    def __init__(self, worker_id):
        self.worker_id = worker_id
        self.user = None
        self.role = None

        if not STATE_PATH.exists():
            with AtomicLock(LOCK_PATH, timeout=5):
                if not STATE_PATH.exists():
                    with open(STATE_PATH, "w") as f:
                        json.dump({}, f)
    
    def acquire(self, role):

        try:
            with open(CONFIG_PATH, "r") as f:
                pool_config = json.load(f)
        except Exception as e:
            raise RuntimeError(f"Failed to load user pool configuration: {e}")

        candidates = pool_config.get(role, [])
        if not candidates:
            raise RuntimeError(f"infrastructure error: No available users for role {role}")
        

        with AtomicLock(LOCK_PATH, timeout=10):

            current_state = {}
            if STATE_PATH.exists():
                try:
                    with open(STATE_PATH, "r") as f:
                        current_state = json.load(f) or {}
                except (json.JSONDecodeError, FileNotFoundError):
                    current_state = {}
            
            selected_user = None
            for user in candidates:
                email = user.get("email")
                if email not in current_state:
                    selected_user = user
                    break
            
            if not selected_user:
                raise RuntimeError(f"No available users for role {role} in the pool")
            
            current_state[selected_user["email"]] = self.worker_id

            with open(STATE_PATH, "w") as f:
                json.dump(current_state, f, indent=4)
            
            self.user = selected_user
            self.role = role
            return self.user


    def release(self):
        
        if not self.user:
            return
        
        with AtomicLock(LOCK_PATH, timeout=10):

            current_state = {}
            if STATE_PATH.exists():
                try:
                    with open(STATE_PATH, "r") as f:
                        current_state = json.load(f) or {}

                except (json.JSONDecodeError, FileNotFoundError):
                    current_state = {}

            email = self.user["email"]
            if email in current_state:
                del current_state[email]

            with open(STATE_PATH, "w") as f:
                json.dump(current_state, f, indent=4)
            
            self.user = None
            self.role = None

    @pytest.fixture
    def user_lease(worker_id):
        lease = UserLease(worker_id)
        yield lease
        lease.release()


            