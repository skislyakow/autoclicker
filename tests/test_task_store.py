from app.task_store import TaskStore


def make_store(tmp_path, name="tasks.sqlite3"):
    return TaskStore(str(tmp_path / name))


def test_add_and_lease_in_fifo_order(tmp_path):
    store = make_store(tmp_path)
    first = store.add({"outcome": "1"})
    second = store.add({"outcome": "x"})

    assert store.count() == 2
    assert store.lease() == (first, {"outcome": "1"})
    assert store.count() == 1
    assert store.lease() == (second, {"outcome": "x"})
    assert store.lease() is None


def test_complete_removes_task(tmp_path):
    store = make_store(tmp_path)
    task_id = store.add({"outcome": "1"})
    leased_id, _ = store.lease()

    store.complete(leased_id)
    assert store.count() == 0
    assert task_id == leased_id


def test_fail_returns_task_to_queue(tmp_path):
    store = make_store(tmp_path)
    store.add({"outcome": "1"})
    task_id, _ = store.lease()

    store.fail(task_id)
    assert store.count() == 1
    assert store.lease()[0] == task_id


def test_recover_restores_processing_tasks_after_restart(tmp_path):
    store = make_store(tmp_path)
    store.add({"outcome": "1"})
    store.lease()

    assert store.count() == 0
    assert store.count("processing") == 1
    restarted = make_store(tmp_path)
    assert restarted.recover() == 1
    assert restarted.count() == 1
    assert restarted.lease()[1] == {"outcome": "1"}


def test_tasks_survive_new_store_instance(tmp_path):
    store = make_store(tmp_path)
    store.add({"match_name": "A - B", "outcome": "2", "bet_amount": 10})

    reopened = make_store(tmp_path)
    assert reopened.lease()[1]["match_name"] == "A - B"
