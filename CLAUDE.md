# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Scout-buddy is a job search assistant with LinkedIn integration and LLM-powered job recommendations. It is a monorepo with three independent services:

- **backend/** — FastAPI service handling LinkedIn OAuth, job data ingestion, and user preference storage
- **frontend/** — React + TypeScript UI for the job feed and preference management
- **ai-engine/** — LLM layer responsible for embeddings, job ranking, and preference modeling

## Architecture

The three services are intentionally decoupled. The backend is the data hub: it owns the database, handles LinkedIn OAuth, and exposes REST APIs consumed by both the frontend and the ai-engine. The ai-engine reads job and preference data from the backend and writes back ranked results or scores. The frontend only talks to the backend.

```
frontend  →  backend  ←→  ai-engine
                ↕
           LinkedIn API
```

## Tech Stack

| Layer | Stack |
|---|---|
| Backend | Python, FastAPI |
| Frontend | React, TypeScript |
| AI Engine | Python, LLM embeddings/ranking |
| Auth | LinkedIn OAuth |

## Development Notes

- This project is in early scaffold phase — build/test/lint commands will be added here as each service is implemented.
- Each service will have its own `requirements.txt` or `package.json`; run commands from within the respective subdirectory.
- Environment variables (LinkedIn client ID/secret, LLM API keys, DB URLs) go in `.env` files — never committed.
