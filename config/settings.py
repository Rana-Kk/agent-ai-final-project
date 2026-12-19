
import os

from dotenv import load_dotenv

load_dotenv()


# --- Gemini -------------------------------------------------------------

# Override with GEMINI_MODEL in .env to switch models without editing code.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# 0 makes repeated runs on the same code as similar as possible.
GEMINI_TEMPERATURE = 0.0

# Retries for temporary errors (429 and 5xx) with exponential backoff:
# 2 s, 4 s, 8 s.
GEMINI_MAX_RETRIES = 3
GEMINI_RETRY_BASE_SECONDS = 2.0

# Extra attempts when the model returns unreadable JSON.
GEMINI_JSON_RETRIES = 1


# --- GitHub -------------------------------------------------------------

GITHUB_TIMEOUT_SECONDS = 10


# --- Source code budget -------------------------------------------------

# A single file larger than this is skipped.
MAX_FILE_SIZE_BYTES = 100_000

# Total source code sent to the AI. About 4 characters make one token,
# so 200 KB is roughly 50k tokens per AI call. The code is sent in two
# calls (code review and checklist), so the real cost is about double.
MAX_TOTAL_SOURCE_BYTES = 200_000

# Upper limit on the number of files read from one repository.
MAX_SOURCE_FILES = 60
