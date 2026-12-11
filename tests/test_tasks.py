from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health() -> None:
    r = client.get('/health')
    assert r.status_code == 200
    assert r.json() == {'status': 'ok'}

def test_create_and_complete() -> None:
    t = client.post('/tasks', json={'title': 'a'}).json()
    tid = t['id']
    assert client.post(f'/tasks/{tid}/complete').json()['status'] == 'done'

def test_rename_task() -> None:
    tid = client.post('/tasks', json={'title': 'old'}).json()['id']
    r = client.patch(f'/tasks/{tid}', json={'title': 'new'})
    assert r.status_code == 200
    assert r.json()['title'] == 'new'

def test_rename_task_rejects_empty_title() -> None:
    tid = client.post('/tasks', json={'title': 'keep'}).json()['id']
    assert client.patch(f'/tasks/{tid}', json={'title': ''}).status_code == 422
    assert client.patch(f'/tasks/{tid}', json={'title': '   '}).status_code == 422
    titles = {t['id']: t['title'] for t in client.get('/tasks').json()}
    assert titles[tid] == 'keep'

def test_rename_missing_task() -> None:
    assert client.patch('/tasks/99999', json={'title': 'x'}).status_code == 404

def test_delete_task() -> None:
    tid = client.post('/tasks', json={'title': 'b'}).json()['id']
    r = client.delete(f'/tasks/{tid}')
    assert r.status_code == 204
    assert tid not in [t['id'] for t in client.get('/tasks').json()]
    assert client.delete(f'/tasks/{tid}').status_code == 404

def test_filter_by_status_done_returns_only_done() -> None:
    """Bug condition exploration. Validates: Requirements 1.1, 1.2, 2.1"""
    from app import main
    main.TASKS.clear()
    main._next_id = 1
    client.post('/tasks', json={'title': 'todo-task'})
    done_id = client.post('/tasks', json={'title': 'done-task'}).json()['id']
    client.post(f'/tasks/{done_id}/complete')
    r = client.get('/tasks', params={'status': 'done'})
    assert r.status_code == 200
    assert [t['id'] for t in r.json()] == [done_id]
    assert all(t['status'] == 'done' for t in r.json())


from hypothesis import given, settings, strategies as st


@settings(max_examples=50, deadline=None)
@given(items=st.lists(
    st.tuples(st.text(min_size=1, max_size=20).filter(lambda s: s.strip()), st.booleans()),
    max_size=15,
))
def test_property_unfiltered_listing_returns_every_task(items) -> None:
    """Property 2: Unfiltered listing returns every task. **Validates: Requirements 3.1**"""
    from app import main
    main.TASKS.clear()
    main._next_id = 1
    created_ids = []
    for title, complete in items:
        tid = client.post('/tasks', json={'title': title}).json()['id']
        created_ids.append(tid)
        if complete:
            client.post(f'/tasks/{tid}/complete')
    r = client.get('/tasks')
    assert r.status_code == 200
    assert sorted(t['id'] for t in r.json()) == sorted(created_ids)
    assert len(r.json()) == len(items)


@settings(max_examples=50, deadline=None)
@given(
    items=st.lists(
        st.tuples(st.text(min_size=1, max_size=20).filter(lambda s: s.strip()), st.booleans()),
        max_size=15,
    ),
    status=st.sampled_from(['todo', 'done', 'other', '']),
)
def test_property_filtered_is_order_preserving_subsequence(items, status) -> None:
    """Property 3: Filtering preserves task objects and relative order.
    **Validates: Requirements 4.1**"""
    from app import main
    main.TASKS.clear()
    main._next_id = 1
    for title, complete in items:
        tid = client.post('/tasks', json={'title': title}).json()['id']
        if complete:
            client.post(f'/tasks/{tid}/complete')
    unfiltered = client.get('/tasks').json()
    filtered = client.get('/tasks', params={'status': status}).json()
    # filtered must be a subsequence of unfiltered, with fields unchanged
    it = iter(unfiltered)
    assert all(any(f == u for u in it) for f in filtered)


_status_st = st.sampled_from(['todo', 'done', 'other', '', 'DONE', 'in progress'])


@settings(max_examples=50, deadline=None)
@given(
    statuses=st.lists(_status_st, max_size=15),
    value=_status_st,
)
def test_property_filter_returns_exactly_matching_tasks(statuses, value) -> None:
    """Property 1: Filtering returns exactly the matching tasks.
    **Validates: Requirements 2.1, 2.2**"""
    from app import main
    main.TASKS.clear()
    main._next_id = 1
    for i, s in enumerate(statuses, start=1):
        main.TASKS[i] = {'id': i, 'title': f't{i}', 'status': s}
    main._next_id = len(statuses) + 1
    r = client.get('/tasks', params={'status': value})
    assert r.status_code == 200
    expected = [i for i, s in enumerate(statuses, start=1) if s == value]
    assert [t['id'] for t in r.json()] == expected
    assert all(t['status'] == value for t in r.json())


def test_filter_unknown_status_returns_empty_list() -> None:
    """Unknown status yields 200 and []. Validates: Requirements 2.2"""
    from app import main
    main.TASKS.clear()
    main._next_id = 1
    client.post('/tasks', json={'title': 'one'})
    done_id = client.post('/tasks', json={'title': 'two'}).json()['id']
    client.post(f'/tasks/{done_id}/complete')
    client.post('/tasks', json={'title': 'three'})
    r = client.get('/tasks', params={'status': 'nonexistent'})
    assert r.status_code == 200
    assert r.json() == []
