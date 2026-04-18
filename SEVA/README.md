# SEVA - Dockerized Setup Guide

SEVA (Social Engineering Vulnerability Analyzer) is a Python CLI project for OSINT-based employee discovery, enrichment, and scoring. This repository is now prepared to run inside Docker with an interactive terminal, persistent output folders, and a simple startup flow.

## What was added

- A production-style `Dockerfile`
- A `docker-compose.yml` for easy local startup
- A `.dockerignore` to keep the build clean and smaller
- A `.env.example` template for required secrets and runtime settings
- A container entrypoint that prepares output directories automatically
- A complete Docker-first README for building and running the project

## Project structure used by Docker

```text
SEVA/
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .env.example
├── docker/
│   └── entrypoint.sh
├── main.py
├── pyproject.toml
├── src/
├── config/
├── data/
│   └── outputs/
└── Scoring_System/
    └── output/
```

## Prerequisites

Install the following on your machine:

- Docker Desktop or Docker Engine
- Docker Compose support (`docker compose`)

To verify installation:

```bash
docker --version
docker compose version
```

## Important note about credentials and sessions

Some SEVA flows require external credentials or a valid session file:

- **Domain search** may need `SERPAPI_API_KEY`
- **LinkedIn enrichment / LinkedIn keyword scraping** needs a valid `session.pkl`
- **X/Twitter scraping** needs:
  - `TW_USERNAME`
  - `TW_PASSWORD`
  - `TW_EMAIL`
  - `TW_EMAIL_PASSWORD`

The scoring pipeline can run without those online credentials if you already have the required input CSV.

## Step 1: Prepare environment variables

Create a `.env` file from the template:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Then edit `.env` and fill the values you need.

Example:

```env
SERPAPI_API_KEY=your_serpapi_key_here
GITHUB_TOKEN=your_github_token_here
LINKEDIN_SESSION_FILE=session.pkl
TW_USERNAME=your_x_username
TW_PASSWORD=your_x_password
TW_EMAIL=your_x_email
TW_EMAIL_PASSWORD=your_x_email_password
```

## Step 2: Add your LinkedIn session file if needed

If you use LinkedIn-based flows, place your `session.pkl` in the project root:

```text
SEVA/session.pkl
```

It is mounted into the container at:

```text
/app/session.pkl
```

The default environment variable already points to it:

```env
LINKEDIN_SESSION_FILE=session.pkl
```

## Step 3: Build the Docker image

From the project root:

```bash
docker compose build
```

## Step 4: Start the CLI application

Run the container interactively:

```bash
docker compose run --rm seva
```

This opens the SEVA CLI menu inside the container.

You should see the menu options:

1. Scrape using domain search
2. Scrape using keywords (LinkedIn + X)
3. Enrich employee CSV with LinkedIn data
4. Run scoring system
0. Exit

## Step 5: Where files are stored

The container uses mounted local folders so your outputs remain on your machine.

### Output folders

- `./data` on your machine is mounted to `/app/data`
- `./Scoring_System/output` on your machine is mounted to `/app/Scoring_System/output`

That means generated CSVs and scoring outputs persist after the container stops.

## Common run flows

### A. Run the full interactive menu

```bash
docker compose run --rm seva
```

### B. Run the app directly with Docker instead of Compose

Build:

```bash
docker build -t seva .
```

Run:

```bash
docker run --rm -it \
  --env-file .env \
  -v "$(pwd)/data:/app/data" \
  -v "$(pwd)/Scoring_System/output:/app/Scoring_System/output" \
  -v "$(pwd)/session.pkl:/app/session.pkl" \
  seva
```

On Windows PowerShell:

```powershell
docker run --rm -it `
  --env-file .env `
  -v "${PWD}/data:/app/data" `
  -v "${PWD}/Scoring_System/output:/app/Scoring_System/output" `
  -v "${PWD}/session.pkl:/app/session.pkl" `
  seva
```

## How to use each menu option in Docker

### Option 1: Domain search

Use this when you want to search for probable employees by company name.

You will be prompted for:

- company name
- domain (optional)

This flow may require a valid `SERPAPI_API_KEY`.

Generated employee CSV files are typically saved under:

```text
data/outputs/
```

### Option 2: Keyword scraping (LinkedIn + X)

Use this for role-based searches such as:

- company name
- role or keyword
- location
- LinkedIn max results
- optional X/Twitter query and limit

Requirements:

- valid `session.pkl` for LinkedIn scraping
- valid X/Twitter credentials in `.env` if you enable X scraping

### Option 3: LinkedIn CSV enrichment

Use this when you already have an employee CSV and want to enrich it using LinkedIn.

Example input path inside the container:

```text
data/outputs/employees_tesla.csv
```

Outputs are written back into the mounted project folders on your machine.

Requirements:

- valid `session.pkl`

### Option 4: Run scoring system

Use this when you already have an enriched employee CSV.

Example input path:

```text
data/outputs/tesla_staff_enriched.csv
```

When prompted for output directory, you can press Enter to use the default:

```text
Scoring_System/output
```

Typical generated content includes:

- intermediate scoring files
- final scored CSV
- analytics output

## Recommended workflow for scoring only

If your main goal is the scoring stage:

1. Put your enriched CSV into `data/outputs/`
2. Start the app:
   ```bash
   docker compose run --rm seva
   ```
3. Choose option `4`
4. Enter the CSV path, for example:
   ```text
   data/outputs/tesla_staff_enriched.csv
   ```
5. Press Enter for the default output directory or type your own

## Rebuilding after code changes

If you modify Python files, rebuild the image:

```bash
docker compose build
```

Then run again:

```bash
docker compose run --rm seva
```

## Stopping and cleanup

If you started a one-off interactive run with `docker compose run --rm seva`, the container is removed automatically when you exit.

To remove dangling images later if needed:

```bash
docker image prune -f
```

## Troubleshooting

### 1. `.env` file missing

If Docker Compose complains about `.env`, create it from the template:

```bash
cp .env.example .env
```

### 2. LinkedIn scraping says the session is invalid or expired

Replace `session.pkl` with a fresh valid session file in the project root.

### 3. X/Twitter scraping fails before login

Make sure all of these are present in `.env`:

- `TW_USERNAME`
- `TW_PASSWORD`
- `TW_EMAIL`
- `TW_EMAIL_PASSWORD`

### 4. Output files are not appearing where expected

Check these host folders:

- `data/outputs/`
- `Scoring_System/output/`

These are the persisted folders mounted from your machine.

### 5. Build fails because of dependency compilation

Try rebuilding without cache:

```bash
docker compose build --no-cache
```

### 6. You only want scoring and not the online scraping features

That is fine. You can leave most credentials empty and run only option `4`, as long as your enriched CSV already exists.

## Useful commands summary

### Build

```bash
docker compose build
```

### Run interactive CLI

```bash
docker compose run --rm seva
```

### Rebuild from scratch

```bash
docker compose build --no-cache
```

### Direct Docker build

```bash
docker build -t seva .
```

## Security notes

- Do not commit your real `.env` file
- Do not commit real session files or personal credentials
- Use this project only for authorized, defensive, or academic purposes

## Final note

This Docker setup is designed to make the project portable and much easier to run. The runtime behavior of each scraping flow still depends on the validity of your credentials, sessions, API access, and the structure of the input files you provide.
