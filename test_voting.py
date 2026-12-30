from pathlib import Path


def test_database_schema_has_one_vote_constraint():
    schema = Path('database.sql').read_text(encoding='utf-8')
    assert 'UNIQUE (student_id, election_id)' in schema
    assert 'vote_candidate_belongs_to_election' in schema
