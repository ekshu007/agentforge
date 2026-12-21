Build a FastAPI URL shortener with an in-memory store. POST /shorten takes a url and returns a short code. GET /resolve/{code} returns the original url as JSON. Unknown codes return 404.
Put the app in main.py and pytest tests in test_main.py.
