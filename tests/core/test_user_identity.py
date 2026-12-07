"""Context-specific display data, no credentials or historical data writes."""
from uuid import uuid4
from sqlalchemy import event
from core.test_company_users import catalog
from app.models.local_credential import LocalCredentialRecord
from app.api.routes.company_users import read_company_users
from app.services.user_identity import member_labels, self_identity, identity_label


def test_management_and_industrial_contexts_keep_distinct_visibility(catalog):
    for user in (17,18,19):
        catalog.add(LocalCredentialRecord(user_id=user,credential_id=uuid4(),external_identity_id=user,
            email=f'person{user}@example.test',password_hash='$argon2id$synthetic-unit-test'))
    catalog.flush()
    statements=[]
    def observe(conn,cursor,statement,*args):statements.append(statement)
    event.listen(catalog.connection(),'before_cursor_execute',observe)
    try:
        assert member_labels(catalog,101,{17,18,19})=={17:'person17@example.test'}
        assert member_labels(catalog,101,{17,18,19},active_only=False)=={17:'person17@example.test',19:'person19@example.test'}
        assert member_labels(catalog,101,{17,18,19},active_only=False,role='company_admin')=={17:'person17@example.test'}
        assert len(statements)==3 and all('password_hash' not in s for s in statements)
        page=read_company_users(catalog,101)
        assert [r['displayName'] for r in page['items']]==['person17@example.test','person19@example.test']
        assert self_identity(catalog,17)=='person17@example.test'
        assert self_identity(catalog,999) is None
    finally:event.remove(catalog.connection(),'before_cursor_execute',observe)


def test_names_then_current_email_and_empty_fallback():
    assert identity_label(first_name='Ada',last_name='Lovelace',email='hidden@example.test')=='Ada Lovelace'
    assert identity_label(full_name=' Grace Hopper ',email='hidden@example.test')=='Grace Hopper'
    assert identity_label(email=' \t ') is None
