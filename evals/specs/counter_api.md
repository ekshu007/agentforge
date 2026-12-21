Build a FastAPI counter API that keeps one integer counter in memory, starting at 0. Endpoints: GET /counter returns the value, POST /counter/increment adds 1, POST /counter/decrement subtracts 1, POST /counter/reset sets it to 0. Each returns {"value": n}.
Put the app in main.py and pytest tests in test_main.py.
