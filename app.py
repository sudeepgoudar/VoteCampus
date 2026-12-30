
import os

import psycopg
from psycopg.errors import UniqueViolation

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from config import DB_CONFIG, validate_db_config
from admin import admin_bp


# --------------------------------------------------
# FLASK CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)

app.secret_key = (
    os.getenv("FLASK_SECRET_KEY")
    or "local-development-only-change-this-secret"
)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

# Register admin blueprint
app.register_blueprint(admin_bp)


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_db_connection():
    validate_db_config()
    return psycopg.connect(**DB_CONFIG)


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route('/')
def home():
    return render_template('index.html')


# --------------------------------------------------
# STUDENT REGISTRATION
# --------------------------------------------------

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        full_name = request.form.get('full_name', '').strip()
        usn = request.form.get('usn', '').strip().upper()
        department = request.form.get('department', '').strip()
        academic_year = request.form.get('academic_year', '').strip()
        mobile = request.form.get('mobile', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not all([
            full_name,
            usn,
            department,
            academic_year,
            mobile,
            password
        ]):
            flash("Please fill in all required fields.")
            return redirect(url_for('register'))

        if password != confirm_password:
            flash("Passwords do not match!")
            return redirect(url_for('register'))

        if not mobile.isdigit() or len(mobile) != 10:
            flash("Enter a valid 10-digit mobile number.")
            return redirect(url_for('register'))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)

        try:
            with get_db_connection() as conn:
                with conn.cursor() as cursor:

                    cursor.execute("""
                        INSERT INTO students
                        (
                            full_name,
                            usn,
                            department,
                            academic_year,
                            mobile,
                            password
                        )
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (
                        full_name,
                        usn,
                        department,
                        academic_year,
                        mobile,
                        hashed_password
                    ))

            flash("Registration successful! Please login.")
            return redirect(url_for('voter_login'))

        except UniqueViolation:
            flash("USN or mobile number already registered.")

        except psycopg.Error as error:
            print("Registration error:", repr(error))
            flash("Registration failed. Please try again.")

        return redirect(url_for('register'))

    return render_template('register.html')


# --------------------------------------------------
# STUDENT LOGIN
# --------------------------------------------------

@app.route('/voter-login', methods=['GET', 'POST'])
def voter_login():

    if request.method == 'POST':

        mobile = request.form.get('mobile', '').strip()
        password = request.form.get('password', '')

        try:
            with get_db_connection() as conn:
                with conn.cursor() as cursor:

                    cursor.execute("""
                        SELECT
                            student_id,
                            full_name,
                            usn,
                            password
                        FROM students
                        WHERE mobile = %s
                    """, (mobile,))

                    student = cursor.fetchone()

            if student and check_password_hash(student[3], password):

                session.clear()

                session['student_id'] = student[0]
                session['student_name'] = student[1]
                session['student_usn'] = student[2]

                return redirect(url_for('dashboard'))

            flash("Invalid mobile number or password.")

        except psycopg.Error as error:
            print("Login error:", repr(error))
            flash("Unable to login. Please try again.")

    return render_template('login.html', login_type='voter')


# --------------------------------------------------
# STUDENT DASHBOARD
# --------------------------------------------------

@app.route('/dashboard')
def dashboard():

    if 'student_id' not in session:
        return redirect(url_for('voter_login'))

    return render_template(
        'dashboard.html',
        name=session.get('student_name'),
        usn=session.get('student_usn')
    )


# --------------------------------------------------
# ELECTIONS PAGE
# --------------------------------------------------

@app.route('/elections')
def elections():

    if 'student_id' not in session:
        return redirect(url_for('voter_login'))

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:

                cursor.execute("""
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

                election_list = cursor.fetchall()

        return render_template(
            'elections.html',
            elections=election_list
        )

    except psycopg.Error as error:
        print("Elections error:", repr(error))
        flash("Unable to load elections.")
        return redirect(url_for('dashboard'))


# --------------------------------------------------
# CANDIDATES PAGE
# --------------------------------------------------

@app.route('/candidates/<int:election_id>')
def candidates(election_id):

    if 'student_id' not in session:
        return redirect(url_for('voter_login'))

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:

                cursor.execute("""
                    SELECT election_name
                    FROM elections
                    WHERE election_id = %s
                """, (election_id,))

                election = cursor.fetchone()

                if not election:
                    flash("Election not found.")
                    return redirect(url_for('elections'))

                cursor.execute("""
                    SELECT
                        candidate_id,
                        candidate_name,
                        department,
                        academic_year,
                        manifesto,
                        usn,
                        photo
                    FROM candidates
                    WHERE election_id = %s
                    ORDER BY candidate_id
                """, (election_id,))

                candidate_list = cursor.fetchall()

        return render_template(
            'candidates.html',
            election_id=election_id,
            election_name=election[0],
            candidates=candidate_list
        )

    except psycopg.Error as error:
        print("Candidates error:", repr(error))
        flash("Unable to load candidates.")
        return redirect(url_for('elections'))


# --------------------------------------------------
# VOTING PAGE
# --------------------------------------------------

@app.route('/vote/<int:election_id>', methods=['GET', 'POST'])
def vote(election_id):

    if 'student_id' not in session:
        return redirect(url_for('voter_login'))

    student_id = session['student_id']

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:

                cursor.execute("""
                    SELECT election_name, status
                    FROM elections
                    WHERE election_id = %s
                """, (election_id,))

                election = cursor.fetchone()

                if not election:
                    flash("Election not found.")
                    return redirect(url_for('elections'))

                if (election[1] or '').strip().lower() != 'active':
                    flash("This election is not active for voting.")
                    return redirect(url_for('elections'))

                if request.method == 'POST':

                    candidate_id = request.form.get('candidate_id', '')

                    if not candidate_id.isdigit():
                        flash("Please select a candidate.")
                        return redirect(
                            url_for('vote', election_id=election_id)
                        )

                    cursor.execute("""
                        INSERT INTO votes
                        (
                            election_id,
                            candidate_id,
                            student_id
                        )
                        SELECT
                            %s,
                            candidate_id,
                            %s
                        FROM candidates
                        WHERE candidate_id = %s
                        AND election_id = %s
                        ON CONFLICT (student_id, election_id)
                        DO NOTHING
                        RETURNING vote_id
                    """, (
                        election_id,
                        student_id,
                        int(candidate_id),
                        election_id
                    ))

                    result = cursor.fetchone()

                    if result:
                        flash("Your vote has been recorded.")
                    else:
                        flash(
                            "You have already voted or selected "
                            "an invalid candidate."
                        )

                    return redirect(
                        url_for('vote', election_id=election_id)
                    )

                cursor.execute("""
                    SELECT EXISTS (
                        SELECT 1
                        FROM votes
                        WHERE student_id = %s
                        AND election_id = %s
                    )
                """, (student_id, election_id))

                has_voted = cursor.fetchone()[0]

                cursor.execute("""
                    SELECT
                        candidate_id,
                        candidate_name,
                        department,
                        academic_year,
                        manifesto,
                        usn,
                        photo
                    FROM candidates
                    WHERE election_id = %s
                    ORDER BY candidate_id
                """, (election_id,))

                candidate_list = cursor.fetchall()

        return render_template(
            'vote.html',
            election_id=election_id,
            election_name=election[0],
            candidates=candidate_list,
            has_voted=has_voted
        )

    except psycopg.Error as error:
        print("Voting error:", repr(error))
        flash("Unable to process voting.")
        return redirect(url_for('elections'))


# --------------------------------------------------
# RESULTS LIST PAGE
# --------------------------------------------------

@app.route('/results')
def results_list():

    if 'student_id' not in session:
        return redirect(url_for('voter_login'))

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:

                cursor.execute("""
                    SELECT
                        election_id,
                        election_name,
                        description,
                        start_date,
                        end_date,
                        status
                    FROM elections
                    WHERE LOWER(TRIM(status)) = 'completed'
                    ORDER BY election_id DESC
                """)

                completed_elections = cursor.fetchall()

        return render_template(
            'results_list.html',
            elections=completed_elections
        )

    except psycopg.Error as error:
        print("Results list error:", repr(error))
        flash("Unable to load completed elections.")
        return redirect(url_for('dashboard'))


# --------------------------------------------------
# INDIVIDUAL ELECTION RESULTS
# --------------------------------------------------

@app.route('/results/<int:election_id>')
def results(election_id):

    if 'student_id' not in session:
        return redirect(url_for('voter_login'))

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:

                cursor.execute("""
                    SELECT election_name, status
                    FROM elections
                    WHERE election_id = %s
                """, (election_id,))

                election = cursor.fetchone()

                if not election:
                    flash("Election not found.")
                    return redirect(url_for('results_list'))

                if (election[1] or '').strip().lower() != 'completed':
                    flash("Results have not been published yet.")
                    return redirect(url_for('results_list'))

                cursor.execute("""
                    SELECT
                        c.candidate_id,
                        c.candidate_name,
                        c.department,
                        COUNT(v.vote_id) AS total_votes
                    FROM candidates c
                    LEFT JOIN votes v
                        ON c.candidate_id = v.candidate_id
                        AND v.election_id = c.election_id
                    WHERE c.election_id = %s
                    GROUP BY
                        c.candidate_id,
                        c.candidate_name,
                        c.department
                    ORDER BY
                        total_votes DESC,
                        c.candidate_id
                """, (election_id,))

                rows = cursor.fetchall()

        total_votes = sum(row[3] for row in rows)

        results_data = []

        for row in rows:

            percentage = (
                (row[3] / total_votes) * 100
                if total_votes > 0 else 0
            )

            results_data.append({
                'candidate_id': row[0],
                'name': row[1],
                'department': row[2],
                'votes': row[3],
                'percentage': round(percentage, 1)
            })

        winner = (
            results_data[0]
            if results_data and total_votes > 0
            else None
        )

        return render_template(
            'result.html',
            election_name=election[0],
            results=results_data,
            total_votes=total_votes,
            winner=winner
        )

    except psycopg.Error as error:
        print("Results error:", repr(error))
        flash("Unable to load election results.")
        return redirect(url_for('results_list'))


# --------------------------------------------------
# STUDENT LOGOUT
# --------------------------------------------------

@app.route('/logout')
def logout():

    session.clear()

    flash("You have logged out successfully.")

    return redirect(url_for('voter_login'))


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == '__main__':
    app.run(debug=True)
