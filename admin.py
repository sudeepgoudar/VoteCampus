
import os
import uuid
from datetime import date

import psycopg

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    current_app
)

from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from config import DB_CONFIG, validate_db_config


load_dotenv()

admin_bp = Blueprint('admin', __name__)

ADMIN_USERNAME = os.getenv('ADMIN_USERNAME')
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD')

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}


def get_db_connection():
    validate_db_config()
    return psycopg.connect(**DB_CONFIG)


def admin_required():
    return session.get('admin_logged_in') is True


def allowed_file(filename):
    return (
        bool(filename)
        and '.' in filename
        and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# ADMIN LOGIN
@admin_bp.route('/admin-login', methods=['GET', 'POST'])
def admin_login():

    if request.method == 'POST':

        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if (
            ADMIN_USERNAME
            and ADMIN_PASSWORD
            and username == ADMIN_USERNAME
            and password == ADMIN_PASSWORD
        ):
            session.clear()
            session['admin_logged_in'] = True

            return redirect(url_for('admin.admin_dashboard'))

        flash('Invalid admin username or password.')

    return render_template('login.html', login_type='admin')


# ADMIN DASHBOARD
@admin_bp.route('/admin-dashboard')
def admin_dashboard():

    if not admin_required():
        return redirect(url_for('admin.admin_login'))

    return render_template('admin_dashboard.html')


# CREATE ELECTION
@admin_bp.route('/create-election', methods=['GET', 'POST'])
def create_election():

    if not admin_required():
        return redirect(url_for('admin.admin_login'))

    if request.method == 'POST':

        name = request.form.get('election_name', '').strip()
        description = request.form.get('description', '').strip()
        start_date = request.form.get('start_date', '').strip()
        end_date = request.form.get('end_date', '').strip()
        status = request.form.get('status', '').strip()

        if not all([name, description, start_date, end_date, status]):
            flash('Please fill in all fields.')
            return redirect(url_for('admin.create_election'))

        try:
            start = date.fromisoformat(start_date)
            end = date.fromisoformat(end_date)

            if end < start:
                flash('End date cannot be before start date.')
                return redirect(url_for('admin.create_election'))

        except ValueError:
            flash('Please enter valid election dates.')
            return redirect(url_for('admin.create_election'))

        if status not in ['Upcoming', 'Active', 'Completed']:
            flash('Invalid election status.')
            return redirect(url_for('admin.create_election'))

        try:
            with get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO elections
                        (
                            election_name,
                            description,
                            start_date,
                            end_date,
                            status
                        )
                        VALUES (%s, %s, %s, %s, %s)
                    """, (
                        name,
                        description,
                        start_date,
                        end_date,
                        status
                    ))

            flash('Election created successfully!')
            return redirect(url_for('admin.admin_dashboard'))

        except Exception as e:
            print('Election error:', repr(e))
            flash('Could not create election.')

    return render_template('create_election.html')


# MANAGE CANDIDATES
@admin_bp.route('/manage-candidates')
def manage_candidates():

    if not admin_required():
        return redirect(url_for('admin.admin_login'))

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:

                cur.execute("""
                    SELECT
                        election_id,
                        election_name,
                        status
                    FROM elections
                    ORDER BY election_id DESC
                """)

                elections = cur.fetchall()

        return render_template(
            'manage_candidates.html',
            elections=elections
        )

    except Exception as e:
        print('Manage candidates error:', repr(e))
        flash('Unable to load elections.')
        return redirect(url_for('admin.admin_dashboard'))


# ADD CANDIDATE
@admin_bp.route(
    '/add-candidate/<int:election_id>',
    methods=['GET', 'POST']
)
def add_candidate(election_id):

    if not admin_required():
        return redirect(url_for('admin.admin_login'))

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:

                cur.execute("""
                    SELECT election_id, election_name
                    FROM elections
                    WHERE election_id = %s
                """, (election_id,))

                election = cur.fetchone()

                if not election:
                    flash('Election not found.')
                    return redirect(url_for('admin.manage_candidates'))

                if request.method == 'POST':

                    name = request.form.get('candidate_name', '').strip()
                    usn = request.form.get('usn', '').strip().upper()
                    department = request.form.get('department', '').strip()
                    year = request.form.get('academic_year', '').strip()
                    manifesto = request.form.get('manifesto', '').strip()
                    photo = request.files.get('photo')

                    if not all([name, usn, department, year, manifesto]):
                        flash('Please complete all candidate details.')
                        return redirect(
                            url_for(
                                'admin.add_candidate',
                                election_id=election_id
                            )
                        )

                    if not photo or not photo.filename:
                        flash('Please select a candidate photograph.')
                        return redirect(
                            url_for(
                                'admin.add_candidate',
                                election_id=election_id
                            )
                        )

                    if not allowed_file(photo.filename):
                        flash('Use JPG, JPEG, PNG or WEBP images only.')
                        return redirect(
                            url_for(
                                'admin.add_candidate',
                                election_id=election_id
                            )
                        )

                    safe_name = secure_filename(photo.filename)

                    if '.' not in safe_name:
                        flash('Invalid photograph filename.')
                        return redirect(
                            url_for(
                                'admin.add_candidate',
                                election_id=election_id
                            )
                        )

                    extension = safe_name.rsplit('.', 1)[1].lower()
                    filename = f"{uuid.uuid4().hex}.{extension}"

                    upload_folder = os.path.join(
                        current_app.root_path,
                        'static',
                        'uploads'
                    )

                    os.makedirs(upload_folder, exist_ok=True)

                    photo.save(
                        os.path.join(upload_folder, filename)
                    )

                    cur.execute("""
                        INSERT INTO candidates
                        (
                            election_id,
                            candidate_name,
                            department,
                            academic_year,
                            manifesto,
                            usn,
                            photo
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """, (
                        election_id,
                        name,
                        department,
                        year,
                        manifesto,
                        usn,
                        filename
                    ))

                    flash('Candidate added successfully!')

                    return redirect(
                        url_for(
                            'admin.add_candidate',
                            election_id=election_id
                        )
                    )

        return render_template(
            'add_candidate.html',
            election=election
        )

    except Exception as e:
        print('Candidate error:', repr(e))
        flash('Unable to save candidate. Check the terminal.')
        return redirect(url_for('admin.manage_candidates'))


# VOTING SUMMARY
@admin_bp.route('/admin-voting-summary')
def voting_summary():

    if not admin_required():
        return redirect(url_for('admin.admin_login'))

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:

                cur.execute("SELECT COUNT(*) FROM students")
                total_students = cur.fetchone()[0]

                cur.execute("SELECT COUNT(*) FROM elections")
                total_elections = cur.fetchone()[0]

                cur.execute("SELECT COUNT(*) FROM candidates")
                total_candidates = cur.fetchone()[0]

                cur.execute("SELECT COUNT(*) FROM votes")
                total_votes = cur.fetchone()[0]

                cur.execute("""
                    SELECT
                        e.election_id,
                        e.election_name,
                        e.status,
                        (
                            SELECT COUNT(*)
                            FROM candidates c
                            WHERE c.election_id = e.election_id
                        ) AS candidate_count,
                        (
                            SELECT COUNT(*)
                            FROM votes v
                            WHERE v.election_id = e.election_id
                        ) AS vote_count
                    FROM elections e
                    ORDER BY e.election_id DESC
                """)

                election_summary = cur.fetchall()

                cur.execute("""
                    SELECT
                        e.election_name,
                        c.candidate_name,
                        c.department,
                        COUNT(v.vote_id) AS vote_count
                    FROM candidates c
                    JOIN elections e
                        ON e.election_id = c.election_id
                    LEFT JOIN votes v
                        ON v.candidate_id = c.candidate_id
                        AND v.election_id = c.election_id
                    GROUP BY
                        e.election_id,
                        e.election_name,
                        c.candidate_id,
                        c.candidate_name,
                        c.department
                    ORDER BY
                        e.election_id DESC,
                        vote_count DESC
                """)

                candidate_summary = cur.fetchall()

        return render_template(
            'voting_summary.html',
            total_students=total_students,
            total_elections=total_elections,
            total_candidates=total_candidates,
            total_votes=total_votes,
            election_summary=election_summary,
            candidate_summary=candidate_summary
        )

    except Exception as e:
        print('Voting summary error:', repr(e))
        flash('Unable to load voting summary.')
        return redirect(url_for('admin.admin_dashboard'))


# MANAGE ELECTIONS
@admin_bp.route('/manage-elections')
def manage_elections():

    if not admin_required():
        return redirect(url_for('admin.admin_login'))

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:

                cur.execute("""
                    SELECT
                        election_id,
                        election_name,
                        description,
                        start_date,
                        end_date,
                        status
                    FROM elections
                    ORDER BY election_id DESC
                """)

                elections = cur.fetchall()

        print("Manage Elections Loaded:", len(elections))

        return render_template(
            'manage_elections.html',
            elections=elections
        )

    except Exception as e:
        print("Manage Elections Error:", repr(e))
        flash("Unable to load elections. Please check the database.")
        return redirect(url_for('admin.admin_dashboard'))


# UPDATE ELECTION STATUS
@admin_bp.route(
    '/update-election-status/<int:election_id>',
    methods=['POST']
)
def update_election_status(election_id):

    if not admin_required():
        return redirect(url_for('admin.admin_login'))

    status = request.form.get('status', '').strip()

    if status not in ['Upcoming', 'Active', 'Completed']:
        flash('Invalid election status.')
        return redirect(url_for('admin.manage_elections'))

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:

                cur.execute("""
                    UPDATE elections
                    SET status = %s
                    WHERE election_id = %s
                    RETURNING election_id
                """, (status, election_id))

                updated = cur.fetchone()

                if not updated:
                    flash('Election not found.')
                    return redirect(url_for('admin.manage_elections'))

        flash('Election status updated successfully!')

    except Exception as e:
        print('Update election status error:', repr(e))
        flash('Unable to update election status.')

    return redirect(url_for('admin.manage_elections'))


# ADMIN LOGOUT
@admin_bp.route('/admin-logout')
def admin_logout():

    session.clear()
    flash('Admin logged out successfully.')

    return redirect(url_for('admin.admin_login'))
