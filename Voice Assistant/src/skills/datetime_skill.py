import datetime


class DateTimeSkill:
    """Provides real-time date, time, weekday, and year information."""

    @staticmethod
    def get_time() -> str:
        """Returns the current formatted local time."""
        now = datetime.datetime.now()
        # Formatted like '7:45 PM'
        time_str = now.strftime("%I:%M %p").lstrip("0")
        return f"The current time is {time_str}."

    @staticmethod
    def get_date() -> str:
        """Returns the current formatted date and day."""
        now = datetime.datetime.now()
        day_of_week = now.strftime("%A")
        date_str = now.strftime("%B %d, %Y")
        return f"Today is {day_of_week}, {date_str}."

    @staticmethod
    def get_day_of_week() -> str:
        """Returns the current day of the week."""
        now = datetime.datetime.now()
        return f"Today is {now.strftime('%A')}."

    @staticmethod
    def get_year() -> str:
        """Returns the current year."""
        now = datetime.datetime.now()
        return f"The current year is {now.year}."
