"""Should this scheduled run do anything? (Oct 27 2026, user: start ~30 minutes before the games, not all day.)
The half-hourly checks (PREGAME_CRONS) only proceed when a game tips within SOON_MIN minutes without its group DM;
the run then stays on until every game today is sent. The morning refresh, the Monday email, pushes and manual runs always proceed.
Writes go=true/false to $GITHUB_OUTPUT. Standard library only, so it runs before anything is installed."""
import datetime as dt, json, os, sys
from zoneinfo import ZoneInfo

PREGAME_CRONS = {"40 15-23,0-3 * * *", "0,30 15-23,0-3 * * *"}   # UTC, hourly in game hours (was every 30 min)
SOON_MIN = 70       # proceed only if a game tips within this many minutes (hourly backup checks since Nov 15 2026, so every game gets one)


def games(data):
    out = [(g["date"], g["time"]) for g in data.get("schedule", [])]
    for team, l in (data.get("lineups") or {}).items():     # games only RotoWire lists (preseason)
        if l.get("home") and l.get("time") and l.get("date"):
            out.append((l["date"], l["time"]))
    return out


def go(data, now, sent=None):
    """A game tipping within SOON_MIN minutes (ET) that has no group DM yet."""
    et = ZoneInfo("America/New_York")
    today = now.astimezone(et).date().isoformat()
    for g in data.get("schedule", []) + [{"date": l["date"], "time": l["time"], "away": l.get("vs"), "home": t}
                                          for t, l in (data.get("lineups") or {}).items() if l.get("home") and l.get("time")]:
        tip = dt.datetime.fromisoformat(f"{g['date']}T{g['time']}").replace(tzinfo=et)
        if now < tip <= now + dt.timedelta(minutes=SOON_MIN) and f"dm {g['date']} {g['away']}@{g['home']}" not in (sent or {}):
            return True
    return False


LEAD_MIN = 30       # the timer starts the real run this long before each tip (user, Oct 27 2026)


ESPN_SB = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={}"
ESPN_CODE = {"GS": "GSW", "NY": "NYK", "SA": "SAS", "NO": "NOP", "UTAH": "UTA", "WSH": "WAS"}


def espn_tips(now, days=2):
    """[(date, away, home, "HH:MM")] in ET for today and the next days, from ESPN's scoreboard (standard library only:
    the timer has no packages). Nov 29 2026: the schedule feed had MIA@CLE at 6 PM, really 3:30 PM, and no refresh had
    run to correct it, so the timer woke for the 4 PM games and the 3:30 game tipped without its report."""
    import urllib.request
    et = ZoneInfo("America/New_York")
    out = []
    for i in range(days):
        day = (now.astimezone(et) + dt.timedelta(days=i)).strftime("%Y%m%d")
        try:
            req = urllib.request.Request(ESPN_SB.format(day), headers={"User-Agent": "nba-board timer"})
            sb = json.load(urllib.request.urlopen(req, timeout=20))
        except Exception as e:
            print(f"gate: ESPN tip times unavailable ({e})", file=sys.stderr)
            continue
        for ev in sb.get("events", []):
            try:
                c = ev["competitions"][0]
                t = {x["homeAway"]: x["team"]["abbreviation"] for x in c["competitors"]}
                tip = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(et)
            except (KeyError, ValueError, IndexError):
                continue
            out.append((tip.date().isoformat(), ESPN_CODE.get(t["away"], t["away"]), ESPN_CODE.get(t["home"], t["home"]),
                        tip.strftime("%H:%M")))
    return out


def fix_schedule(data, tips):
    """Use ESPN's tip times; add ESPN games the schedule doesn't have for that date."""
    sched = data.setdefault("schedule", [])
    by = {(g["date"], g["away"], g["home"]): g for g in sched}
    for date, away, home, hm in tips:
        g = by.get((date, away, home))
        if g:
            if g["time"] != hm:
                print(f"gate: {away}@{home} tips {hm}, not {g['time']} (ESPN)", file=sys.stderr)
                g["time"] = hm
        else:
            sched.append({"date": date, "time": hm, "away": away, "home": home})
    return data


def next_start(data, now, sent=None, after=None):
    """Seconds until the timer should start the real run: LEAD_MIN before the next game (the next 2 days; Nov 15 2026:
    the timer no longer stops after the last game and waits for GitHub's morning schedule, which ran 6 hours late and
    missed a 1 PM game) that has no group DM yet and tips after `after` (a datetime, to move past a game already
    handled); 0 if that moment has passed but the game hasn't tipped; -1 if nothing is scheduled. Returns (seconds, tip)."""
    et = ZoneInfo("America/New_York")
    horizon = now + dt.timedelta(days=2)
    tips = []
    for g in data.get("schedule", []) + [{"date": l["date"], "time": l["time"], "away": l.get("vs"), "home": t}
                                          for t, l in (data.get("lineups") or {}).items() if l.get("home") and l.get("time")]:
        tip = dt.datetime.fromisoformat(f"{g['date']}T{g['time']}").replace(tzinfo=et)
        if now < tip <= horizon and (after is None or tip > after) \
                and f"dm {g['date']} {g['away']}@{g['home']}" not in (sent or {}):
            tips.append(tip)
    if not tips:
        return -1, None
    tip = min(tips)
    return max(0, int((tip - dt.timedelta(minutes=LEAD_MIN) - now).total_seconds())), tip


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--next-start":     # gate.py --next-start data.json email_log.json [after]
        d = json.load(open(sys.argv[2]))
        sent = json.load(open(sys.argv[3])) if os.path.exists(sys.argv[3]) else {}
        after = dt.datetime.fromisoformat(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] else None
        now = dt.datetime.now(dt.timezone.utc)
        fix_schedule(d, espn_tips(now))
        secs, tip = next_start(d, now, sent, after)
        print(secs, tip.isoformat() if tip else "")
        sys.exit(0)
    ev, sched = os.environ.get("EVENT", ""), os.environ.get("SCHEDULE", "")
    ok = True
    if ev == "schedule" and sched in PREGAME_CRONS:
        try:
            log = sys.argv[2] if len(sys.argv) > 2 else "email_log.json"
            sent = json.load(open(log)) if os.path.exists(log) else {}
            now = dt.datetime.now(dt.timezone.utc)
            d = fix_schedule(json.load(open(sys.argv[1] if len(sys.argv) > 1 else "data.json")), espn_tips(now))
            ok = go(d, now, sent)
        except Exception as e:          # can't tell: run, to be safe
            print(f"gate: {e}")
    print(f"gate: {'go' if ok else 'no game in the next %d minutes needs its group DM: nothing to do' % SOON_MIN}")
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as f:
        f.write(f"go={'true' if ok else 'false'}\n")
