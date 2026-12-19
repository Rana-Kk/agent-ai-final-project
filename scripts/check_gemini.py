
from services.gemini_service import generate_response


response = generate_response(
    "Reply exactly with: Gemini connection successful."
)

print(response)
