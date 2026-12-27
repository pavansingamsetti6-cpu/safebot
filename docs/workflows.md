# Workflows

## Chat Flow
1. Client calls /chat with question.
2. Safety pre-check; reject if unsafe.
3. Semantic search; if similar found above threshold, return cached.
4. Otherwise call LLM, apply post-check.
5. Optional accuracy estimation.
6. Store response and embedding.

## Rating/Feedback Flow
- User selects stars.
- 1–3: Client calls /regenerate with response_id.
- 4: Client calls /feedback with response_id, rating=4, feedback text.
- 5: Client calls /feedback with response_id, rating=5.

## Analytics Flow
- Client polls /analytics to render charts.
