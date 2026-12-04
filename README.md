# Receipts Analyzer
Receipts Analyzer is a backend application for collecting and analyzing electronic receipts received via email.
It retrieves unread emails using IMAP, parses receipt HTML formats (Lenta, Magnit, Vkusvill), normalizes product names, and stores receipts and items in PostgreSQL.
New products may be matched to existing products with PostgreSQL trigram search and an OpenAI-compatible LLM; unmatched products are onboarded with category assignment.
### Features
- Retrieve electronic receipts from email via IMAP
- Parse receipt HTML using BeautifulSoup and extract purchase information, including product names, quantities, and prices
- Store parsed receipts in PostgreSQL
- Start mailbox synchronization through the FastAPI endpoint `POST /receipts/imap_sync`
- Categorize newly onboarded products using the saved classifier and keyword rules

### Architecture

```mermaid
flowchart TD
    Client[Client / Swagger UI]
    API[FastAPI]
    IMAP[IMAP client]
    Mailbox[Email provider]
    EmailParser[Email parser]
    HTMLParser[Receipt HTML parser]
    Normalize[Product name normalization]
    Match{Trigram candidates +<br/>LLM product match}
    Onboarding[Product onboarding]
    Categorize[ML classifier + keyword rules<br/>for new products]
    DB[(PostgreSQL)]

    Client --> API
    API --> IMAP
    IMAP <--> Mailbox
    IMAP --> EmailParser
    EmailParser --> HTMLParser
    HTMLParser --> Normalize
    Normalize --> Match
    
    Match --> |Matched| DB 
    Match --> |Not matched| Onboarding 
    Onboarding --> Categorize
    Categorize --> DB
    API --> DB
```

### Tech Stack
Python 3.13, FastAPI, PostgreSQL, SQLAlchemy, Alembic, Pydantic Settings, imap-tools, BeautifulSoup, OpenAI SDK, Uvicorn

## Getting Started Locally

**Requirements**: Python 3.13, PostgreSQL, git, access credentials to IMAP mailbox connection.

### 1. Clone the Repository

```bash
git clone https://github.com/nuts-ilyam/receipts-analyzer.git
cd receipts-analyzer
```

### 2. Environment Configuration
```bash
python -m venv .venv
```
Env Activation 

**Windows**
```bash
.venv\Scripts\activate
```
Dependencies installation 
```bash
pip install -r requirements.txt
```
Create `.env` file and copy the variables from `.env.example`.
```
db connection variables
DB_HOST=
DB_PORT=
DB_NAME=
DB_USER=
DB_PASSWORD=

imap authentication variables
IMAP_USER= #User email
IMAP_PASSWORD= #Use an App Password here, NOT your login password
IMAP_HOST= #IMAP host of email provider (Common hosts: 'imap.gmail.com', 'imap.mail.yahoo.com', '://office365.com')
```

## 3. Database creation
```sql
CREATE DATABASE receipts_db;
```
Be sure PostgreSQL is running and connection variables in `.env` are correct.

## 4. Run migrations
In Shell
```shell
alembic upgrade head 
```
It applies all available alembic migrations and updates database schema to 
the up-to-date state.

## 5. Run application via Uvicorn

```shell
uvicorn main:app --reload
```
Swagger UI: http://localhost:8000/docs
