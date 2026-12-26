import pytest
from sqlalchemy.exc import IntegrityError

from src.modules.departments.models import Department
from src.modules.queues.service import all_public_queues, place_in_queue
from src.modules.tokens import service
from src.modules.tokens.models import Status, Token
from src.shared.errors import Conflict


def issue(db, data):
    outcome, token = service.register(db, data)
    assert outcome == "created"
    return token


def serve_next(db, time, minutes=5, counter="1"):
    token = service.call_next(db, 1, counter)
    service.start(db, token)
    time.advance(minutes=minutes)
    return service.complete(db, token)


# --- numbering


def test_numbers_count_up_per_department(db, department, person):
    other = Department(code="ENT", name="ENT", default_service_minutes=5, active=True)
    db.add(other)
    db.flush()
    assert issue(db, person(1)).label == "CAR-001"
    assert issue(db, person(2)).label == "CAR-002"
    assert issue(db, person(1, department_id=other.id)).label == "ENT-001"


def test_numbers_restart_each_day(db, person, time):
    issue(db, person(1))
    time.advance(days=1)
    assert issue(db, person(1)).label == "CAR-001"


def test_cancelled_number_is_not_reused(db, person):
    service.cancel(db, issue(db, person(1)))
    assert issue(db, person(2)).number == 2


# --- duplicates


def test_same_patient_gets_the_same_token_back(db, person):
    first = issue(db, person(1, name="Asha Rao", phone="9876543210"))
    outcome, again = service.register(db, person(1, name="asha  rao", phone="+91 98765 43210"))
    assert (outcome, again.id) == ("existing", first.id)


def test_duplicate_is_caught_while_being_served(db, person):
    issue(db, person(1))
    token = service.call_next(db, 1, "1")
    assert service.register(db, person(1)) == ("existing", token)
    service.start(db, token)
    assert service.register(db, person(1)) == ("existing", token)


def test_family_members_can_share_a_phone(db, person):
    issue(db, person(1, name="Asha", phone="9876543210"))
    issue(db, person(1, name="Ravi", phone="9876543210"))


def test_can_register_again_after_a_finished_visit(db, person, time):
    issue(db, person(1))
    serve_next(db, time)
    assert issue(db, person(1)).number == 2


def test_database_refuses_a_second_open_token(db, person):
    token = issue(db, person(1))
    db.add(
        Token(
            access_code="other",
            department_id=token.department_id,
            patient_id=token.patient_id,
            service_date=token.service_date,
            number=99,
            queue_position=99,
            source="phone",
            status=Status.WAITING.value,
            created_at=token.created_at,
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


# --- calling


def test_calls_in_order_of_arrival(db, person):
    for n in (1, 2, 3):
        issue(db, person(n))
    assert [service.call_next(db, 1, c).number for c in ("1", "2", "3")] == [1, 2, 3]


def test_counter_must_finish_before_calling_again(db, person):
    issue(db, person(1))
    issue(db, person(2))
    service.call_next(db, 1, "1")
    with pytest.raises(Conflict) as error:
        service.call_next(db, 1, "1")
    assert error.value.code == "counter_busy"


def test_empty_queue(db, department):
    with pytest.raises(Conflict) as error:
        service.call_next(db, 1, "1")
    assert error.value.code == "queue_empty"


def test_yesterdays_tokens_are_not_called(db, person, time):
    old = issue(db, person(1))
    time.advance(days=1)
    with pytest.raises(Conflict) as error:
        service.call_next(db, 1, "1")
    assert error.value.code == "queue_empty"
    with pytest.raises(Conflict) as error:
        service.cancel(db, old)
    assert error.value.code == "token_expired"


@pytest.mark.parametrize(
    "action", [service.recall, service.start, service.complete, service.mark_no_show, service.rejoin]
)
def test_waiting_token_rejects_actions_that_need_a_call(db, person, action):
    token = issue(db, person(1))
    with pytest.raises(Conflict) as error:
        action(db, token)
    assert error.value.code == "invalid_transition"


def test_completed_is_final(db, person, time):
    issue(db, person(1))
    token = serve_next(db, time)
    for action in (service.start, service.mark_no_show, service.rejoin, service.cancel):
        with pytest.raises(Conflict):
            action(db, token)


# --- no-shows


def test_no_show_frees_the_counter(db, person):
    issue(db, person(1))
    issue(db, person(2))
    missed = service.mark_no_show(db, service.call_next(db, 1, "1"))
    assert missed.status == Status.NO_SHOW
    assert service.call_next(db, 1, "1").number == 2


def test_rejoining_keeps_the_number_and_goes_to_the_back(db, person):
    for n in (1, 2, 3):
        issue(db, person(n))
    missed = service.mark_no_show(db, service.call_next(db, 1, "1"))
    service.rejoin(db, missed)
    assert [service.call_next(db, 1, c).number for c in ("1", "2", "3")] == [2, 3, 1]
    assert missed.no_show_count == 1


def test_registering_again_after_a_no_show_rejoins(db, person):
    issue(db, person(1))
    missed = service.mark_no_show(db, service.call_next(db, 1, "1"))
    assert service.register(db, person(1)) == ("rejoined", missed)
    assert missed.status == Status.WAITING


# --- closed departments


def test_closed_department_issues_nothing_new_but_finishes_its_queue(db, department, person):
    token = issue(db, person(1))
    department.active = False
    with pytest.raises(Conflict) as error:
        service.register(db, person(2))
    assert error.value.code == "department_closed"
    assert service.register(db, person(1)) == ("existing", token)
    assert service.call_next(db, 1, "1") is token


# --- place and wait


def test_place_and_wait_follow_the_queue(db, person, time):
    tokens = [issue(db, person(n)) for n in (1, 2, 3)]
    assert place_in_queue(db, tokens[2]) == (2, 20)

    service.start(db, service.call_next(db, 1, "1"))
    time.advance(minutes=4)
    assert place_in_queue(db, tokens[2]) == (1, 16)  # 6 left on the first visit, then 10
    assert place_in_queue(db, tokens[0]) == (None, None)


def test_second_counter_shortens_the_wait(db, department, person):
    for n in range(1, 7):
        issue(db, person(n))
    service.call_next(db, 1, "1")
    before = all_public_queues(db)[0].estimated_wait_minutes
    service.call_next(db, 1, "2")
    assert all_public_queues(db)[0].estimated_wait_minutes < before


def test_wait_learns_from_todays_visits(db, department, person, time):
    for n in range(1, 6):
        issue(db, person(n))
    for _ in range(3):
        serve_next(db, time, minutes=4)
    [queue] = all_public_queues(db)
    assert (queue.waiting_count, queue.estimated_wait_minutes) == (2, 8)
