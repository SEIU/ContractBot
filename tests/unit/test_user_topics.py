from pathlib import Path

from app.utils.queues import QueryQueue


def _insert_query(queue, topic, timestamp, user, seq=1):
    queue.cursor.execute(
        "INSERT INTO queries (Topic, Timestamp, User, Seq, Query, Model) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (topic, timestamp, user, seq, topic, "default"),
    )


def _insert_nickname(queue, topic, nickname):
    queue.cursor.execute(
        "INSERT INTO nicknames (Topic, Nickname) VALUES (?, ?)",
        (topic, nickname),
    )


def test_user_topics_are_newest_first(tmp_path: Path):
    queue = QueryQueue(db_file=tmp_path / "queue.db")
    # Nickname rows are inserted oldest-first, which is not the response order.
    _insert_nickname(queue, "topic-old", "Old nickname")
    _insert_nickname(queue, "topic-mid", "Mid nickname")
    _insert_nickname(queue, "topic-new", "New nickname")
    _insert_query(queue, "topic-old", "2024-01-01 00:00:00", "alice")
    _insert_query(queue, "topic-mid", "2024-06-01 00:00:00", "alice")
    _insert_query(queue, "topic-new", "2024-03-01 00:00:00", "alice")
    # A later query on the oldest topic makes that topic the newest.
    _insert_query(queue, "topic-old", "2025-01-01 00:00:00", "alice", seq=2)
    # Another user's later query must not reorder Alice's topics.
    _insert_query(queue, "topic-mid", "2026-01-01 00:00:00", "bob")
    queue.conn.commit()

    topics = queue.get_user_topics("alice")

    assert list(topics) == ["topic-old", "topic-mid", "topic-new"]
    assert topics["topic-old"] == "Old nickname"
    assert queue.get_user_topics("nobody") == {}
