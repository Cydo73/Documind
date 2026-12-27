import time

from google import genai

from app.config import settings

print("Key loaded:", bool(settings.gemini_api_key))
print("Model:", settings.gemini_model)

client = genai.Client(api_key=settings.gemini_api_key)
start = time.time()
response = client.interactions.create(
    model=settings.gemini_model,
    input="Reply with the word hello.",
    store=False,
)
print(response.output_text)
print("Seconds:", round(time.time() - start, 1))