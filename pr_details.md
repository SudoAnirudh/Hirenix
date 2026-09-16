💡 What: Added `asyncio.to_thread` for all synchronous Supabase queries in `backend/routers/agent.py`.
🎯 Why: Supabase python client queries block the async event loop because they run synchronously. Wrapping them in `asyncio.to_thread` executes them in separate worker threads, unblocking the event loop.
📊 Impact: Expected to improve throughput and concurrency, preventing long DB operations from freezing the event loop for other requests.
🔬 Measurement: Verify tests pass with mock supabase client.
