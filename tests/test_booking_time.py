from datetime import UTC, datetime, timedelta

import pytest
from fastapi import HTTPException

from models import Equipment
from schedule_service import validate_slot


@pytest.mark.parametrize(
    "days, minute, expected_detail",
    [
        (1, 30, "Choose an on-the-hour start time"),
        (-1, 0, "Choose a future start time"),
    ],
    ids=["not-on-the-hour", "past-time"],
)
def test_invalid_booking_time(
    mock_session, days, minute, expected_detail
):

    # Arrange
    day = datetime.now(UTC) + timedelta(days=days)

    start = day.replace(
        hour=10,
        minute=minute,
        second=0,
        microsecond=0
    )

    # Act
    with pytest.raises(HTTPException) as exc:
        validate_slot(
            mock_session,
            equipment_id=1,
            starts_at=start
        )

    # Assert
    assert exc.value.status_code == 422
    assert exc.value.detail == expected_detail

    mock_session.get.assert_not_called()



def test_valid_booking_time(mock_session):

    # Arrange
    tomorrow = datetime.now(UTC) + timedelta(days=1)

    start = tomorrow.replace(
        hour=10,
        minute=0,
        second=0,
        microsecond=0
    )

    mock_session.get.return_value = Equipment(
        id=1,
        name="ALD",
        location="Lab A"
    )

    # Act
    result = validate_slot(
        mock_session,
        equipment_id=1,
        starts_at=start
    )

    # Assert
    assert result == start

    mock_session.get.assert_called_once_with(Equipment, 1)