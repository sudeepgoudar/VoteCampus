# VoteCampus — College Election Portal

VoteCampus is a Flask application backed by PostgreSQL (including Supabase PostgreSQL). This corrected package preserves the pages and features in the supplied project while fixing the Admin Login endpoint and Manage Elections template problems.

## Current implemented features

- Public landing page
- Student registration and password login
- Student dashboard
- Election listing and candidate details
- One-vote-per-student-per-election enforcement (database unique constraint)
- Election results, available after an election is marked Completed
- Admin login using credentials from `.env`
- Admin dashboard, election creation, election status management, candidate uploads, and voting summary

## Important feature status

The current application uses password-based student login. SMS OTP verification, forgot-password delivery, and Twilio integration are **not implemented** in this package. The landing page's OTP wording is therefore descriptive UI text only and should not be treated as a working security feature. Configure and test an SMS provider before enabling OTP claims in a real deployment.

The application uses PostgreSQL, matching the supplied `psycopg` code and Supabase database. It is not a MySQL project.

## Windows setup (VS Code terminal)

1. Extract the ZIP.
2. Open the `VOTER` folder in VS Code.
3. Create a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

4. Install packages:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

5. Copy `.env.example` to `.env` and fill in your PostgreSQL/Supabase connection values, Flask secret, and admin credentials. Do not share `.env` or upload it to GitHub.
6. In your Supabase SQL Editor, review and run `database.sql`. If you already have tables and data, back them up first and compare the schema rather than blindly recreating or altering tables.
7. Start the app:

   ```powershell
   python app.py
   ```

8. Open `http://127.0.0.1:5000`.

## Main routes

- `/` — landing page
- `/register` — student registration
- `/voter-login` — student login
- `/dashboard` — student dashboard
- `/elections` — election list
- `/admin-login` — admin login
- `/admin-dashboard` — admin dashboard
- `/manage-elections` — manage election status

## Uploads

Candidate images are saved under `static/uploads/`. The folder is included with a `.gitkeep` file; uploaded images are not included in this clean source package.

## Security notes

- Use a strong `FLASK_SECRET_KEY` and strong admin password.
- Keep `.env` private.
- Use HTTPS in production.
- This is a college mini-project starter, not a certified election system. A production election needs independent security review, stronger identity verification, auditability, access controls, and privacy safeguards.
gunicorn
