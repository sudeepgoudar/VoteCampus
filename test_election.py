from app import app


def test_admin_election_routes_are_registered():
    endpoints = {rule.endpoint for rule in app.url_map.iter_rules()}
    assert 'admin.admin_login' in endpoints
    assert 'admin.manage_elections' in endpoints
    assert 'admin.update_election_status' in endpoints


def test_manage_elections_requires_admin_session():
    client = app.test_client()
    response = client.get('/manage-elections')
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/admin-login')
