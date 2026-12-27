# Product Requirements Document (PRD)

## Overview
A chatbot that provides helpful, safe answers, learns from feedback, and offers analytics.

## User Stories
- As a user, I can ask questions and get answers quickly.
- As a user, I can rate answers 1–5 stars.
- As a user, I can provide 4-star feedback text.
- As an analyst, I can view ratings distribution and accuracy trends.

## Functional Requirements
- /chat: safety pre-filter, semantic reuse, LLM call, post-filter, store result + embedding, optional accuracy.
- /regenerate: only for 1–3 star responses; returns improved answer.
- /feedback: records rating; 4-star allows text; 5-star marks canonical.
- /analytics: returns ratings distribution, common feedback tokens, accuracy series.

## Non-Functional
- Modular services, readable code, environment-configured secrets, async I/O where needed.
- SQLite for MVP; can be swapped with Postgres by changing SQLAlchemy URI.
