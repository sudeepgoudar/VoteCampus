from app import app


def test_landing_page_loads():
    client = app.test_client()
    response = client.get('/')
    assert response.status_code == 200
    assert b'VoteCampus' in response.data


def test_student_login_page_loads():
    client = app.test_client()
    response = client.get('/voter-login')
    assert response.status_code == 200


def test_admin_login_page_loads():
    client = app.test_client()
    response = client.get('/admin-login')
    assert response.status_code == 200
