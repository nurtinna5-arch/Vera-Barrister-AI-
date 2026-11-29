# VERA by JusticeAccess

**Truth. Justice. Fairness.** · সত্য। ন্যায়বিচার। ন্যায্যতা।

VERA is a local MVP of an AI-assisted Access to Justice platform operated by JusticeAccess. Its mission is
to make access to legal information, affordable legal assistance and professional legal services easier,
more transparent and more accessible.

> VERA gives general legal information, not legal advice. It does not replace a qualified lawyer or
> emergency services. This is a **demo**: do not enter real personal, medical, legal or financial information.

## Project overview

| Module | Purpose |
|---|---|
| `app.py` | Streamlit interface (12 pages, English/Bangla) |
| `authority_directory.py` | Country-specific directory of competent authorities (Bangladesh, UK, US) |
| `complaint_workflow.py` | Structured complaints, evidence index, sharing approval, confirmed-only submission tracking |
| `vera_chat.py` | VERA conversation engine built on the orchestrator (no UI code) |
| `access.py` | Verified-only professional access, admin access, reviewer visibility |
| `ui/` | Reusable presentation components: `avatar.py` (VERA's SVG character), `theme.py` (palette + CSS), `components.py` (brand, icons, service cards, chat bubbles, progress steps) |
| `.streamlit/config.toml` | White and dusty-blue Streamlit theme |
| `legal_router.py` | Central orchestrator: input checks, country handling, department routing, urgency, follow-up questions |
| `safety.py` | High-risk detection (danger, domestic violence, threats, detention, medical danger, deadlines) |
| `case_assessment.py` | Rule-based initial assessment (no final legal determination) |
| `agents/` | Seven department modules (+ `base.py`, and `barristers.py` professional tools) |
| `source_manager.py` | Legal source register with verification status; no scraping |
| `referral_manager.py` | Provider directory (verified-only live listings) and paid-service disclosure |
| `document_assistant.py` | Labelled drafts: case summary, chronology, evidence checklist, complaint letter, questions for a lawyer |
| `analytics.py` | Research dashboard metrics, simulated demo data, consent-based anonymised export |
| `database.py` | SQLite (built-in `sqlite3`), parameterised queries, consent, session-scoped records |
| `config.py`, `i18n.py` | Environment-based configuration, roles, services, UI strings |

Departments: Medical Justice · Banking and Financial Justice · General Legal Help · Housing Justice ·
Civil Justice · Women Protection · Human Rights and Illegal Arrest.

Countries currently configured: Bangladesh, United Kingdom, and "Other / not listed". VERA never infers the
country from the language a user writes in; it asks.

## VERA's identity and interface

VERA is shown as an original, hand-built SVG character (`ui/avatar.py`): a young adult legal-technology
assistant in a British barrister's white wig, black gown, white wing collar and bands, with glasses and a warm
smile. The same SVG is used everywhere (sidebar, home portrait, chat avatar, favicon). No external images.

Palette: white `#FFFFFF`, dusty blue `#829BB5`, soft dusty blue `#A9BBCD`, pale blue `#EEF3F7`, navy text
`#24364B`, soft grey `#F5F7F9`, border `#DCE4EC`.

Pages: Home · Talk to VERA · Justice Services · Submit a Case · My Cases · Human Review Network · Find Legal Help ·
Free Services · Professional Services · VERA for Barristers · Justice Research Dashboard · Privacy and Settings.

### Talk to VERA (chat)

The chat is connected to VERA's real backend: every reply comes from the safety screen, the orchestrator, the
department modules, the assessment builder and the source register. **This backend is rule-based.** No external
AI model or API is called, and the chat says so in its header. Responses are not free-form generated text.

* Safety screening runs on every message; urgent guidance is shown first.
* VERA asks which country's law applies unless one is selected in the sidebar (never inferred from language).
* Department follow-up questions, then an initial assessment with official pathways and verification status.
* Save the case (explicit consent) to get a case reference, then request human review.
* Attachments: the file name and size are noted; **file contents are never stored or analysed.** Set
  `VERA_CHAT_ATTACHMENTS=false` to hide the attachment button.

### Human review and professional access

* Professional roles **cannot be self-selected**. An administrator adds a provider record, verifies it, then issues
  a one-time access code (only a SHA-256 hash is stored). Unverified or demo records cannot receive or use a code.
* Administrator access is disabled unless `VERA_ADMIN_CODE` (12+ characters) is set in the environment or `.env`.
* Case owners can request or withdraw a review; only an administrator can assign a **verified** reviewer, and only
  the assigned reviewer can see the case details and set "in review", "reviewed" or "referred".
* Case owners see reviewer details only for verified reviewers, and a contact only if it is verified.
* Existing databases are upgraded automatically (new columns are added; no data is removed).

## VERA's purpose: from a problem to accountability

VERA (Barrister AI) is human-led and AI-assisted. It helps people move from **a problem → a structured complaint →
verified evidence → the correct authority → human review → appropriate action → follow-up and accountability**.
It supports justice; it does not replace independent investigation, legal advice, regulators, courts or due process.

* **Three countries:** Bangladesh, United Kingdom, United States (other countries get general information only).
* **Authority directory** (`authority_directory.py`, page *Authority Directory*): for each sector VERA lists the
  institutions with legal powers (regulators, commissions, ombudsmen, enforcement bodies) - independent bodies first.
  Seed records hold only the official name, type and website and are **unverified**. Mandate, complaint types,
  procedure, contact and enforcement powers stay empty until an administrator records them from the official source
  (with source URL, date and reviewer). **VERA does not invent institutions, powers, contacts or procedures.**
  Where no competent body is recorded (e.g. a housing regulator for Bangladesh), VERA says so.
* **High Commissions and Embassies** are typed as *consular* and only suggested when the account has a cross-border
  element - never as regulators, and always after the competent authority.
* **Complaint workflow** (My Cases → *Complaint and referral*): possible issues are worded as allegations, not
  findings; a structured complaint with chronology and evidence index is drafted for human review; personal details
  are withheld until the user explicitly approves sharing; a case can only be marked *submitted* after a verified
  reviewer has reviewed it and the user has approved; *acknowledged / under investigation / response received* can
  only be recorded with the authority's confirmation (acknowledgement needs its reference number).
* **Doctor accountability:** VERA never decides that a doctor is at fault or should lose their licence; drafts ask
  the regulator to act within its powers after due process.
* **Systemic patterns** (admin): anonymised groups of independently reported, research-consented cases about the
  same country, sector and authority; small groups are suppressed; output is for human review only.

## Requirements

* Python 3.9 or newer (tested on 3.9.6)
* `streamlit` (tested on 1.50.0) and `pandas` (installed with Streamlit)

## Installation

```bash
cd justiceaccess
python3 -m venv ../.venv          # or reuse an existing virtual environment
source ../.venv/bin/activate
python3 -m pip install -r requirements.txt
```

## Launching the application

With the virtual environment activated:

```bash
python3 -m streamlit run app.py
```

(If `python3` on your system does not have Streamlit installed, activate the virtual environment first.)

## Running tests

```bash
python3 -m unittest discover -s tests -v
```

Run from inside `justiceaccess/`. With the virtual environment active, all tests run (including full-app UI tests
via Streamlit's `AppTest`); with a Python that lacks Streamlit, the 5 full-app tests are skipped.

Tests cover routing, country selection, urgency detection, case creation/retrieval/deletion, session
isolation, SQL-injection safety, empty input, source verification status, referral verification,
free/paid classification, consent, data minimisation, draft labelling and safety escalation.

## Demo mode

* The app runs without any AI API key, using a rule-based assistant.
* Sidebar: choose language, country and page. Everyone starts as a public user.
* **Admin** (requires `VERA_ADMIN_CODE`, sign in under Privacy and Settings) can: issue professional access codes,
  assign verified reviewers, generate and delete simulated demo cases (dashboard), mark sources verified (only
  after ticking that they personally checked them), check link reachability, add provider records.
* All simulated records are labelled `SIMULATED` and can be excluded from the dashboard.

## Verified information policy

* The source register is seeded with official bodies (legislation sites, courts, regulators, ombudsmen,
  legal aid) for the UK and Bangladesh. **None of them has been verified by a reviewer**, so all are shown
  as "Not yet verified" with no verification date.
* The emergency numbers shown (e.g. 999) are widely published but are also shown as not yet verified in
  VERA's register.
* **No lawyers, barristers, fees or providers are included.** Live listings show "No verified listing is
  currently available" until an admin adds a real, verified provider.
* The link checker sends a single HEAD request on demand; it records reachability only and never marks
  content as verified.

## Privacy limitations

* Case details are saved only after explicit consent; e-mail addresses and long phone-number-like
  sequences are redacted before saving.
* Each browser session gets a random private session key; cases are only visible to that key. Keep the key
  (Privacy and Settings) to reopen cases later.
* Users can delete individual cases or all their data.
* The database is an unencrypted local SQLite file (`data/vera.db`). This MVP is **not production-secure**
  and is **not certified compliant** with data-protection or legal-services regulation.

## Known limitations

* Routing and urgency detection are keyword-based and will miss or misclassify some situations,
  especially indirect wording or mixed-language text.
* Bangla content was written for this MVP and has not been reviewed by a professional translator or lawyer.
* Only two countries have source records; no jurisdiction-specific legal rules (e.g. time limits) are given.
* Access codes are a local-MVP mechanism, not production authentication (no accounts, rate limiting, MFA,
  encryption at rest or audit log).
* The chat is rule-based; it follows a fixed flow and does not understand free conversation like a language model.
* No case-law database: the barrister workspace never generates authorities and flags all citations as
  unverified unless matched to a reviewer-verified source.
* No payments, bookings, or automatic contact with lawyers or authorities.

## Future AI integration

`config.py` reads `VERA_AI_PROVIDER`, `VERA_AI_MODEL` and `VERA_AI_API_KEY` from the environment (see
`.env.example`). These are integration hooks only — no AI model is called in this MVP. The chat engine
(`vera_chat.py`) is the place to add one, behind `config.ai_enabled()`. A future integration should:

1. Keep source retrieval (`source_manager`) separate from generated explanations and only cite records from
   the register, preserving their verification status.
2. Run `safety.assess_risk` before and independent of any model call, so urgent guidance is never delayed.
3. Keep every output labelled as a draft / general information.
4. Never send case data to a provider without the user's explicit consent.


## Deployment (GitHub + Streamlit Community Cloud)

### What to upload
Upload **the contents of the `justiceaccess/` folder** as the root of a new GitHub repository (so `app.py` sits at
the top level of the repository). Do **not** upload the parent `A TO JUSTICE` folder: it contains the local `.venv`.

The `.gitignore` already keeps these out of Git: `.env`, `.streamlit/secrets.toml`, everything in `data/` except
`data/.gitkeep` (your local `vera.db` with any cases), `.venv/`, `__pycache__/`, exported drafts and datasets.
Before your first push, run `git status --ignored` and check that `data/vera.db` and any `.env` appear as ignored.

### Steps
1. Create a new **empty** repository on GitHub (private is recommended while you review it).
2. In a terminal:
   ```bash
   cd "/path/to/justiceaccess"
   git init
   git add .
   git status            # check the file list: no .env, no secrets.toml, no .db files
   git commit -m "VERA by JusticeAccess - initial public demo"
   git branch -M main
   git remote add origin https://github.com/<your-account>/<your-repo>.git
   git push -u origin main
   ```
3. Go to share.streamlit.io → **Create app** → choose the repository, branch `main`, main file path `app.py`.
4. **Advanced settings:** choose Python **3.9** (the version this project was tested with; 3.11/3.12 are supported by
   the pinned packages but were not tested here).
5. **Advanced settings → Secrets:** paste the contents of `.streamlit/secrets.toml.example`, keeping
   `VERA_PUBLIC_DEMO = "true"`. Leave `VERA_ADMIN_CODE` empty unless you need the admin tools; if you set it, use a
   long random value. Never put secrets in the repository.
6. Deploy. Visit the app and check the sidebar shows **PUBLIC DEMO**.

### How the public demo behaves
* `VERA_PUBLIC_DEMO=true` seeds clearly labelled **simulated** cases for the research dashboard, lets visitors add
  **fictional example cases** (My Cases → *Add a fictional example case*), shows a public-demo notice, and deletes
  visitors' cases automatically after `VERA_RETENTION_HOURS` (default 24).
* Streamlit Community Cloud storage is temporary and shared by all visitors: the SQLite database resets when the app
  restarts. Do not use the public demo for real cases.
* Error details are hidden from visitors (`client.showErrorDetails = "none"`), uploads are limited to 5 MB and chat
  attachments are never stored.
* No AI provider is called. If you later add one, put its key only in Streamlit **Secrets** (`VERA_AI_API_KEY`).

### Before going beyond a demo
This is an MVP. A real service handling personal, medical or legal data would need proper authentication, encrypted
persistent storage, a data-protection assessment, verified authority and provider data, legal review of the Bangla
and English content, and professional-regulatory advice on the referral model.
