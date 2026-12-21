"""Taskwarrior for the desktop column: due days, tasks finished today, then the most urgent pending tasks by date."""

from datetime import datetime, timezone
import json
import subprocess


# Rows that fit the column desktop.lua draws.
LIMIT = 6


def local(stamp):
    return datetime.strptime(stamp, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).astimezone()


def label(day, today):
    days = (day - today).days
    if days < 0:
        return f"{-days}d overdue"
    return ("Today", "Tomorrow")[days] if days < 2 else f"{day:%a} {day.day} {day:%b}"


def render(tasks, done, now):
    # Tasks tagged nocal stay off the calendar; waiting tasks stay off the list, as in the next report.
    lines = [" ".join(sorted({f"{local(task['due']):%Y%m%d}" for task in tasks
                              if task.get("due") and "nocal" not in task.get("tags", [])})),
             str(sum(local(task["end"]).date() == now.date() for task in done))]
    listed = [task for task in tasks if not (task.get("wait") and local(task["wait"]) > now)]
    urgent = sorted(listed, key=lambda task: -task.get("urgency", 0))[:LIMIT]
    # Due stamps sort as text; "~" puts undated tasks last.
    for task in sorted(urgent, key=lambda task: task.get("due", "~")):
        # Tabs and newlines separate fields, so they never survive inside a description.
        text = " ".join(task["description"].split())
        if task.get("due"):
            day = local(task["due"]).date()
            lines.append(f"{day:%Y%m%d}\t{label(day, now.date())}\t{text}")
        else:
            lines.append(f"-\t\t{text}")
    return "\n".join(lines) + "\n"


def export(*filters):
    result = subprocess.run(
        ["/home/linuxbrew/.linuxbrew/bin/task", "rc.verbose=nothing", *filters, "export"],
        capture_output=True, text=True, check=True, timeout=10,
    )
    return json.loads(result.stdout)


def main():
    now = datetime.now().astimezone()
    print(render(export("status:pending"), export("status:completed", "end.after:today-1d"), now), end="")


if __name__ == "__main__":
    main()
