"""Private quota checkpoints from a single live provider window."""
import time

MAX_AGE = 15 * 60


def checkpoint(board):
    """Report permission to start work. Deadlines and cancellation apply separately."""
    config = board["config"]
    if "window_minutes" not in config:
        return {"action": "continue"}
    reading = board.get("usage", {})
    now = time.time()
    result = dict(reading, window_minutes=config["window_minutes"])
    if "used" in reading:
        result["remaining"] = 100 - reading["used"]
        result["points_left"] = max(0, result["remaining"] - reading["floor"])
    if reading.get("stop"):
        return dict(result, action="stop", reason=reading["stop"])
    if not reading:
        return dict(result, action="refresh", reason="Record a live baseline")
    if now >= reading["reset_at"]:
        return dict(result, action="stop", reason="Usage window ended")
    if not result["points_left"]:
        return dict(result, action="stop", reason="Reserve reached")
    if reading.get("paused") or not 0 <= now - reading["at"] < MAX_AGE:
        return dict(result, action="refresh", reason=reading.get("paused", "Refresh live usage"))
    return dict(result, action="continue")


def record(board, used, minutes, reset_at, unavailable):
    config = board["config"]
    if "window_minutes" not in config:
        raise ValueError("No usage budget configured")
    previous = board.get("usage", {})
    if checkpoint(board)["action"] == "stop":
        raise ValueError("Usage budget closed")
    now = time.time()
    pause = None
    if unavailable:
        pause = "Usage unavailable"
    elif minutes != config["window_minutes"]:
        pause = "Check the configured window length"
    elif used is None or not 0 <= used <= 100 or not reset_at or not now < reset_at <= now + minutes * 60:
        pause = "Check used percent and reset time in Unix seconds"
    elif previous and reset_at != previous["reset_at"]:
        previous["stop"] = "Usage window changed"
    elif previous and used < previous["used"]:
        pause = "Usage decreased within this window"
    else:
        start = previous.get("start_used", used)
        floor = (config["keep_percent"] if "keep_percent" in config
                 else max(0, 100 - start - config["use_points"]))
        board["usage"] = dict(start_used=start, floor=floor, used=used, reset_at=reset_at, at=now)
    if pause:
        if previous:
            previous["paused"] = pause
        return dict(checkpoint(board), reason=pause)
    return checkpoint(board)


def require_capacity(board):
    decision = checkpoint(board)
    if decision["action"] != "continue":
        raise ValueError(decision["reason"])
