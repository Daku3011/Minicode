from datetime import datetime, timezone, timedelta
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool
import pytest

from core.models import User, Problem, Submission
from services.learning_service import get_stats_summary


@pytest.fixture(name="session")
def session_fixture():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_get_stats_summary_naive_and_aware_timestamps(session: Session):
    user = User(
        username="teststudent",
        email="test@example.com",
        hashed_password="hash",
        xp=50,
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    problem = Problem(
        title="Sample Problem",
        description="Desc",
        difficulty="Easy",
        subject="Algorithms",
    )
    session.add(problem)
    session.commit()
    session.refresh(problem)

    now_naive = datetime.utcnow()
    now_aware = datetime.now(timezone.utc)
    old_naive = now_naive - timedelta(days=45)

    sub_naive = Submission(
        user_id=user.id,
        problem_id=problem.id,
        status="accepted",
        score=100,
        timestamp=now_naive,
    )
    sub_aware = Submission(
        user_id=user.id,
        problem_id=problem.id,
        status="accepted",
        score=100,
        timestamp=now_aware,
    )
    sub_old = Submission(
        user_id=user.id,
        problem_id=problem.id,
        status="rejected",
        score=0,
        timestamp=old_naive,
    )

    session.add_all([sub_naive, sub_aware, sub_old])
    session.commit()

    # Must execute without TypeError: can't compare offset-naive and offset-aware datetimes
    stats = get_stats_summary(user.id, session)

    assert stats["total_submissions"] == 3
    assert stats["total_solved"] == 1
    assert stats["accepted"] == 2
    assert stats["recent_submissions_count"] == 2
    assert len(stats["recent_activity"]) == 3
