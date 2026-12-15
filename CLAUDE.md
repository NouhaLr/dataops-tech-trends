# Projet DataOps — Tech Trends Platform

## Goal
End-to-end data platform: source → dashboard, running live, with nothing launched by hand.
Topic: tech trends from Hacker News API + Wikipedia pageviews API + light web scraping.

## What the platform must prove
- Automatic: data arrives every day with no manual run (scheduled GitHub Actions).
- Reliable: bad data is blocked before it reaches the dashboard (Pandera contracts, dbt tests).
- Reproducible: a stranger clones the repo and runs everything with one command (docker compose).
- Observable: we always know if data is fresh and complete (freshness/completeness checks).

## Course toolbox (TP1–TP4), to reuse and extend
- TP1: from fragile script to tested pipeline (pytest)
- TP2: Git + CI/CD
- TP3: ELT with DuckDB + dbt
- TP4: data contracts with Pandera + GitHub Actions
Plus at least one original idea that goes beyond the course.

## How to work with me
- I'm a beginner in DataOps: explain each concept and each important piece of code before or after writing it.
- Use simple analogies and concrete examples.
- Go step by step: small working steps, run and test each one before moving on.
- A pipeline that works end to end beats ten half-finished pieces.
- I'm on Windows, with Docker installed and an AWS account ready.
- Explanations in French, code and comments in English.