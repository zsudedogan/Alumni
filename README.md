# Classroom REST API - MVC Architecture & The Forgetting Test

This repository implements all classroom exercises, the complete homework assignment, and the container lifecycle experiment: **The Forgetting Test**.

> 📚 **Core Architecture & Design Specifications:**
> * 🎨 **Brand Identity & Tokens:** **[Brand Guidelines (brand.md)](./brand.md)**
> * 📐 **Design System (VoltAgent Standard):** **[Design System Specification (DESIGN.md)](./DESIGN.md)**
> * 📊 **Data Design & ERD Specification:** **[Data Design Document (ddd.md)](./ddd.md)**
> * 📋 **Step-by-Step Assignment Report:** **[Assignment Submission Report (ODEV_TESLIMI.md)](./ODEV_TESLIMI.md)**
>
> 🌍 **Live Production Deployment (DigitalOcean + Coolify + PostgreSQL):**
> * 🏛️ **Live UniBridge Portal:** **[http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/](http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/)**
> * 👑 **Admin Panel (Mailtrap Sandbox SMTP):** **[http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/admin/](http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/admin/)**
> * 🐙 **GitHub Portfolio Explorer (External Service #2):** **[http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/github-portfolio/](http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/github-portfolio/)**
> * 📖 **Live Swagger UI:** **[http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/api/swagger](http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/api/swagger)**

---

## 🧪 The Forgetting Test (Container Lifecycle & Persistence)

### 📌 What is the Forgetting Test?
The **Forgetting Test** demonstrates the ephemeral (temporary) nature of Docker containers without persistent storage (volumes) or an external database.

```text
  [Step 1: Start App]
  docker compose up -d
         │
         ▼
  [Step 2: Create Record]
  POST /api/users/ ───► Record saved in Container RAM (in-memory)
         │
         ▼
  [Step 3: Destroy Container]
  docker compose down ───► Container stopped & destroyed (Process memory wiped)
         │
         ▼
  [Step 4: Re-start Container]
  docker compose up -d ───► Container boots fresh from image
         │
         ▼
  [Step 5: Check Record]
  GET /api/users/ ────► ❌ Record is FORGOTTEN (Amnesia)!
```

### 🔬 How to Run the Forgetting Test

#### Option A: Run Automated Demonstration Script
```bash
python3 forgetting_test.py
```

#### Option B: Run with Docker Compose
1. **Start the Container:**
   ```bash
   docker compose up --build -d
   ```

2. **Step 1 - Create a new record:**
   ```bash
   curl -X POST http://localhost:8000/api/users/ \
     -H "Content-Type: application/json" \
     -d '{"name": "Temporary Record", "age": 25, "email": "temp@example.com"}'
   ```
   *Verify it exists:*
   ```bash
   curl http://localhost:8000/api/users/
   ```
   *(You will see the new user with ID 3).*

3. **Step 2 - Stop and destroy container:**
   ```bash
   docker compose down
   ```

4. **Step 3 - Start the container again:**
   ```bash
   docker compose up -d
   ```

5. **Step 4 - Check the record:**
   ```bash
   curl http://localhost:8000/api/users/
   ```
   *Result:* **The record is FORGOTTEN!** Only the default hardcoded records (ID 1 & 2) exist.

### 💡 Why did it forget?
* **In-Memory Store:** The data lived only in Python's memory (RAM) inside the container.
* **Ephemeral Containers:** `docker compose down` removes the container and its write layer. Without a persistent volume (`volumes:` in `docker-compose.yml`) or a database, any state changes are lost.

---

## 🏛️ Layered MVC Architecture & System Layers Documentation

The application evolves beyond basic 3-tier MVC into a decoupled **Multi-Layered Architecture** separating HTTP security, routing, UI rendering, domain persistence, and **Outbound / External Services (Out Services)** such as **Mailing**:

```text
  +-----------------------------------------------------------------------+
  | 1. CLIENT / ENTRY LAYER                                               |
  |    Web Browser (HTML), Postman, Swagger UI (/api/swagger), API Clients|
  +-----------------------------------------------------------------------+
                                   |    ^
                     HTTP Request  |    |  HTTP Response (HTML / JSON)
                                   v    |
  +-----------------------------------------------------------------------+
  | 2. MIDDLEWARE & SECURITY LAYER  (middlewares/)                        |
  |    Guardian5xx -> Logger -> Auth & RBAC (contextvars) -> BodyCheck    |
  |    + 400 Validation & 404/500 Reason Exception Handlers               |
  +-----------------------------------------------------------------------+
                                   |
                                   v
  +-----------------------------------------------------------------------+
  | 3. CONTROLLER / ROUTING LAYER  (controllers/)                         |
  |    - Web & Portal Controllers (Users, Notices, Jobs, Apps, Portals)   |
  |    - Auth, Registration & Admin Controllers (/login, /register, /admin)|
  |    - Direct & Nested REST API Controllers (/api/*)                    |
  +-----------------------------------------------------------------------+
             |                       |                         |
   Read/Write|             Render UI |           Dispatch Event| (Async / Non-blocking)
             v                       v                         v
  +--------------------+  +---------------------+  +----------------------+
  | 4. MODEL & DATA    |  | 5. VIEW / UI LAYER  |  | 6. OUT SERVICES      |
  |    (models/)       |  |    (views/)         |  |    (External / Out)  |
  | - Pydantic DTOs    |  | - UniBridge Design  |  | - Mailing Service    |
  | - SQLAlchemy ORM   |  | - Dynamic Navbar    |  |   (SMTP / API Relay) |
  | - Alembic / Seed   |  | - Role Portals      |  | - Welcome & Alerts   |
  | - PostgreSQL/SQLite|  | - Admin Dashboard   |  | - Status Emails      |
  +--------------------+  +---------------------+  +----------------------+
```

### 🧱 Architectural Layers Breakdown

| Layer | Directory / Modules | Core Responsibilities |
|---|---|---|
| **1. Client Layer** | Browser, Swagger UI, Postman | Initiates HTTP requests (`text/html` or `application/json`) and carries `session_token` cookies or `Authorization: Bearer` tokens. |
| **2. Middleware & Security Layer** | `middlewares/` (`pipeline.py`, `auth.py`, `logger.py`, `handlers.py`) | Enforces 5xx crash safety, request/error logging, session authentication, Admin RBAC, JSON body syntax validation, and structured 400/404/403/500 responses. |
| **3. Controller Layer** | `controllers/` (`*_controller.py`, `api_*_controller.py`, `auth_controller.py`, `register_controller.py`, `admin_controller.py`, `portal_controller.py`) | Handles HTTP routing (direct & nested), coordinates Pydantic validation, delegates persistence to Models, triggers outbound services (e.g., Mailing), and returns HTML views or JSON payloads. |
| **4. View / UI Layer** | `views/` (`components.py`, `*_view.py`, `admin_view.py`, `login_view.py`, `register_view.py`, `portal_views.py`) | Renders responsive Istanbul University **UniBridge** HTML interfaces, dynamic role-based navigation menus, tailored role portals, and the Admin Control Dashboard. |
| **5. Model & Persistence Layer** | `models/`, `database.py`, `alembic/`, `factories/`, `seed.py` | Defines SQLAlchemy 2.0 ORM entities (`User`, `Announcement`, `JobPosting`, `Application`), Pydantic DTOs (`Create`, `Update`, `Patch`, `Register`), CRUD repositories, migrations, and PostgreSQL 15 / SQLite persistence. |
| **6. Outbound / External Services Layer (Out Services)** | External integrations (Mailing / SMTP / Email Relay) | Decouples external side-effects from core request handling — primarily the **Mailing Service** for transactional notifications (welcome emails, application updates, role changes, and institutional announcements). |

---

### 📂 Directory & File Structure (Tree View)

```text
fastapi-app/
│
├── Dockerfile                          # Docker container build specification
├── docker-compose.yml                  # Docker Compose (PostgreSQL 15 + Web API)
├── .dockerignore                       # Build context exclusion rules
├── .env.example                        # Template for environment variables (DB & Mail config)
├── .env                                # Local environment secrets (git-ignored)
├── database.py                         # SQLAlchemy engine & session configuration (Postgres / SQLite fallback)
├── seed.py                             # Database seeder (baseline & factory data)
│
├── alembic/                            # Database migrations directory
│   ├── env.py                          # Alembic migration environment
│   └── versions/                       # Migration version scripts
├── factories/                          # Synthetic data factories (Faker)
│   ├── user_factory.py                 # User data generator
│   └── announcement_factory.py         # Announcement data generator
│
├── middlewares/                        # 🛡️ MIDDLEWARE & SECURITY LAYER
│   ├── __init__.py                     # Module exports
│   ├── pipeline.py                     # BodyCheckMiddleware, LoggerMiddleware, Guardian5xxMiddleware
│   ├── auth.py                         # AuthMiddleware, session store, contextvars & Admin RBAC (401/403)
│   ├── logger.py                       # Logger logic & logs/error.logs file persistence
│   └── handlers.py                     # 400 Validation Handler & 404/500 Reason Guardians (JSON & HTML)
│
├── logs/                               # 📝 APPLICATION LOGS
│   ├── error.logs                      # High-priority error and exception logs
│   └── requests.log                    # Access & request lifecycle audit logs
│
├── models/                             # [M] MODEL & PERSISTENCE LAYER (ORM & Pydantic DTOs)
│   ├── __init__.py
│   ├── db_entities.py                  # SQLAlchemy ORM Entities (User, Announcement, JobPosting, Application)
│   ├── user.py                         # UserModel: Auth, role-aware DB CRUD & Pydantic schemas
│   ├── announcement.py                 # AnnouncementModel: DB CRUD & Pydantic schemas
│   ├── job_posting.py                  # JobPostingModel: DB CRUD & Pydantic schemas (Max 120 title, optional city & desc)
│   └── application.py                  # ApplicationModel: DB CRUD & Pydantic schemas
│
├── views/                              # [V] VIEW / UI LAYER (UniBridge Istanbul University Theme)
│   ├── __init__.py
│   ├── components.py                   # Shared CSS tokens, IU seal SVG, dynamic role-based navbar & footer
│   ├── user_view.py                    # HTML View for User Directory & Management
│   ├── announcement_view.py            # HTML View for Announcement Management
│   ├── job_posting_view.py             # HTML View for Career & Job Postings
│   ├── application_view.py             # HTML View for Student Job Applications
│   ├── register_view.py                # HTML View for Role-Based Account Registration
│   ├── login_view.py                   # HTML View for UniBridge Login Portal
│   ├── admin_view.py                   # HTML View for Tabbed Admin Control Dashboard
│   ├── portal_views.py                 # Tailored Role Portals (Student, Alumni, Recruiter, Academic)
│   └── github_portfolio_view.py        # HTML View for Live GitHub Developer Portfolio Verification
│
├── controllers/                        # [C] CONTROLLER / ROUTING LAYER
│   ├── __init__.py
│   ├── user_controller.py              # UserController: Handles /users/ with View Layer
│   ├── api_user_controller.py          # ApiUserController: Handles /api/users/ (JSON)
│   ├── announcement_controller.py      # AnnouncementController: Handles /announcements/
│   ├── api_announcement_controller.py  # ApiAnnouncementController: Handles /api/announcements/
│   ├── job_posting_controller.py       # JobPostingController: Handles /job-postings/
│   ├── api_job_posting_controller.py   # ApiJobPostingController: Direct & Nested routes
│   ├── application_controller.py       # ApplicationController: Handles /applications/
│   ├── api_application_controller.py   # ApiApplicationController: Direct & Nested routes
│   ├── register_controller.py          # RegisterController: /register/ & /api/auth/register
│   ├── auth_controller.py              # AuthController: /login/, /logout/, /api/auth/login, /api/auth/me
│   ├── admin_controller.py             # AdminController: Protected /admin/* & /api/admin/* CRUD & Mailtrap test mail
│   ├── portal_controller.py            # PortalController: Dynamic /portal/ router & role-specific pages
│   └── github_controller.py            # GitHubController: /github-portfolio/ & /api/integrations/github/*
│
├── services/                           # 📧🔌 OUTBOUND SERVICES LAYER (Out Services)
│   ├── __init__.py                     # Service layer exports
│   ├── mail_service.py                 # External Service #1: Mailtrap Email Sandbox SMTP integration
│   └── github_service.py               # External Service #2: GitHub REST API developer portfolio integration
│
├── main.py                             # Main Application Hub with lifespan DB init & middleware pipeline
├── forgetting_test.py                  # Automated script for The Forgetting Test
├── postman_collection.json             # Postman Test Suite
├── requirements.txt                    # Project Dependencies (FastAPI, SQLAlchemy, Alembic, Faker, httpx)
├── test_api.py                         # Automated Pytest Suite (34 unit tests)
├── brand.md                            # UniBridge Brand Identity & Color Tokens
├── DESIGN.md                           # Design System Specification (VoltAgent / UniBridge Standard)
├── ddd.md                              # Data Design Document & RBAC Specification
├── ODEV_TESLIMI.md                     # Assignment Submission Report
└── README.md                           # Documentation & Architecture Guide
```

---

## 📧 Outbound Services (Out Services) — External Integrations

To keep the core MVC request-response cycle fast, resilient, and decoupled from third-party network latency, external integrations live in the **Outbound Services (`services/`)** boundary.

### 1. Mailing Service — Mailtrap Email Sandbox SMTP (`services/mail_service.py`)

The primary outbound notification service for UniBridge, integrated with **Mailtrap Email Sandbox SMTP**.

#### 🔄 Mailing Service Flow

```text
  [ Admin Panel "Test Mail Gönder" / Controller Events ]
  (POST /admin/mail/test | POST /api/admin/mail/test | Domain Events)
            │
            ▼
  ┌─────────────────────────────────────────────────────────────────┐
  │  Outbound Mailing Service (services/mail_service.py)            │
  │  - Reads SMTP credentials securely from .env                    │
  │  - Validates recipient & builds UniBridge HTML/Text message     │
  │  - Connects via STARTTLS + SMTP Login (timeout=10s)             │
  └───────────────────────────┬─────────────────────────────────────┘
                              │
              ┌───────────────┴───────────────┐
              │ (Pytest Mock / CI)            │ (Live Mailtrap Sandbox)
              ▼                               ▼
  ┌─────────────────────────┐     ┌─────────────────────────────────┐
  │ Mocked smtplib.SMTP     │     │ Mailtrap Email Sandbox SMTP     │
  │ - Safe automated tests  │     │ - Host: sandbox.smtp.mailtrap.io│
  │ - Zero network calls    │     │ - Port: 587 (STARTTLS)          │
  └─────────────────────────┘     └─────────────────────────────────┘
```

#### 📬 Mailing Triggers & Admin Test Mail

| Trigger Event | Source Route / Controller | Recipient(s) | Email Content & Purpose |
|---|---|---|---|
| **Admin Test Email (Live)** | `POST /admin/mail/test`, `POST /api/admin/mail/test` | Admin-specified test address | Verifies live Mailtrap Email Sandbox SMTP connectivity directly from the Admin Panel (`📧 Mail / Mailtrap` tab) with immediate success/error feedback. |
| **Account Registration** | `POST /api/auth/register`, `POST /register/` | Newly registered user | Welcome email confirming account creation, selected role (`Student`, `Alumni`, `Recruiter`, `Academic`), and direct link to their role portal. |
| **Job Application Submitted** | `POST /api/applications`, `POST /api/job-postings/{job_id}/applications` | Applicant (`Student`/`Alumni`) & Job Publisher (`Recruiter`) | Confirms receipt of application to the candidate and alerts the recruiter of a new applicant with cover note summary. |
| **Application Status Updated** | `PATCH /api/applications/{id}`, `POST /admin/applications/{app_id}/status` | Applicant (`Student`/`Alumni`) | Notifies candidate when their application moves through `Pending` ➔ `Reviewed` ➔ `Accepted` / `Rejected`. |
| **Admin Role Assignment** | `POST /admin/users/{user_id}/role`, `PATCH /api/admin/users/{user_id}` | Target User | Security & governance notification informing the user that an administrator updated their ecosystem role or permissions. |
| **Institutional Announcement** | `POST /admin/announcements/create`, `POST /api/announcements/` | Relevant User Group / Subscribers | Distributes departmental notices, exam alerts, or career fair announcements via email digest. |

#### ⚙️ Mailtrap Email Sandbox Environment Configuration (`.env`)

Outbound mailing is strictly configured through `.env` (git-ignored) so credentials are never committed to GitHub:

```env
# Mailtrap Email Sandbox SMTP Configuration
# Mailtrap -> Email Testing -> Inboxes -> SMTP Settings -> Python
SMTP_HOST=sandbox.smtp.mailtrap.io
SMTP_PORT=587
SMTP_USER=your_mailtrap_username
SMTP_PASSWORD=your_mailtrap_password
SMTP_USE_TLS=true
MAIL_FROM=noreply@unibridge.istanbul.edu.tr
MAIL_FROM_NAME="UniBridge - İstanbul Üniversitesi"
MAIL_TEST_TO=sude@example.com
```

---

### 2. GitHub Developer Portfolio Service — GitHub REST API (`services/github_service.py`)

The second external service integrates **GitHub's free public REST API (`https://api.github.com`)** so Students, Alumni, and Recruiters can verify technical developer portfolios directly inside UniBridge:

* **What it provides:** Fetches live GitHub profile metadata (avatar, bio, company, location, followers, public repo count), recently updated repositories (stars, forks, links), and auto-detected programming languages.
* **Web View:** `GET /github-portfolio/?username=zsudedogan` — Interactive UniBridge portfolio explorer.
* **JSON API:** `GET /api/integrations/github/{username}` & `GET /api/integrations/github/status`.
* **Free Tier & `.env` Configuration:** Works out of the box on GitHub's free public tier (60 req/hr) and seamlessly upgrades to **5,000 req/hr** when an optional free Personal Access Token is placed in `.env` (`GITHUB_API_TOKEN`).
* **Error Handling:** Validates GitHub username syntax (`400`), gracefully reports unknown profiles (`404`), API rate limits (`429`), invalid tokens (`401`), and network timeouts (`504`) while logging errors to `logs/error.logs`.

```env
# External Service #2: GitHub REST API (Developer Portfolio Integration)
GITHUB_API_BASE_URL=https://api.github.com
GITHUB_API_TOKEN=
GITHUB_API_TIMEOUT=8
GITHUB_DEFAULT_USERNAME=zsudedogan
```

### 🛡️ Resilience & Delivery Guarantees
* **Failure Isolation:** Any SMTP or external HTTP API timeout/error is caught and persisted to `logs/error.logs` without crashing the application with unhandled HTTP 500 errors.
* **Secret Hygiene:** All credentials (`SMTP_USER`, `SMTP_PASSWORD`, `GITHUB_API_TOKEN`) live strictly in `.env` (git-ignored) and are masked in diagnostic/UI responses.
* **Test Safety:** Automated test suites (`pytest`) mock both `smtplib.SMTP` and `httpx.Client` so tests run fast and safely with zero external network calls.

---

## 🛡️ Middleware Pipeline, Logger & Guardians Architecture

The application implements a strict request-response lifecycle pipeline:

```text
  [ Incoming HTTP Request ]
              │
              ▼
  ┌─────────────────────────────────────────────────────────────┐
  │  1. Guardian 5xx Middleware (Outer Safety Net)             │
  │     - Wraps entire execution in try-except                  │
  │     - Intercepts unhandled crashes & logs to logs/error.logs│
  │     - Returns safe, user-friendly 500 response (JSON / HTML)│
  └───────────────────────────┬─────────────────────────────────┘
                              │
                              ▼
  ┌─────────────────────────────────────────────────────────────┐
  │  2. Logger Middleware                                       │
  │     - Records start timestamp                               │
  │     - Passes request down the pipeline                      │
  │     - Calculates elapsed duration                           │
  │     - Terminal Output: [time] [method] [route] [res.type] [duration]│
  │       (e.g., "10:20:30 Post /users/1/json 201 18ms")        │
  │     - Persists access logs & errors to logs/error.logs      │
  └───────────────────────────┬─────────────────────────────────┘
                              │
                              ▼
  ┌─────────────────────────────────────────────────────────────┐
  │  3. Auth & RBAC Middleware (middlewares/auth.py)            │
  │     - Extracts session_token cookie or Bearer token         │
  │     - Injects request.state.user & contextvars user context │
  │     - Protects /admin/* & /api/admin/* (401 / 403 / Login)  │
  └───────────────────────────┬─────────────────────────────────┘
                              │
                              ▼
  ┌─────────────────────────────────────────────────────────────┐
  │  4. Read JSON & Body Check Middleware                       │
  │     - Intercepts POST, PUT, PATCH requests                  │
  │     - Validates JSON parseability before reaching routes    │
  │     - Invalid/malformed syntax -> HTTP 400 "validation failed"│
  └───────────────────────────┬─────────────────────────────────┘
                              │
                              ▼
  ┌─────────────────────────────────────────────────────────────┐
  │  5. Route Handler / Controller Processing                   │
  │     - Pydantic Schema Validation (FastAPI)                  │
  │     - Validation errors -> HTTP 400 "validation failed"     │
  │     - Business logic, DB CRUD & Outbound Mailing dispatch   │
  └───────────────────────────┬─────────────────────────────────┘
                              │
                              ▼
  ┌─────────────────────────────────────────────────────────────┐
  │  6. 404 Not Found Guardian                                  │
  │     - Catches unmapped routes & missing entities with reason│
  │     - API (/api/*) -> JSON { error, status_code, reason, path }│
  │     - Web (text/html) -> Styled 404 Guardian HTML Page      │
  └─────────────────────────────────────────────────────────────┘
```

### 1. Terminal Logger Output Format
Every request is printed to the terminal conforming to:
```text
[time] [method] [route] [res.type] [duration]
```
*Live Example:*
```text
10:20:30 Post /users/1/json 201 18ms
10:20:35 Get /api/job-postings 200 4ms
10:20:40 Post /api/job-postings 400 2ms
```

### 2. Log File Persistence (`logs/error.logs`)
All failed requests (status $\ge 400$), schema validation errors, and server exceptions are automatically saved with timestamp, HTTP method, route, and diagnostic trace into `logs/error.logs`.

### 3. Body Check & Schema Validation (HTTP 400)
Requests violating data constraints (e.g. malformed JSON or `JobPosting` title exceeding 120 characters) return HTTP 400 Bad Request with:
```json
{
  "error": "validation failed",
  "reason": "Request body validation failed against schema rules",
  "detail": [...],
  "status_code": 400
}
```

### 4. 404 Guardian with Reason
When a client requests a missing resource or unmapped URL:
* **API Requests:** Returns JSON specifying the `reason`:
  ```json
  {
    "error": "Not Found",
    "status_code": 404,
    "reason": "The requested URL route or entity does not exist on this server.",
    "path": "/api/unknown-endpoint"
  }
  ```
* **Browser Requests:** Renders a clean 404 HTML error page displaying the path, reason, and navigation links.

A dedicated, formal **[Data Design Document (ddd.md)](./ddd.md)** is maintained for this project to specify data contracts, entity relationships, validation schemas, and lifecycle constraints.

> 🔗 **Direct Document Link:** **[Open Data Design Document (ddd.md)](./ddd.md)**

### Key Topics Covered in `ddd.md`:
* **Domain Entities & Data Dictionary:** Comprehensive schema specifications, data types, nullability, auto-increment rules, and constraints for `User`, `Announcement`, and `JobPosting` (along with reference entities `Alumni` and `Auto`).
* **Entity-Relationship Diagram (ERD):** Visual representation of domain entities with primary keys and constraints using Mermaid.
* **Pydantic Schemas & DTOs:** Separation of request and response representations (`Base`, `Create`, `Update`, `Patch`, `Full Model`).
* **CRUD to Controller Mapping:** Detailed mapping table connecting HTTP methods (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) and route paths to model methods.
* **Storage Lifecycle & The Forgetting Test:** Architectural analysis of volatile in-memory container RAM versus persistent volume and relational database storage strategies.

---

## 📋 Route & Controller Mapping

### 1. 👥 User Module
* **Web View Controller (`.../users/`):** [`controllers/user_controller.py`](./controllers/user_controller.py)
  * `GET /users/` ➔ Interactive HTML Management Interface (Listing & Creating).
* **REST API Controller (`.../api/users/`):** [`controllers/api_user_controller.py`](./controllers/api_user_controller.py)
  * Full JSON CRUD API for users.

### 2. 📢 Announcement Module
* **Web View Controller (`.../announcements/`):** [`controllers/announcement_controller.py`](./controllers/announcement_controller.py)
  * `GET /announcements/` ➔ Interactive Web Management Interface.
* **REST API Controller (`.../api/announcements/`):** [`controllers/api_announcement_controller.py`](./controllers/api_announcement_controller.py)
  * Full JSON CRUD API for announcements.

### 3. 💼 Job Posting Module (Direct & Nested Routes)
* **Web View Controller (`.../job-postings/`):** [`controllers/job_posting_controller.py`](./controllers/job_posting_controller.py)
  * `GET /job-postings/` ➔ Interactive Career Portal & Job Management Interface.
* **Direct REST API Controller (`.../api/job-postings/`):** [`controllers/api_job_posting_controller.py`](./controllers/api_job_posting_controller.py)
  * `GET /api/job-postings` ➔ List all job postings (supports `active_only`, `user_id` query filters).
  * `GET /api/job-postings/{id}` ➔ Retrieve single job posting with publisher details.
  * `POST /api/job-postings` ➔ Create a new job posting.
  * `PUT /api/job-postings/{id}` ➔ Full update.
  * `PATCH /api/job-postings/{id}` ➔ Partial update.
  * `DELETE /api/job-postings/{id}` ➔ Delete job posting.
* **Nested REST API Routes (`.../api/users/{user_id}/job-postings/`):**
  * `GET /api/users/{user_id}/job-postings` ➔ List all postings created by a specific user (1-to-many relationship).
  * `POST /api/users/{user_id}/job-postings` ➔ Create a job posting under a specific user (binds `user_id`).
  * `GET /api/users/{user_id}/job-postings/{job_id}` ➔ Retrieve specific user-owned posting.
  * `DELETE /api/users/{user_id}/job-postings/{job_id}` ➔ Delete specific user-owned posting.

### 4. 📝 Application Module (Direct & Nested Routes - Step 5)
* **Web View Controller (`.../applications/`):** [`controllers/application_controller.py`](./controllers/application_controller.py)
  * `GET /applications/` ➔ Interactive Student Job Application Management Interface.
* **Direct REST API Controller (`.../api/applications/`):** [`controllers/api_application_controller.py`](./controllers/api_application_controller.py)
  * `GET /api/applications` ➔ List all applications (supports `job_id`, `user_id`, `status` filters).
  * `GET /api/applications/{id}` ➔ Retrieve application with resolved applicant & job posting details.
  * `POST /api/applications` ➔ Direct application submission.
  * `PUT /api/applications/{id}` ➔ Full update.
  * `PATCH /api/applications/{id}` ➔ Partial update (e.g. status transition: Pending -> Reviewed -> Accepted).
  * `DELETE /api/applications/{id}` ➔ Delete application.
* **Nested REST API Routes (JobPostings -> Applications):**
  * `GET /api/job-postings/{job_id}/applications` ➔ List all applications submitted for a specific job opening.
  * `POST /api/job-postings/{job_id}/applications` ➔ Submit an application directly to a target job opening.
  * `GET /api/job-postings/{job_id}/applications/{id}` ➔ View specific application under a job posting.
  * `DELETE /api/job-postings/{job_id}/applications/{id}` ➔ Withdraw/delete application under a job posting.
* **Nested REST API Routes (Users -> Applications):**
  * `GET /api/users/{user_id}/applications` ➔ List all applications submitted by a specific student/user.
  * `POST /api/users/{user_id}/applications` ➔ Submit an application as a specific student/user.
  * `GET /api/users/{user_id}/applications/{id}` ➔ View user's specific application.
  * `DELETE /api/users/{user_id}/applications/{id}` ➔ Withdraw user's application.

### 5. 🔐 Authentication & Registration Module
* **Registration Controller:** [`controllers/register_controller.py`](./controllers/register_controller.py)
  * `GET /register/` ➔ Role-based UniBridge registration page.
  * `POST /api/auth/register` ➔ Registers a new user with validated role, password, and unique email.
* **Auth Controller:** [`controllers/auth_controller.py`](./controllers/auth_controller.py)
  * `GET /login/`, `POST /login/`, `GET /logout/` ➔ Web session authentication and logout.
  * `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` ➔ Bearer token & cookie API endpoints.

### 6. 👑 Admin Control Center Module (RBAC Protected)
* **Admin Controller:** [`controllers/admin_controller.py`](./controllers/admin_controller.py)
  * `GET /admin/` ➔ Tabbed Admin Dashboard (Users, Announcements, Jobs, Applications).
  * `POST /admin/users/{id}/role`, `/edit`, `/delete`, `/create` ➔ Full user & role manipulation.
  * `POST /admin/announcements/create`, `/{id}/delete` ➔ Institutional notice administration.
  * `POST /admin/jobs/{id}/toggle`, `/{id}/delete` ➔ Job active/inactive toggle & removal.
  * `POST /admin/applications/{id}/status`, `/{id}/delete` ➔ Application review workflow updates.
  * `PATCH/DELETE /api/admin/*` ➔ Admin-only RESTful data manipulation endpoints.

### 7. 🧭 User Role Portals Module
* **Portal Controller:** [`controllers/portal_controller.py`](./controllers/portal_controller.py)
  * `GET /portal/` ➔ Universal dynamic router directing users to their role-specific landing page.
  * `GET /portal/student`, `/portal/alumni`, `/portal/recruiter`, `/portal/academic` ➔ Tailored workspace views per role.

### 8. 🐙 External Integrations Module (GitHub REST API)
* **GitHub Controller:** [`controllers/github_controller.py`](./controllers/github_controller.py)
  * `GET /github-portfolio/` ➔ Interactive Student & Alumni GitHub developer portfolio viewer.
  * `GET /api/integrations/github/{username}` ➔ Live JSON profile, repositories, stars, and detected programming languages.
  * `GET /api/integrations/github/status` ➔ Safe GitHub API integration metadata & rate-limit tier.

---

## 🗄️ Database, Migrations & Seeding

The application uses **SQLAlchemy 2.0** with **Alembic** migrations and support for both PostgreSQL (in Docker) and SQLite (for standalone local development).

### 1. Environment Configuration (`.env`)
Copy the environment template:
```bash
cp .env.example .env
```
*(The `.env` file is git-ignored to prevent credential leaks).*

### 2. Running Database Migrations
Apply all schema changes:
```bash
alembic upgrade head
```

To create a new migration after editing models:
```bash
alembic revision --autogenerate -m "describe changes"
```

### 3. Database Seeding (Baseline & Factories)
Populate the database with baseline classroom records and realistic synthetic records generated via Faker:
```bash
# Seed default users (8) and announcements (4)
python3 seed.py

# Clean database first and seed custom batch sizes:
python3 seed.py --clean --users 15 --announcements 8
```

---

## 🚀 How to Run Locally

1. Navigate to the project directory:
   ```bash
   cd /Users/zsudedogan/.gemini/antigravity/scratch/fastapi-app
   ```

2. Activate virtual environment and install dependencies:
   ```bash
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. Launch server:
   ```bash
   python3 main.py
   ```

---

## 🔐 Authentication, Middleware & Role-Based Access Control (RBAC)

The application features a secure, full-stack authentication and session management architecture built with custom middleware and Starlette lifecycle integration.

### 🛡️ Authentication Architecture & Middleware Pipeline

The HTTP request pipeline processes incoming requests in strict order:
```text
Client Request
      │
      ▼
[1. Guardian 5xx Middleware]   ─── Intercepts unhandled errors, logs tracebacks to logs/error.logs
      │
      ▼
[2. Logger Middleware]         ─── Terminal access logs [time] [method] [route] [code] [duration]
      │
      ▼
[3. Auth Middleware]           ─── Extracts session cookie / Bearer token, populates request.state.user, enforces RBAC
      │
      ▼
[4. Body Check Middleware]     ─── Validates incoming JSON syntax for POST/PUT/PATCH
      │
      ▼
Target Controller / Route      ─── Executes business logic with verified user identity
```

- **Session Store & Cookies**: Secure token generator (`sess_<uuid>`) issued upon login, stored in HTTP-only `session_token` cookie (and returned as JSON Bearer token for API clients).
- **Context Propagation**: Utilizes Python standard library `contextvars` for thread-safe, async-safe user context across all View layers without parameter drilling.
- **Route Protection**:
  - `/admin/` and `/api/admin/*`: Enforces `role == "Admin"`. Unauthenticated requests redirect to `/login/?next=/admin/` (or return `401 Unauthorized` for API callers). Non-admin roles receive an official Istanbul University **HTTP 403 Forbidden** page.
  - `/portal/`: Dynamically routes logged-in users to their respective tailored role portal.

---

### 👑 Roles & Permissions Matrix

| Role | Default Landing | Menu Items & Responsibilities | Demo Credentials |
|---|---|---|---|
| **`Admin`** | `/admin/` | • 👑 **Yönetim Paneli** (`/admin/`): Full CRUD data manipulation for Users, Announcements, Jobs, and Applications.<br>• Reassign user roles dynamically, delete records, toggle job status.<br>• Access to OpenAPI Swagger UI. | **Email:** `sude@example.com`<br>**Password:** `password123` |
| **`Student`** | `/portal/student` | • 🎓 **Öğrenci Portalı**: Recommended internship and job postings, personal application status tracking, departmental announcements, alumni networking. | Register via `/register/` or login |
| **`Alumni`** | `/portal/alumni` | • 📜 **Mezun Portalı**: Post new career openings for juniors/students, alumni mentorship network, departmental reunions and bulletins. | Register via `/register/` or login |
| **`Recruiter`** | `/portal/recruiter` | • 💼 **İşveren Portalı**: Corporate job listing management, candidate applicant evaluation (`Pending` ➔ `Reviewed` ➔ `Accepted` / `Rejected`), student talent pool search. | Register via `/register/` or login |
| **`Academic`** | `/portal/academic` | • 🏛️ **Akademik Portal**: Publish departmental notices and exam announcements, view registered student and alumni roster. | Register via `/register/` or login |
| **`Guest`** | `/` | • Public directory, job listings, notices, registration (`/register/`), login (`/login/`). | Unauthenticated |

---

### 🧭 Dynamic Navigation Menu by User Role

The top navigation bar (`render_navbar`) dynamically detects the active user's session and displays role-tailored links:
* **Guest**: `👥 Users` • `📢 Notices` • `💼 Careers` • `📝 Applications` • `🔐 Giriş` • `✨ Register` • `📖 Swagger`
* **Student**: `🎓 Öğrenci Portalı` • `💼 Staj & İlanlar` • `📝 Başvurularım` • `📢 Duyurular` • `👥 Mezun Ağı` • `[🎓 User Name]` • `🚪 Çıkış`
* **Alumni**: `📜 Mezun Portalı` • `💼 İlanlar & Kariyer` • `🤝 Mentorluk Ağı` • `📢 Duyurular` • `[📜 User Name]` • `🚪 Çıkış`
* **Recruiter**: `💼 İşveren Portalı` • `➕ İlan Yönetimi` • `📋 Aday Başvuruları` • `👥 Yetenek Havuzu` • `[💼 User Name]` • `🚪 Çıkış`
* **Academic**: `🏛️ Akademik Portal` • `📢 Duyurular & Bülten` • `🎓 Öğrenci Listesi` • `💼 Staj Olanakları` • `[🏛️ User Name]` • `🚪 Çıkış`
* **Admin**: `👑 Admin Paneli` • `👥 Users` • `📢 Notices` • `💼 Careers` • `📝 Applications` • `[👑 Sude Doğan (Admin)]` • `🚪 Çıkış`

---

## 🌐 Interactive Web Interfaces & User Portals

### 🌍 Live Production (DigitalOcean + Coolify)
* 🏛️ **Main Application Hub:** [http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/](http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/)
* 🔐 **Login Page:** [http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/login/](http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/login/)
* ✨ **Registration Portal:** [http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/register/](http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/register/)
* 👑 **UniBridge Admin Control Center:** [http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/admin/](http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/admin/) *(Requires Admin role)*
* 💼 **Job Postings Interface:** [http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/job-postings/](http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/job-postings/)
* 🐙 **GitHub Developer Portfolio Explorer:** [http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/github-portfolio/](http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/github-portfolio/)
* 📖 **OpenAPI (Swagger UI):** [http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/api/swagger](http://f9o7rcpoufjopqmifqfq1zgs.138.68.102.212.sslip.io/api/swagger)

### 💻 Local Development
Open your browser to test each component locally:
* 🏛️ **Main Application Hub:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
* 🔐 **Login Page:** [http://127.0.0.1:8000/login/](http://127.0.0.1:8000/login/)
* ✨ **Registration Portal:** [http://127.0.0.1:8000/register/](http://127.0.0.1:8000/register/)
* 👑 **UniBridge Admin Control Center:** [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/) *(Requires Admin role)*
* 🎓 **Student Career & Internship Portal:** [http://127.0.0.1:8000/portal/student](http://127.0.0.1:8000/portal/student)
* 📜 **Alumni Solidarity & Mentorship Portal:** [http://127.0.0.1:8000/portal/alumni](http://127.0.0.1:8000/portal/alumni)
* 💼 **Corporate Recruiter & Talent Portal:** [http://127.0.0.1:8000/portal/recruiter](http://127.0.0.1:8000/portal/recruiter)
* 🏛️ **Academic Faculty & Departmental Portal:** [http://127.0.0.1:8000/portal/academic](http://127.0.0.1:8000/portal/academic)
* 👥 **User Directory Interface:** [http://127.0.0.1:8000/users/](http://127.0.0.1:8000/users/)
* 📢 **Announcement Management Interface:** [http://127.0.0.1:8000/announcements/](http://127.0.0.1:8000/announcements/)
* 💼 **Job Postings Management Interface:** [http://127.0.0.1:8000/job-postings/](http://127.0.0.1:8000/job-postings/)
* 📝 **Applications Management Interface:** [http://127.0.0.1:8000/applications/](http://127.0.0.1:8000/applications/)
* 🐙 **GitHub Developer Portfolio Explorer:** [http://127.0.0.1:8000/github-portfolio/](http://127.0.0.1:8000/github-portfolio/)
* 📖 **OpenAPI (Swagger UI):** [http://127.0.0.1:8000/api/swagger](http://127.0.0.1:8000/api/swagger)


