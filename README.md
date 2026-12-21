# ResumeForge

**One master career profile. A tailored, ATS-friendly LaTeX resume for every job, using only facts you have verified.**

Upload your existing resumes once, build a reusable Master Career Profile, paste a job description, and generate a tailored PDF. Every rewrite is checked by a plain-code validator, so the AI cannot slip in skills, numbers, or achievements that are not in your profile.

---
## 📸 Application Screenshots

<table>
  <tr>
    <td width="50%" align="center">
      <b>Application Overview</b><br><br>
      <img src="https://github.com/user-attachments/assets/7fc90107-c7b6-4aad-ba41-53781d3842e7" width="100%">
    </td>
    <td width="50%" align="center">
      <b>Career Profile</b><br><br>
      <img src="https://github.com/user-attachments/assets/8b7d43f3-eaeb-4395-a26e-05fb5994f7a5" width="100%">
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <b>Job Description Analysis</b><br><br>
      <img src="https://github.com/user-attachments/assets/e6aeabcd-c529-44bb-8bd4-d17b77600a46" width="100%">
    </td>
    <td width="50%" align="center">
      <b>Generated Resume</b><br><br>
      <img src="https://github.com/user-attachments/assets/d5e17f9a-0337-41e6-b723-d59c1deef34c" width="100%">
    </td>
  </tr>
</table>


## Features

- **Resume upload and parsing:** PDF and DOCX, with file-type, size, and content checks. Hidden hyperlinks inside PDFs are extracted too.
- **AI structuring:** raw resume text becomes structured JSON (personal info, education, experience, projects, skills, certifications, achievements).
- **Master Career Profile:** edit, add, delete, and approve every item. Each item has a stable ID and records which upload it came from.
- **Job description analyzer:** compares the JD against your profile and shows **matched / partial / missing** skills, and ranks your projects and experience by relevance.
- **Selection:** tick exactly which projects and experience go into this resume.
- **Tailoring with a validator:** the AI rewrites bullets and the summary, then deterministic code rejects any new number, unknown technology, or skill you do not have. Rejected rewrites fall back to your original wording.
- **LaTeX to PDF:** safe escaping, Tectonic compile with shell escape disabled, PDF preview and download.
- **Versions:** every generated resume is saved separately (`.tex`, `.pdf`, job description, selected item IDs). Edit the LaTeX and recompile any time.

## The "verified facts only" guardrail

The AI never decides what is true. It only rewrites items you selected from your approved profile. The validator then checks each output in plain code:

1. Every number must already appear in the source item.
2. Skills that the job asks for but your profile lacks are blocked.
3. Capitalized technology or product names must exist in your profile.

Anything that fails is rejected and your original wording is used instead.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React (Vite) + Tailwind CSS |
| Backend | FastAPI (Python) |
| Database | SQLite (WAL mode) |
| Parsing | PyMuPDF, python-docx |
| AI | Google Gemini or Amazon Bedrock (switchable with one setting) |
| PDF | LaTeX built in Python, compiled with Tectonic |

## Project structure

```
resumeforge/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app and routers
│   │   ├── config.py          # settings from .env
│   │   ├── db.py              # SQLite setup
│   │   ├── parser.py          # PDF/DOCX text and hidden links
│   │   ├── uploads.py         # upload, validate, parse endpoints
│   │   ├── bedrock.py         # AI client (Gemini or Bedrock), with retries
│   │   ├── profile_schema.py  # prompt, schema, stable IDs, link repair
│   │   ├── profile.py         # Master Profile CRUD, merge, approve
│   │   ├── jd.py              # job description analyzer
│   │   ├── validator.py       # deterministic fact checker
│   │   ├── latex.py           # LaTeX builder, escaping, compile
│   │   └── generate.py        # tailoring, versions, PDF endpoints
│   ├── requirements.txt
│   └── .env                   # not committed
├── frontend/
│   └── src/
│       ├── App.jsx
│       ├── api.js
│       └── pages/             # Dashboard, Upload, Profile, Analyze, Versions
├── data/                      # not committed (local stand-in for the EBS volume)
└── README.md
```

## Run it locally

### Prerequisites

- Python 3.11+
- Node.js 18+
- [Tectonic](https://tectonic-typesetting.github.io/) on your PATH (needed for PDF output)
- An API key for Gemini, or AWS credentials with Bedrock access

### 1. Backend

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate      macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env`:

```
DATA_DIR=../data
MAX_UPLOAD_MB=5
AI_PROVIDER=gemini
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
# For Bedrock instead:
# AI_PROVIDER=bedrock
# AWS_REGION=ap-southeast-2
# BEDROCK_MODEL_ID=apac.amazon.nova-lite-v1:0
```

Start the server:

```bash
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Vite proxies `/api` to the backend.

### 3. Use it

1. **Upload** a resume (PDF or DOCX) and click **Build profile**.
2. **Profile:** review, fix, and **Approve**.
3. **Analyze:** paste a job description and click **Analyze**, then tick the items to include.
4. Click **Generate resume**.
5. **Versions:** preview, download the PDF, or edit the LaTeX and recompile.

## Security notes

- Uploads are limited to PDF and DOCX, capped by size, and checked by file signature (not just extension). Stored files get random names.
- All user text is escaped before it reaches LaTeX. Tectonic runs with shell escape off, and hand-edited LaTeX that uses file or shell commands is rejected.
- Compiles run one at a time with a timeout.
- Secrets live only in `.env`, which is git-ignored. Never commit API keys.
- This is a single-user app. Put basic auth in front of it (for example Nginx) before exposing it to the internet.

## AWS deployment (in progress)

The app is designed to run on a hardened EC2 server. The `DATA_DIR` setting means moving to EBS is a config change (`DATA_DIR=/data`), not a code change.

Target architecture:

```
Browser -> Nginx (basic auth, static React build, proxy /api)
              |
           FastAPI (systemd) + Tectonic
              |
        /data  (KMS-encrypted gp3 EBS volume)
        ├─ resumeforge.db
        ├─ uploads/
        └─ versions/
              |
        DLM daily snapshots (7-day retention)

Admin -> SSM Session Manager (no SSH, no key pair)
```

| Service | Role |
|---|---|
| EC2 | Runs the app and the LaTeX compiler |
| EBS | Separate encrypted `/data` volume for the database, uploads, and every version |
| IAM role | SSM access and permission for the AI provider (Bedrock, or one SSM parameter for the Gemini key) |
| Security Group | Inbound 80/443 only, no port 22 |


## Privacy

Resumes contain personal data. In this version your data stays on your machine (or your own EBS volume), except for the text sent to the AI provider you choose. Use sample data for demos and screenshots.

## License

Add a license of your choice (for example MIT) before making the repo public.
