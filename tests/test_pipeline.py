import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
import datetime as dt
import update_data as u
u.today_et = lambda: dt.date(2026, 10, 6)
import slack_assign
slack_assign.PAUSED = False   # the tests check sending itself, paused or not
slack_assign.OWNER_ONLY = False

CBS = """
<div class="TableBaseWrapper"><div class="TeamLogoNameLockup"><span class="TeamName"><a>L.A. Clippers</a></span></div>
<table><tbody>
<tr><td><span class="CellPlayerName--short"><a>M. Strus</a></span><span class="CellPlayerName--long"><a>Max Strus</a></span></td>
<td>SG</td><td>Mon, Oct 5</td><td>Foot</td><td>Expected to be out until at least Nov 2</td></tr>
<tr><td><span class="CellPlayerName--long"><a>Bradley Beal</a></span></td><td>SG</td><td>Sun, Oct 4</td><td>Knee</td><td>Game Time Decision</td></tr>
</tbody></table></div>"""

# Real Covers layout (Oct 6 2026): <b> status, padded abbreviated names, note in a collapsed row.
COVERS = """
<div class="covers-CoversMatchups-teamName"><a class="covers-CoversMatchups-imgLink" href="/sport/basketball/nba/teams/main/atlanta-hawks">Atlanta<br/><span>Hawks</span></a></div>
<table class="table table-sm covers-CoversMatchups-Table"><thead><tr><th>Player</th><th>POS</th><th>Status</th><th></th></tr></thead><tbody>
<tr><td><a class="player-link" href="/sport/basketball/nba/players/403756/henri-veesaar">H.                                        Veesaar</a></td><td>C</td>
<td><b>Out For Season - ACL</b><br/>(
Sun, Sep 20)</td><td><a href="#injuryCollapseAATL0"></a></td></tr>
<tr class="collapse" id="injuryCollapseAATL0"><td colspan="4"><div>Veesaar was diagnosed with a torn right ACL and is expected to miss the 2026-27 season.</div></td></tr>
<tr><td><a class="player-link" href="/sport/basketball/nba/players/239513/mouhamed-gueye">M.                                        Gueye</a></td><td>PF</td>
<td><b>Out - Foot</b><br/>(
Tue, Jul 14)</td><td><a href="#injuryCollapseAATL1"></a></td></tr>
<tr class="collapse" id="injuryCollapseAATL1"><td colspan="4"><div>Gueye underwent surgery on fractured foot and is to be re-evaluated in 3-4 months.</div></td></tr>
<tr><td><a class="player-link" href="/sport/basketball/nba/players/1/trae-young">T. Young</a></td><td>PG</td>
<td><b>Questionable - Ankle</b><br/>( Mon, Oct 5)</td><td></td></tr>
</tbody></table>"""

ESPN = {"injuries": [{"displayName": "Boston Celtics", "injuries": [
    {"status": "Out", "date": "2026-10-04T12:00Z", "athlete": {"displayName": "Jayson Tatum"},
     "details": {"type": "Achilles", "returnDate": "2026-12-01"}, "shortComment": "Rehab continues."},
    {"status": "Day-To-Day", "date": "2026-10-05T12:00Z", "athlete": {"displayName": "Derrick White"},
     "details": {"type": "Ankle", "side": "Left"}},
    {"status": "Day-To-Day", "date": "2026-10-06T00:29Z", "athlete": {"displayName": "Aaron Wiggins"},
     "details": {"type": "Not Specified", "detail": "Laceration", "location": "Lips"}}]}]}

def espn_team(name, **cols):
    return {"team": {"displayName": name}, "depthchart": [{"positions": {
        p: {"athletes": [{"displayName": n} for n in names]} for p, names in cols.items()}}]}


# Real RotoWire layout (Oct 6 2026), trimmed to one game.
ROTO = """<h1>NBA Daily Starting Lineups</h1><div>Starting lineups for October 6, 2026</div>
<div class="lineup is-nba"><div class="lineup__time">7:00 PM ET</div>
<a class="lineup__team is-visit"><div class="lineup__abbr">BKN</div></a><a class="lineup__team is-home"><div class="lineup__abbr">CHA</div></a>
<ul class="lineup__list is-visit"><li class="lineup__status is-confirmed">Confirmed Lineup</li>
<li class="lineup__player"><div class="lineup__pos">PG</div><a title="Ben Saraf">Ben Saraf</a></li>
<li class="lineup__player"><div class="lineup__pos">SF</div><a title="Michael Porter">M. Porter</a><span class="lineup__inj">Ques</span></li>
<li><button>Projected Minutes</button></li>
<li class="lineup__title is-middle">MAY NOT PLAY</li>
<li class="lineup__player has-injury-status"><div class="lineup__pos">G</div><a title="Mikel Brown">M. Brown</a><span class="lineup__inj">Out</span></li>
<li class="lineup__player has-injury-status"><div class="lineup__pos">F</div><a title="Noah Clowney">N. Clowney</a><span class="lineup__inj">Prob</span></li></ul>
<ul class="lineup__list is-home"><li class="lineup__status is-expected">Expected Lineup</li>
<li class="lineup__player"><div class="lineup__pos">PG</div><a title="Dennis Schroder">D. Schroder</a></li></ul></div>"""


def test_until_parsers():
    assert u.parse_until("Expected to be out until at least Jan 2") == "2027-01-02"
    assert u.parse_until("Expected to be out until at least Nov 2") == "2026-11-02"
    assert u.parse_duration_until("out at least 4 weeks", "2026-10-04") == "2026-11-01"
    assert u.parse_duration_until("re-evaluated in two weeks", "2026-10-04") == "2026-10-18"
    assert u.parse_duration_until("expected to miss the season", "2026-10-04") == ""


def test_cbs():
    r = u.parse_cbs(CBS)
    assert [(x["team"], x["player"], x["kind"], x["until"]) for x in r] == [
        ("LAC", "Max Strus", "O", "2026-11-02"), ("LAC", "Bradley Beal", "G", "")]
    assert r[1]["through"]


def test_covers():
    r = u.parse_covers(COVERS)
    assert [(x["team"], x["player"], x["kind"], x.get("st")) for x in r] == [
        ("ATL", "Henri Veesaar", "O", None), ("ATL", "Mouhamed Gueye", "O", None), ("ATL", "Trae Young", "G", "q")]
    assert r[0]["upd"] == "2026-09-20" and r[0]["until"] == "" and r[0]["injury"] == "ACL"
    assert r[1]["upd"] == "2026-07-14" and r[1]["until"] == "2026-10-12"
    assert r[2]["through"] and r[2]["injury"] == "Ankle"
    assert r[0]["url"].endswith("#:~:text=H.%20Veesaar")      # the name as Covers prints it


def test_status_words():
    assert [u.classify_status(t) for t in ["Out", "Out For Season", "Day-To-Day", "Game Time Decision", "Doubtful"]] == ["O", "O", "G", "G", "G"]
    assert [u.status_code(t) for t in ["Doubtful", "Questionable", "Probable", "Game Time Decision", "Day-To-Day"]] == ["doubt", "q", "prob", None, None]


def test_espn():
    r = u.parse_espn(ESPN)
    assert r[0]["kind"] == "O" and r[0]["until"] == "2026-12-01" and r[0]["injury"] == "Achilles"
    assert r[1]["kind"] == "G" and r[1]["injury"] == "Left Ankle"
    assert r[2]["injury"] == "Laceration"


def test_espn_depth():
    team, d = u.parse_espn_depth(espn_team("Atlanta Hawks",
        pg=["CJ McCollum", "Kingston Flemings", "RayJ Dennis"], sg=["Nickeil Alexander-Walker", "CJ McCollum", "Luguentz Dort"],
        sf=["Dyson Daniels", "Aaron Wiggins"], pf=["Jalen Johnson", "Aaron Wiggins", "Mouhamed Gueye"],
        c=["Onyeka Okongwu", "Jock Landale", "Zuby Ejiofor", "Henri Veesaar"]))
    assert team == "ATL"
    # bench ranked by best depth slot: Flemings, Wiggins, Landale (2nd), Dennis, Dort (3rd) = rotation; Gueye 6th
    assert d["PG"] == "CJ McCollum/Kingston Flemings,RayJ Dennis/"
    assert d["SG"] == "Nickeil Alexander-Walker/Luguentz Dort/"
    assert d["SF"] == "Dyson Daniels/Aaron Wiggins/"
    assert d["PF"] == "Jalen Johnson//Mouhamed Gueye"
    assert d["C"] == "Onyeka Okongwu/Jock Landale/Zuby Ejiofor,Henri Veesaar"


def test_rotowire():
    lineups, inj = u.parse_rotowire(ROTO)
    assert lineups["BKN"] == {"date": "2026-10-06", "time": "19:00", "vs": "CHA", "home": False, "confirmed": True,
                              "starters": [{"pos": "PG", "name": "Ben Saraf"}, {"pos": "SF", "name": "Michael Porter"}]}
    assert lineups["CHA"]["confirmed"] is False
    assert [(r["player"], r["st"], r["kind"], r["through"]) for r in inj] == [
        ("Michael Porter", "q", "G", "2026-10-06"), ("Mikel Brown", "out", "O", "2026-10-06"),   # tag "Out" = out
        ("Noah Clowney", "q", "G", "2026-10-06")]                                        # other tags = questionable
    assert inj[1]["note"] == "RotoWire tag: Out"
    assert inj[1]["url"].endswith("#:~:text=M.%20Brown")


def test_schedule_et():
    g, sk = u.parse_schedule([
        {"DateUtc": "2026-10-21 01:30:00Z", "HomeTeam": "San Antonio Spurs", "AwayTeam": "Oklahoma City Thunder", "Location": "Frost Bank Center"},
        {"DateUtc": "2026-11-28 00:00:00Z", "HomeTeam": "New York Knicks", "AwayTeam": "Miami Heat", "Location": "MSG"},
        {"DateUtc": "2026-12-04 05:00:00Z", "HomeTeam": "To be announced", "AwayTeam": "To be announced", "Location": "TBA"}])
    assert (g[0]["date"], g[0]["time"]) == ("2026-10-20", "21:30")
    assert (g[1]["date"], g[1]["time"]) == ("2026-11-27", "19:00") and sk == 1


def test_minutes_csv():
    m = u.parse_minutes_csv("player,team,mpg\nJalen Brunson,NYK,35.2\nBad,NYK,x\n")
    assert m == {"Jalen Brunson": 35.2}


def test_beat_classification():
    tweets = [{"text": "Alvarado is questionable for tonight with a sore knee.", "created_at": "2026-10-06T15:00:00Z", "handle": "writer", "url": "https://x.com/writer/status/1"},
              {"text": "Great win last night.", "created_at": "2026-10-06T15:01:00Z", "handle": "writer", "url": "https://x.com/writer/status/2"}]
    fake = lambda p: '[{"player":"Jose Alvarado","status":"questionable","injury":"knee","note":"Sore knee.","tweet_index":0},{"player":"X","status":"bogus","tweet_index":0}]'
    r = u.classify_tweets("NYK", tweets, fake)
    assert len(r) == 1 and r[0]["src"] == "@writer" and r[0]["st"] == "q" and r[0]["through"] == "2026-10-08"


def test_pregame_window():
    sch = [{"date": "2026-10-21", "time": "19:30"}]
    at = lambda h, m: dt.datetime(2026, 10, 21, h, m, tzinfo=u.ET)
    assert u.game_starting_soon(sch, at(18, 50), 45)
    assert not u.game_starting_soon(sch, at(18, 30), 45)
    assert not u.game_starting_soon(sch, at(19, 45), 45)


def test_email_due_and_build():
    import email_report as e
    data = {"schedule": [{"date": "2026-10-21", "time": "19:30", "away": "MIA", "home": "NYK"}],
            "lineups": {"CHA": {"date": "2026-10-21", "time": "19:00", "vs": "BKN", "home": True, "confirmed": False,
                                "starters": [{"pos": "PG", "name": "Dennis Schroder"}]}},
            "depth": {"NYK": {"PG": "Jalen Brunson/Miles McBride/", "C": "Karl-Anthony Towns//"}},
            "injuries": [{"team": "NYK", "player": "Jalen Brunson", "src": "ESPN", "kind": "O", "injury": "Ankle",
                          "until": "", "through": "", "url": "https://x/#b"}]}
    now = dt.datetime(2026, 10, 21, 18, 55, tzinfo=u.ET)
    assert [k for k, _ in e.due_games(data, now, 40, {})] == ["2026-10-21 BKN@CHA", "2026-10-21 MIA@NYK"]
    assert [k for k, _ in e.due_games(data, now, 40, {"2026-10-21 BKN@CHA": "x"})] == ["2026-10-21 MIA@NYK"]
    subject, body, text = e.build(data, [g for _, g in e.due_games(data, now, 40, {})], "2026-10-21")
    assert "MIA @ NYK 7:30 PM" in subject and 'href="https://x/#b"' in body
    assert "PG Miles McBride (in for Jalen Brunson)" in text and "Expected starters (RotoWire" in text


def test_matchup_alerts(monkeypatch):
    import email_report as _e
    monkeypatch.setattr(_e, 'MATCHUP_ALERTS', True)   # switched off on the site for now; the feature is kept
    import build_matchup_alerts as b, email_report as e
    opps = ["ATL", "BOS", "BKN", "CHA", "CHI", "CLE", "DAL", "DEN", "DET", "GS", "HOU", "IND", "LAC", "LAL", "MEM",
            "MIA", "MIL", "MIN", "NO", "NY", "OKC", "ORL", "PHI", "PHX", "POR", "SA", "SAC", "TOR", "UTAH", "WSH"]
    jokic = ["Nikola Jokic"] + [35.0] * 30 + ["DEN"]
    jokic[opps.index("DET") + 1] = 28.0          # well below his usual
    jokic[opps.index("DEN") + 1] = None          # never plays his own team
    grid = [[None] + opps + ["team"], jokic, ["Empty Row"] + [None] * 30 + ["SA"]]
    jokic[opps.index("BOS") + 1] = 44.0          # well above, but only 3 games -> no alert
    log = [(False, str(i), 28.0, "DET", "Nikola Jokic", "2025-26", "DEN") for i in range(5)] + \
          [(False, str(i), 44.0, "BOS", "Nikola Jokic", "2025-26", "DEN") for i in range(3)] + \
          [(True, "9", None, "DET", "Nikola Jokic", "2025-26", "DEN")]    # did not play: not counted
    games = b.games_played(log)
    assert games[("Nikola Jokic", "DET")] == 5 and games[("Nikola Jokic", "BOS")] == 3
    alerts = b.alerts_from_grid(grid, games)
    assert [(a["player"], a["opp"], a["dir"], a["games"]) for a in alerts] == [("Nikola Jokic", "DET", "down", 5)]
    data = {"matchup_alerts": alerts, "depth": {"DEN": {"C": "Nikola Jokic//"}}}
    assert e.matchup_alerts_for(data, "DEN", "DET", [], []) == [("Nikola Jokic", "down")]
    out = [{"player": "Nikola Jokic", "st": "out"}]
    assert e.matchup_alerts_for(data, "DEN", "DET", out, []) == []           # not shown when he's out


def test_slack_message_and_once_per_game(tmp_path, monkeypatch):
    import email_report as _e
    monkeypatch.setattr(_e, 'MATCHUP_ALERTS', True)   # switched off on the site for now; the feature is kept
    import email_report as e, http.server, threading
    got = []

    class Fake(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            got.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200); self.end_headers(); self.wfile.write(b"ok")

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    tip = dt.datetime.now(u.ET) + dt.timedelta(minutes=15)
    data = {"schedule": [{"date": tip.date().isoformat(), "time": tip.strftime("%H:%M"), "away": "MIA", "home": "NYK"}],
            "depth": {"NYK": {"PG": "Jalen Brunson/Miles McBride/"}},
            "injuries": [{"team": "NYK", "player": "Jalen Brunson", "src": "ESPN", "kind": "O", "url": "https://x/#b"}],
            "matchup_alerts": [{"player": "Miles McBride", "opp": "MIA", "dir": "up"}]}
    (tmp_path / "data.json").write_text(json.dumps(data))
    log = tmp_path / "log.json"
    monkeypatch.setenv("SLACK_WEBHOOK_URL", f"http://127.0.0.1:{srv.server_port}/hook")
    for v in ("SMTP_USER", "SMTP_PASSWORD", "EMAIL_TO"):
        monkeypatch.delenv(v, raising=False)
    for _ in range(2):                                   # second run must not post again
        monkeypatch.setattr(sys, "argv", ["x", "--data", str(tmp_path / "data.json"), "--log", str(log)])
        e.main()
    srv.shutdown()
    assert len(got) == 1
    blocks = got[0]["blocks"]
    assert blocks[0]["type"] == "header" and "Miami Heat @ New York Knicks" in blocks[0]["text"]["text"]
    text = json.dumps(blocks)
    assert "Miles McBride" in text and "in for Jalen Brunson" in text and "<https://x/#b|Jalen Brunson>" in text
    assert "usually plays *more* minutes vs Heat" in text and len(blocks) <= 50
    assert list(json.loads(log.read_text())) == [f"slack {tip.date().isoformat()} MIA@NYK"]


NEWS_RSS = """<?xml version="1.0"?><rss><channel>
<item><guid>nba1</guid><title>Zach Edey: More minutes on tap</title><link>https://www.rotowire.com//basketball/player/zach-edey-6263</link>
<description>Edey will play Friday and is expected to see an uptick in minutes, Rob Fischer of FanDuel Sports Network Southeast reports.

        Visit RotoWire.com for more analysis on this update.</description><pubDate>Fri, 09 Oct 2026 3:45:00 PM PDT</pubDate></item>
<item><guid>nba2</guid><title>Kevin Durant: Will sit out Sunday</title><link>https://www.rotowire.com/x</link>
<description>Durant will not play Sunday, Varun Shankar of the Houston Chronicle reports.</description><pubDate>Fri, 09 Oct 2026 8:03:00 AM PDT</pubDate></item>
</channel></rss>"""


def test_news_feed():
    items = u.parse_news(NEWS_RSS)
    assert items[0] == {"id": "nba1", "player": "Zach Edey", "headline": "More minutes on tap",
                        "text": "Edey will play Friday and is expected to see an uptick in minutes, Rob Fischer of FanDuel Sports Network Southeast reports.",
                        "reporter": "Rob Fischer", "outlet": "FanDuel Sports Network Southeast",
                        "url": "https://www.rotowire.com/basketball/player/zach-edey-6263", "at": "2026-10-09T22:45:00+00:00"}
    assert (items[1]["reporter"], items[1]["outlet"]) == ("Varun Shankar", "Houston Chronicle")
    data = {"depth": {"MEM": {"C": "Zach Edey//"}, "HOU": {"SF": "Kevin Durant//"}}}
    now = dt.datetime(2026, 10, 10, 12, tzinfo=dt.timezone.utc)
    old = [{"id": "nba0", "player": "Old News", "at": "2026-10-01T00:00:00+00:00"}]          # > 3 days: dropped
    kept = u.merge_news(old, items + items, data, now)                                          # duplicates collapse
    assert [(i["id"], i["team"]) for i in kept] == [("nba1", "MEM"), ("nba2", "HOU")]
    import email_report as e
    later = dt.datetime(2026, 10, 11, 6, tzinfo=dt.timezone.utc)      # Edey item 31 h old, Durant item 39 h old
    assert [i["id"] for i in e.news_for({"news": kept}, "MEM", later)] == ["nba1"]
    assert e.news_for({"news": kept}, "HOU", later) == []                                      # older than 36 hours


def test_news_sets_status_and_restrictions():
    fri = dt.datetime(2026, 10, 9, 20, tzinfo=dt.timezone.utc)              # posted Friday afternoon ET
    assert u.news_status("Durant will not play in Sunday's game") == "out"
    assert u.news_status("Sarr's status for Saturday's game remains uncertain") == "q"
    assert u.news_status("Irving is scheduled to play Sunday") == "prob"
    assert u.news_status("Bridges participated in Friday's practice") is None
    assert u.news_dates("Durant will not play in Sunday's game", fri) == ("2026-10-11", "2026-10-11")
    assert u.news_dates("Coach said Friday that Sarr's status for Saturday's game is uncertain", fri) == ("2026-10-10", "2026-10-10")
    assert u.news_dates("Brunson is questionable tonight", fri) == ("2026-10-09", "2026-10-10")
    assert u.RESTRICTION.search("will be on a minutes restriction") and u.RESTRICTION.search("limited to about 20 minutes")
    assert not u.RESTRICTION.search("He played 31 minutes") and not u.RESTRICTION.search("an uptick in minutes")

    data = {"injuries": [{"team": "NYK", "player": "Jalen Brunson", "src": "ESPN", "kind": "O", "st": "out"}],
            "news": [{"id": "n1", "team": "NYK", "player": "Jalen Brunson", "headline": "Questionable Friday", "at": fri.isoformat(),
                      "text": "Brunson is questionable for Friday's game and will be on a minutes restriction if he plays, A B of C reports.",
                      "reporter": "A B", "outlet": "C", "url": "https://r/1"}]}
    u.apply_news(data)
    u.apply_news(data)                                                       # running twice doesn't duplicate
    assert len(data["injuries"]) == 2 and len(data["restrictions"]) == 1
    import email_report as e
    inj = e.injuries_for(data, "NYK", "2026-10-09")
    # Nov 18 2026 (user): a player listed OUT anywhere is out, even if a writer says questionable
    assert (inj[0]["st"], inj[0]["differ"]) == ("out", True)
    assert e.injuries_for(data, "NYK", "2026-10-08")[0]["st"] == "out"                 # news not in effect yet
    assert [w["player"] for w in e.restrictions_for(data, ("NYK", "MIA"), "2026-10-09")] == ["Jalen Brunson"]
    assert e.restrictions_for(data, ("NYK",), "2026-10-12") == []


def test_season_minutes_and_weekly():
    import email_report as e
    j = {"athletes": [{"athlete": {"displayName": "Jalen Brunson", "teamShortName": "NY"},
                       "categories": [{"name": "general", "totals": ["74", "35.0", "2.1"]}]}]}
    assert u.parse_season_stats(j) == {"Jalen Brunson": [74, 35.0, "NYK"]}
    assert u.espn_season(dt.date(2026, 10, 9)) == 2027 and u.season_label(2027) == "2026-27"
    # ESPN answers a season that hasn't started with the last finished one: that must count as no data
    real_get = u.get
    class R:
        def __init__(self, year): self.year = year
        def json(self): return {**j, "requestedSeason": {"year": self.year}}
    try:
        u.get = lambda url: R(2026)
        assert u.season_stats(2027) == {} and u.season_stats(2026) == {"Jalen Brunson": [74, 35.0, "NYK"]}
    finally:
        u.get = real_get
    sm = {"season": "2026-27", "last_season": "2025-26", "fetched_at": "2026-11-20T11:00:00+00:00",
          "current": {"Jalen Brunson": [2, 30.0, "NYK"], "Miles McBride": [16, 29.0, "NYK"], "Josh Hart": [8, 33.0, "NYK"],
                      "Mitchell Robinson": [9, 25.0, "NYK"]},
          "last": {"Jalen Brunson": [74, 35.0, "NYK"], "Miles McBride": [70, 20.0, "NYK"], "Josh Hart": [77, 32.0, "NYK"]},
          "prior": {"Mitchell Robinson": [17, 22.0, "NYK"]}}   # an old 2024-25 entry must be ignored
    data = {"season_minutes": sm}
    # Oct 26 2026: this season's average as soon as he has played (was: after 15 games)
    assert e.avg_minutes(data, "Jalen Brunson") == (30.0, "2026-27")       # 2 games this season: this season
    assert e.avg_minutes(data, "Josh Hart") == (33.0, "2026-27")
    assert e.avg_minutes(data, "Miles McBride") == (29.0, "2026-27")
    assert e.avg_minutes(data, "Mitchell Robinson") == (25.0, "2026-27")   # 2024-25 is never used
    assert e.mins_tag(data, "Josh Hart", True) == " (33.0 MPG)"
    no_games = {"season_minutes": {**{k: v for k, v in sm.items() if k != "_idx"}, "current": {}}}
    assert e.mins_tag(no_games, "Josh Hart", True) == " (32.0 MPG, 2025-26)"   # last season says so
    assert e.avg_minutes(no_games, "Mitchell Robinson") is None
    assert e.minutes_change(data, "Mitchell Robinson") is None
    assert e.mins_tag(data, "Nobody") == ""
    assert e.minutes_change(data, "Miles McBride") == (9.0, 29.0, 20.0, "2025-26")
    assert e.minutes_change(data, "Josh Hart") is None and e.minutes_change(data, "Jalen Brunson") is None
    rows = e.weekly_changes(data)
    assert [(r["player"], r["diff"]) for r in rows] == [("Miles McBride", 9.0)]
    title, body, text = e.build_weekly(data, rows)
    assert "1 players" in title and "Miles McBride (NYK): 29.0 vs 20.0 in 2025-26 (+9.0), 16 games" in text


def test_dolly_expected_minutes(monkeypatch):
    import email_report as _e
    monkeypatch.setattr(_e, 'EXPECTED_ENABLED', True)   # Dolly is disconnected; the feature is kept for later
    import email_report as e
    now = dt.datetime(2026, 10, 20, 18, 0, tzinfo=dt.timezone.utc)
    at = "2026-10-20T15:00:00+00:00"
    data = {"season_minutes": {"season": "2026-27", "last_season": "2025-26",
                               "current": {"Cade Cunningham": [3, 36.0, "DET"]},
                               "last": {"Cade Cunningham": [64, 33.9, "DET"], "Jalen Duren": [70, 26.0, "DET"],
                                        "Daniss Jenkins": [40, 27.5, "DET"], "Ausar Thompson": [60, 24.0, "DET"]}},
            "expected_minutes": {"players": [
                {"name": "Cade Cunningham", "team": "DET", "expected": 31.6, "game_date": "2026-10-20", "at": at},   # -2.3: no note
                {"name": "Jalen Duren", "team": "DET", "expected": 20.1, "game_date": "2026-10-20", "at": at},       # -5.9
                {"name": "Daniss Jenkins", "team": "DET", "expected": 30.5, "game_date": "2026-10-20", "at": at},    # +3.0: exactly 3
                {"name": "Ausar Thompson", "team": "DET", "expected": 30.0, "game_date": "2026-10-19", "at": at},    # other day
                {"name": "Jaylen Brown", "team": "BOS", "expected": 40.0, "game_date": "2026-10-20", "at": at}]}}
    data["season_minutes"]["last"].update({"Tolu Smith": [30, 9.1, "DET"], "Isaac Jones": [20, 5.1, "DET"]})
    data["expected_minutes"]["players"] += [
        {"name": "Tolu Smith", "team": "DET", "expected": 0.0, "game_date": "2026-10-20", "at": at},     # under 5 expected
        {"name": "Isaac Jones", "team": "DET", "expected": 11.0, "game_date": "2026-10-20", "at": at}]   # +5.9 but not rotation
    data["expected_minutes"]["players"][2]["expected"] = 32.5   # Jenkins +5.0 (exactly 5); Cade -2.3 stays untagged
    got = e.expected_minutes_for(data, "DET", "2026-10-20", now=now)
    assert [(n, x, a, d) for n, x, a, d, _ in got] == [("Jalen Duren", 20.1, 26.0, -5.9), ("Daniss Jenkins", 32.5, 27.5, 5.0)]
    assert e.expected_minutes_for(data, "DET", "2026-10-20", now=now, skip={e.norm_name("Jalen Duren")})[0][0] == "Daniss Jenkins"
    # shown next to the name: green with +, red with a minus sign
    tags = {e.norm_name(n): (x, d) for n, x, a, d, _ in got}
    assert "#1e8449" in e.exp_html(tags, "Daniss Jenkins") and "Exp 32.5 (+5.0)" in e.exp_html(tags, "Daniss Jenkins")
    assert "#c0392b" in e.exp_html(tags, "Jalen Duren") and "Exp 20.1 (−5.9)" in e.exp_html(tags, "Jalen Duren")
    assert e.exp_html(tags, "Cade Cunningham") == "" and e.exp_text(tags, "Jalen Duren") == " 📉 Expected 20.1 (-5.9)"
    assert e.expected_minutes_for(data, "DET", "2026-10-20", now=now + dt.timedelta(hours=40)) == []   # stale


def test_deep_bench_only_when_expected_up(monkeypatch):
    import email_report as _e
    monkeypatch.setattr(_e, 'EXPECTED_ENABLED', True)   # Dolly is disconnected; the feature is kept for later
    import email_report as e
    now = dt.datetime(2026, 10, 20, 18, 0, tzinfo=dt.timezone.utc)
    at = "2026-10-20T15:00:00+00:00"
    data = {"season_minutes": {"season": "2026-27", "last_season": "2025-26", "current": {},
                               "last": {"Paul Reed": [60, 13.9, "DET"], "Tolu Smith": [30, 9.1, "DET"], "Chaz Lanier": [20, 7.7, "DET"]}},
            "expected_minutes": {"players": [
                {"name": "Paul Reed", "team": "DET", "expected": 14.5, "game_date": "2026-10-20", "at": at},     # +0.6: any increase counts
                {"name": "Tolu Smith", "team": "DET", "expected": 0.0, "game_date": "2026-10-20", "at": at},     # down: hidden
                {"name": "Ugonna Onyenso", "team": "DET", "expected": 6.0, "game_date": "2026-10-20", "at": at}]}}   # no average, 5+
    deep = [("C", "Tolu Smith", ""), ("C", "Paul Reed", ""), ("SG", "Chaz Lanier", ""), ("C", "Ugonna Onyenso", "")]
    assert e.deep_bench_up(data, "DET", "2026-10-20", deep, now=now) == [("Paul Reed", 14.5, 0.6), ("Ugonna Onyenso", 6.0, None)]
    assert e.deep_bench_up(data, "DET", "2026-10-20", deep, skip={e.norm_name("Paul Reed")}, now=now) == [("Ugonna Onyenso", 6.0, None)]


def test_news_only_injuries_suspensions_restrictions():
    import email_report as e
    keep = ["Bona (foot) is questionable for Tuesday's meeting in New York.",
            "Murray (toe) said Monday he'll be fine to play in Wednesday's season opener.",
            "Smith was suspended three games for leaving the bench.",
            "Head coach Ime Udoka said Sunday that VanVleet won't face any minutes restrictions."]
    drop = ["The 76ers exercised the third-year team option on Edgecombe's contract.",
            "Miller agreed to a five-year, $209 million rookie-scale contract extension with Charlotte.",
            "Queta will come off the bench for Tuesday's season opener against Detroit.",
            "Head coach Steve Kerr confirmed Monday that Lendeborg will start Wednesday's opener."]
    assert all(e.news_relevant({"headline": "", "text": t}) for t in keep)
    assert not any(e.news_relevant({"headline": "", "text": t}) for t in drop)


def test_trader_schedule_parsed_and_dms_follow_mode(monkeypatch):
    import email_report as e, slack_assign as sa
    text = open(os.path.join(os.path.dirname(__file__), "fixtures", "schedule_1020.txt")).read()
    assert sa.is_schedule(text, dt.date(2026, 10, 20)) and not sa.is_schedule(text, dt.date(2026, 10, 21))
    s = sa.parse_schedule(text)
    assert set(s) == {("BOS", "DET"), ("PHI", "NYK"), ("OKC", "SAS")}          # NHL / NCAAF lines ignored
    assert s[("PHI", "NYK")] == [{"user": "U09BNHCQD5Z", "name": "Evan Finger", "role": "Cores"},
                                 {"user": "U0ACFA2QDFF", "name": "Amol Singh", "role": "Props"}]
    assert s[("BOS", "DET")] == [{"user": "U07P8A9C5N0", "name": "Ben Fortney", "role": ""}]
    assert sa.team_code("LA Clippers") == "LAC" and sa.team_code("Portland Trail Blazers") == "POR"

    game = {"date": "2026-10-20", "time": "19:00", "away": "PHI", "home": "NYK", "venue": ""}
    sentto = []
    monkeypatch.setattr(sa, "fetch_schedule", lambda token, date: text)
    monkeypatch.setattr(sa, "user_name", lambda token, user: "Name " + user)
    monkeypatch.setattr(sa, "dm", lambda token, user, title, blocks: sentto.append((user, blocks)))
    monkeypatch.setattr(sa, "post_channel", lambda token, ch, title, blocks: sentto.append((ch, blocks)))
    monkeypatch.setattr(sa, "group_dm", lambda token, users, title, blocks: sentto.append((",".join(users), blocks)))
    monkeypatch.setattr(e, "build_slack", lambda data, g, date, test=False: ("t", []))
    monkeypatch.setattr(e, "all_games", lambda data: [game])
    monkeypatch.setattr(sa, "ALWAYS_INCLUDE", [])
    lineups = lambda c: {"lineups": {t: {"date": "2026-10-20", "confirmed": c} for t in ("PHI", "NYK")}}
    early, late = dt.datetime(2026, 10, 20, 18, 20, tzinfo=e.ET), dt.datetime(2026, 10, 20, 18, 56, tzinfo=e.ET)

    def run(mode, data, now):
        monkeypatch.setenv("SLACK_DM_MODE", mode); sentto.clear(); log = {}
        e.dm_traders(data, "xoxb", now, 25, log, "now")
        return [u for u, _ in sentto], log

    # 40 min out, lineups not confirmed yet: wait
    assert run("on", lineups(False), early) == ([], {})
    # lineups confirmed: one group DM with the Cores and Props traders (Evan, Amol), just the report
    users, log = run("on", lineups(True), early)
    assert users == ["U09BNHCQD5Z,U0ACFA2QDFF"] and "dm 2026-10-20 PHI@NYK" in log and sentto[0][1] == []
    # never confirmed: sent anyway 5 min before tip
    assert run("on", lineups(False), late)[0] == ["U09BNHCQD5Z,U0ACFA2QDFF"]
    # extra people for a date (the owner on Oct 26 2026) join the group
    monkeypatch.setattr(sa, "ALSO_INCLUDE", {"2026-10-20": ["U0B5EP4PV3M"]})
    assert run("on", lineups(True), early)[0] == ["U09BNHCQD5Z,U0ACFA2QDFF,U0B5EP4PV3M"]
    monkeypatch.setattr(sa, "ALSO_INCLUDE", {})
    monkeypatch.setattr(sa, "ALWAYS_INCLUDE", [])
    # off: nothing sent, nothing logged; test: owner only, says who and why
    assert run("off", lineups(True), early) == ([], {})
    assert run("test", lineups(True), early)[0] == ["U0B5EP4PV3M"]
    assert "Would go to a group DM with: Evan Finger (Cores), Amol Singh (Props) (lineups confirmed)" in sentto[0][1][0]["elements"][0]["text"]
    monkeypatch.setenv("SLACK_TEST_CHANNEL", "C0TEST")
    assert run("test", lineups(True), early)[0] == ["C0TEST"]
    monkeypatch.delenv("SLACK_TEST_CHANNEL")
    # already sent: not again
    monkeypatch.setenv("SLACK_DM_MODE", "on"); sentto.clear()
    e.dm_traders(lineups(True), "xoxb", early, 25, {"dm 2026-10-20 PHI@NYK": "x"}, "now")
    assert sentto == []


def test_newest_dolly_minutes_used(tmp_path, monkeypatch):
    import email_report as _e
    monkeypatch.setattr(_e, 'EXPECTED_ENABLED', True)   # Dolly is disconnected; the feature is kept for later
    import email_report as e
    p = tmp_path / "expected_minutes.json"
    p.write_text(json.dumps({"updated_at": "2026-10-21T21:00:00Z", "players": [{"name": "A B", "teamName": "Boston Celtics", "expected": 30}]}))
    data = {"expected_minutes": {"updated_at": "2026-10-21T20:00:00Z", "players": []}}
    e.fresh_expected_minutes(data, str(p))
    assert data["expected_minutes"]["players"][0]["team"] == "BOS"
    old = {"expected_minutes": {"updated_at": "2026-10-21T22:00:00Z", "players": []}}
    e.fresh_expected_minutes(old, str(p))
    assert old["expected_minutes"]["players"] == []


def test_back_to_back_warning():
    import email_report as e
    data = {"schedule": [
        {"date": "2026-10-25", "time": "19:00", "away": "BKN", "home": "IND", "venue": ""},
        {"date": "2026-10-26", "time": "19:00", "away": "IND", "home": "MIL", "venue": ""},
        {"date": "2026-10-27", "time": "19:30", "away": "MIA", "home": "MIL", "venue": ""}]}
    g = data["schedule"][1]
    b = e.b2b_for(data, g)
    assert [(t, w) for t, w, _ in b] == [("IND", "2nd"), ("MIL", "1st")]
    assert e.b2b_text(*b[0]) == "2nd game of a back-to-back"          # no opponent (user, Nov 4 2026)
    assert e.b2b_text(*b[1]) == "1st game of a back-to-back"                 # no opponent or time (user, Nov 15 2026)
    assert e.b2b_for(data, data["schedule"][0]) == [("IND", "1st", g)]
    _, blocks = e.build_slack(data, g, g["date"])
    assert "BACK-TO-BACK: Indiana Pacers" in json.dumps(blocks) and "BACK-TO-BACK: Milwaukee Bucks" in json.dumps(blocks)


def test_dolly_minutes_left_out_while_disconnected():
    import email_report as e
    data = {"expected_minutes": {"players": [{"name": "A B", "team": "BOS", "expected": 40, "at": "2099-01-01T00:00:00+00:00"}]}}
    assert e.EXPECTED_ENABLED is False and e.expected_raw(data, "BOS", "2026-10-26") == []


def test_presserwire_official_report_and_notes():
    import update_data as u, email_report as e
    fx = lambda n: open(os.path.join(os.path.dirname(__file__), "fixtures", n)).read()
    recs, notes = u.parse_pw_injury_report(fx("presserwire_injury_report.html"), "2026-10-26T22:00:00+00:00")
    by = {r["player"]: r for r in recs}
    assert by["Henri Veesaar"]["kind"] == "O" and by["Henri Veesaar"]["team"] == "ATL" and by["Henri Veesaar"]["src"] == "NBA report"
    assert by["Jock Landale"]["st"] == "avail" and by["Coby White"]["kind"] == "O"
    assert by["Devin Carter"]["from"] == by["Devin Carter"]["through"] == "2026-10-26" and by["Devin Carter"]["override"]
    assert notes and notes[0]["players"] == ["Jock Landale"] and notes[0]["url"].startswith("https://x.com/")
    av = u.parse_pw_availability(fx("presserwire_availability.html"))
    assert av[0]["team"] == "NOP" and "Yves Missi" in av[0]["players"] and av[0]["at"].startswith("2026-10-26T21:33")
    # official status wins over the sites; "per NBA report" only when it decided it
    data = {"injuries": [u.rec("ATL", "Jock Landale", "CBS", "G", st="q"), by["Jock Landale"], u.rec("ATL", "Henri Veesaar", "CBS", "O"),
                         by["Henri Veesaar"]],
            "presserwire": {"notes": av}}
    inj = {i["player"]: i for i in e.injuries_for(data, "ATL", "2026-10-26")}
    assert inj["Jock Landale"]["st"] == "avail" and inj["Jock Landale"]["beat"] == "NBA report"
    assert inj["Henri Veesaar"]["st"] == "out" and inj["Henri Veesaar"]["beat"] == ""
    now = dt.datetime(2026, 10, 26, 23, 0, tzinfo=dt.timezone.utc)
    # back on (Nov 4 2026), boiled down to minutes / shots / sitting facts; the Missi rehab quote has none
    assert e.pressers_for(data, "NOP", now) == []
    c = lambda text, players: e.condense_quote({"text": text, "players": players})
    assert c("Coby White knew his minutes number before tip-off in his first game back. \"Probably played a little more "
             "than I was supposed to,\" White said. He played a little under 16 minutes.", ["Coby White"]) == \
        "Coby White: on a minutes limit; played under 16 minutes"
    assert c("Not a minutes restriction, Micah Nori stresses, but Portland's coach wants Damian Lillard and Ja Morant "
             "around 30-32 minutes.", ["Damian Lillard"]) == "Damian Lillard: no minutes restriction; around 30-32 minutes"
    assert c("Joel Embiid sat the last 15 or 16 minutes of the game. Nick Nurse said the team is managing his foot.",
             ["Joel Embiid"]) == "Joel Embiid: sat the last 15 or 16 minutes; minutes being managed"
    assert c("Dejounte Murray missed Monday's win to take care of his son.", ["Dejounte Murray"]) == ""


def test_one_news_item_per_player_and_name_spellings_merge():
    import email_report as e, update_data as u
    assert u.norm_name("Nae Qwan Tomlin") == u.norm_name("Nae'Qwan Tomlin")
    data = {"news": [
        {"team": "MIN", "player": "Anthony Edwards", "headline": "On minutes restriction", "text": "Edwards (knee) will be on a minutes restriction.", "at": "2026-10-26T17:00:00+00:00"},
        {"team": "MIN", "player": "Anthony Edwards", "headline": "No restriction", "text": "Edwards (knee) won't face a minutes limit.", "at": "2026-10-26T21:45:00+00:00"},
        {"team": "MIN", "player": "Rudy Gobert", "headline": "Listed as questionable", "text": "Gobert (back) is questionable.", "at": "2026-10-26T21:00:00+00:00"}],
        "injuries": [u.rec("CLE", "Nae Qwan Tomlin", "Covers", "O"), u.rec("CLE", "Nae'Qwan Tomlin", "CBS", "O")]}
    now = dt.datetime(2026, 10, 26, 22, 0, tzinfo=dt.timezone.utc)
    assert [i["headline"] for i in e.news_for(data, "MIN", now)] == ["No restriction"]   # newest only; status-only news left out
    assert len(e.injuries_for(data, "CLE", "2026-10-26")) == 1


def test_official_report_filters_stale_sites_and_box_scores_hidden():
    import email_report as e, update_data as u
    nba = u.rec("DAL", "Caleb Martin", "NBA report", "O", through="2026-10-26")
    nba.update({"from": "2026-10-26", "override": True, "at": "2026-10-26T22:00:00+00:00"})
    data = {"injuries": [nba, u.rec("DAL", "Caleb Martin", "CBS", "O"), u.rec("DAL", "Kyrie Irving", "Covers", "O")]}
    assert [i["player"] for i in e.injuries_for(data, "DAL", "2026-10-26")] == ["Caleb Martin"]
    assert len(e.injuries_for(data, "DAL", "2026-10-27")) == 2          # no official report for that day yet
    box = {"headline": "Scores 19", "text": "Davis supplied 19 points (8-21 FG, 0-1 3Pt), six rebounds and four assists in 31 minutes."}
    hurt = {"headline": "Exits early", "text": "Davis (ankle) had 19 points (8-21 FG) in 21 minutes before leaving."}
    assert not e.news_relevant(box) and e.news_relevant(hurt)


def test_available_status_does_not_break_email():
    import email_report as e, update_data as u
    r = u.rec("MIA", "Pelle Larsson", "NBA report", "G", st="avail", through="2026-10-26")
    r.update({"from": "2026-10-26", "override": True, "at": "x"})
    g = {"date": "2026-10-26", "time": "19:30", "away": "DAL", "home": "MIA", "venue": ""}
    data = {"injuries": [r], "schedule": [g]}
    assert "Available" in e.build(data, [g], "2026-10-26")[1]


def test_unattended_catch_up_watchdog_and_alerts(monkeypatch):
    import email_report as e, slack_assign as sa
    text = open(os.path.join(os.path.dirname(__file__), "fixtures", "schedule_1020.txt")).read()
    game = {"date": "2026-10-20", "time": "19:00", "away": "PHI", "home": "NYK", "venue": ""}
    sends, mails = [], []
    monkeypatch.setattr(sa, "fetch_schedule", lambda token, date: text)
    monkeypatch.setattr(sa, "group_dm", lambda token, users, title, blocks: sends.append(users))
    monkeypatch.setattr(sa, "ALSO_INCLUDE", {})
    monkeypatch.setattr(sa, "ALWAYS_INCLUDE", [])
    monkeypatch.setattr(e, "build_slack", lambda data, g, date, test=False: ("t", []))
    monkeypatch.setattr(e, "all_games", lambda data: [game])
    monkeypatch.setattr(e, "send_email", lambda subject, h, t: mails.append(subject) or True)
    monkeypatch.setenv("SLACK_DM_MODE", "on")
    at = lambda h, m: dt.datetime(2026, 10, 20, h, m, tzinfo=e.ET)
    log = {}
    e.dm_traders({}, "x", at(18, 32), 25, log, "s")        # 28 min before tip, not confirmed: wait
    assert sends == []
    e.dm_traders({}, "x", at(18, 55), 25, log, "s")        # 5 min before tip: the fallback sends
    assert len(sends) == 1 and "dm 2026-10-20 PHI@NYK" in log
    sends.clear(); log = {}
    e.dm_traders({}, "x", at(19, 1), 25, log, "s")         # never after tip (user's rule): nothing sent, owner alerted
    assert sends == [] and len(mails) == 1
    mails.clear(); log = {}
    assert e.next_fallback({}, at(18, 48), {}) == at(18, 55)   # a run at 18:48 waits for the 18:55 mark
    assert e.next_fallback({}, at(18, 56), {}) is None
    monkeypatch.setattr(sa, "fetch_schedule", lambda token, date: None)   # schedule never posted
    e.dm_traders({}, "x", at(19, 0), 25, log, "s")
    e.dm_traders({}, "x", at(19, 5), 25, log, "s")
    assert sends == [] and len(mails) == 1 and "No Slack group DM for PHI @ NYK" in mails[0]   # alerted once
    mails.clear(); sent = {}
    e.alert(sent, "alert run 2026-10-20T19", "A run had a problem", "x"); e.alert(sent, "alert run 2026-10-20T19", "A run had a problem", "x")
    assert len(mails) == 1


def test_gate_only_runs_before_games():
    import importlib.util
    spec = importlib.util.spec_from_file_location("gate", os.path.join(os.path.dirname(__file__), "..", "pipeline", "gate.py"))
    gate = importlib.util.module_from_spec(spec); spec.loader.exec_module(gate)
    data = {"schedule": [{"date": "2026-10-26", "time": "19:00", "away": "WAS", "home": "CHA"}]}
    utc = lambda h, m: dt.datetime(2026, 10, 26, h, m, tzinfo=dt.timezone.utc)     # 19:00 ET = 23:00 UTC
    assert gate.go(data, utc(22, 30)) and gate.go(data, utc(22, 59))               # within 45 min of tip, not sent
    assert not gate.go(data, utc(21, 30))                                          # 90 min out: not yet
    assert not gate.go(data, utc(22, 30), {"dm 2026-10-26 WAS@CHA": "x"})         # already sent
    assert not gate.go(data, utc(23, 1))                                           # tipped
    assert "*/5" not in open(os.path.join(os.path.dirname(__file__), "..", ".github", "workflows", "update-data.yml")).read()


def test_watching_run_sleeps_until_the_next_game():
    import email_report as e
    g1 = {"date": "2026-10-27", "time": "19:30", "away": "BKN", "home": "BOS", "venue": ""}
    g2 = {"date": "2026-10-27", "time": "22:00", "away": "POR", "home": "LAL", "venue": ""}
    data = {"schedule": [g1, g2]}
    at = lambda h, m: dt.datetime(2026, 10, 27, h, m, tzinfo=e.ET)
    assert e.next_wait(data, at(18, 40), {}) == 20 * 60          # sleep until 30 min before 7:30 (7:00)
    assert e.next_wait(data, at(14, 0), {}) == 1800              # far away: 30 minutes at a time
    assert e.next_wait(data, at(19, 5), {}) == 180               # within 30 min of tip: every 3 minutes
    assert e.next_wait(data, at(19, 0), {"dm 2026-10-27 BKN@BOS": "x"}) == 1800   # sent: wait for the 10 PM game
    assert e.next_wait(data, at(23, 0), {}) == -1                # everything tipped: stop


def test_pending_games_keep_the_run_watching():
    import email_report as e
    g = {"date": "2026-10-26", "time": "21:00", "away": "MEM", "home": "UTA", "venue": ""}
    data = {"schedule": [g]}
    at = lambda h, m: dt.datetime(2026, 10, 26, h, m, tzinfo=e.ET)
    assert e.pending_games(data, at(20, 7), {}, 60) == [g]          # 53 min out, not sent: keep watching
    assert e.pending_games(data, at(19, 50), {}, 60) == []          # more than an hour out
    assert e.pending_games(data, at(20, 7), {"dm 2026-10-26 MEM@UTA": "x"}, 60) == []
    assert e.pending_games(data, at(21, 1), {}, 60) == []           # tipped: stop


def test_lone_trader_gets_the_owner_added(monkeypatch):
    import email_report as e, slack_assign as sa
    text = "*10/27 IP Trader Schedule (Times EST)*\n_*NBA*_ :nba:\n8:00 PM - Sacramento Kings @ San Antonio Spurs - <@U08EZ944MHB|Colton Pettit>\n"
    game = {"date": "2026-10-27", "time": "20:00", "away": "SAC", "home": "SAS", "venue": ""}
    sends = []
    monkeypatch.setattr(sa, "fetch_schedule", lambda token, date: text)
    monkeypatch.setattr(sa, "group_dm", lambda token, users, title, blocks: sends.append(users))
    monkeypatch.setattr(sa, "ALSO_INCLUDE", {})
    monkeypatch.setattr(sa, "ALWAYS_INCLUDE", [])
    monkeypatch.setattr(e, "build_slack", lambda data, g, date, test=False: ("t", []))
    monkeypatch.setattr(e, "all_games", lambda data: [game])
    monkeypatch.setenv("SLACK_DM_MODE", "on")
    e.dm_traders({}, "x", dt.datetime(2026, 10, 27, 19, 55, tzinfo=e.ET), 25, {}, "s")
    assert sends == [["U08EZ944MHB", sa.OWNER]]


def test_timer_starts_30_minutes_before_each_game():
    import importlib.util
    spec = importlib.util.spec_from_file_location("gate", os.path.join(os.path.dirname(__file__), "..", "pipeline", "gate.py"))
    gate = importlib.util.module_from_spec(spec); spec.loader.exec_module(gate)
    data = {"schedule": [{"date": "2026-10-27", "time": "19:30", "away": "BKN", "home": "BOS"},
                         {"date": "2026-10-27", "time": "22:00", "away": "POR", "home": "LAL"}]}
    et = gate.ZoneInfo("America/New_York")
    at = lambda h, m: dt.datetime(2026, 10, 27, h, m, tzinfo=et)
    assert gate.next_start(data, at(8, 0)) == (11 * 3600, at(19, 30))          # 8 AM: start at 7:00 PM
    assert gate.next_start(data, at(19, 5)) == (0, at(19, 30))                 # already inside 30 min: now
    assert gate.next_start(data, at(19, 5), after=at(19, 30)) == (2 * 3600 + 25 * 60, at(22, 0))   # then 9:30 PM
    # after the last game it waits for the next day's first game instead of stopping (Nov 15 2026)
    nxt = {"schedule": data["schedule"] + [{"date": "2026-10-28", "time": "13:00", "away": "IND", "home": "PHI"}]}
    assert gate.next_start(nxt, at(23, 30)) == (13 * 3600, dt.datetime(2026, 10, 28, 13, 0, tzinfo=et))
    assert gate.next_start(data, at(8, 0), {"dm 2026-10-27 BKN@BOS": "x"})[1] == at(22, 0)
    assert gate.next_start(data, at(23, 0)) == (-1, None)


def test_sportsline_projected_minutes_tags():
    import update_data as u, email_report as e
    rows = u.parse_sportsline(open(os.path.join(os.path.dirname(__file__), "fixtures", "sportsline_projections.html")).read())
    assert rows[0] == {"player": "Luka Doncic", "team": "LAL", "game": "POR@LAL", "min": 36.0} and len(rows) == 5
    data = {"sportsline": {"date": "2026-10-27", "players": [
                {"player": "Luka Doncic", "team": "LAL", "min": 36.0}, {"player": "Austin Reaves", "team": "LAL", "min": 30.0},
                {"player": "Jake LaRavia", "team": "LAL", "min": 31.0}]},
            "season_minutes": {"season": "2026-27", "last_season": "2025-26",
                               "current": {"Luka Doncic": [3, 35.0, "LAL"], "Austin Reaves": [3, 35.0, "LAL"], "Jake LaRavia": [3, 25.0, "LAL"]},
                               "last": {}}}
    tags = e.sportsline_tags(data, "LAL", "2026-10-27")
    assert set(tags) == {e.norm_name("Austin Reaves"), e.norm_name("Jake LaRavia")}       # Luka +1: no tag
    assert e.sl_text(tags, "Jake LaRavia") == " 📈 _Expected 31 min (+6.0)_"
    assert e.sl_text(tags, "Austin Reaves") == " 📉 _Expected 30 min (-5.0)_"           # exactly 5 counts
    assert e.sportsline_tags(data, "LAL", "2026-10-28") == {}                             # other day: nothing


def test_failed_group_dm_is_not_marked_sent(monkeypatch):
    import email_report as e, slack_assign as sa
    text = "*10/27 IP Trader Schedule (Times EST)*\n_*NBA*_ :nba:\n8:00 PM - Sacramento Kings @ San Antonio Spurs - <@U08EZ944MHB|Colton Pettit>\n"
    game = {"date": "2026-10-27", "time": "20:00", "away": "SAC", "home": "SAS", "venue": ""}
    tries = []
    def boom(token, users, title, blocks):
        tries.append(users)
        if len(tries) == 1:
            raise RuntimeError("Slack chat.postMessage: ratelimited")
    monkeypatch.setattr(sa, "fetch_schedule", lambda token, date: text)
    monkeypatch.setattr(sa, "group_dm", boom)
    monkeypatch.setattr(sa, "ALSO_INCLUDE", {})
    monkeypatch.setattr(sa, "ALWAYS_INCLUDE", [])
    monkeypatch.setattr(e, "build_slack", lambda data, g, date, test=False: ("t", []))
    monkeypatch.setattr(e, "all_games", lambda data: [game])
    monkeypatch.setenv("SLACK_DM_MODE", "on")
    log = {}
    e.dm_traders({}, "x", dt.datetime(2026, 10, 27, 19, 55, tzinfo=e.ET), 25, log, "s")
    assert "dm 2026-10-27 SAC@SAS" not in log                      # failed: not marked, so it is tried again
    e.dm_traders({}, "x", dt.datetime(2026, 10, 27, 19, 57, tzinfo=e.ET), 25, log, "s")
    assert len(tries) == 2 and log["dm 2026-10-27 SAC@SAS"][:2] == "20"          # logged with the real send time


def test_accented_names_match_plain_ones():
    import update_data as u
    assert u.norm_name("Nikola Jokić") == u.norm_name("Nikola Jokic") == "nikolajokic"
    assert u.norm_name("Luka Dončić") == "lukadoncic" and u.norm_name("Đorđe X") == "dordex"


def test_early_season_mpg_has_no_games_played():
    import email_report as e
    data = {"season_minutes": {"season": "2026-27", "last_season": "2025-26",
                               "current": {"Joan Beringer": [3, 13.7, "MIN"], "Anthony Edwards": [6, 35.0, "MIN"]},
                               "last": {"Rookie Guy": [40, 7.9, "MIN"]}}}
    assert e.mins_tag(data, "Joan Beringer", True) == " (13.7 MPG)"        # no games-played count (user, Oct 27 2026)
    assert e.mins_tag(data, "Anthony Edwards", True) == " (35.0 MPG)"
    assert e.mins_tag(data, "Rookie Guy", True) == " (7.9 MPG, 2025-26)"


def test_owner_is_in_every_group(monkeypatch):
    import email_report as e, slack_assign as sa
    text = ("*10/27 IP Trader Schedule (Times EST)*\n_*NBA*_ :nba:\n11:00 PM - Portland Trail Blazers @ Los Angeles Lakers - "
            "<@U09T3QTC6SK|Nick Battista> Cores / <@U09BNHCQD5Z|Evan Finger> Props\n")
    game = {"date": "2026-10-27", "time": "23:00", "away": "POR", "home": "LAL", "venue": ""}
    sends = []
    monkeypatch.setattr(sa, "fetch_schedule", lambda token, date: text)
    monkeypatch.setattr(sa, "group_dm", lambda token, users, title, blocks: sends.append(users))
    monkeypatch.setattr(sa, "ALSO_INCLUDE", {})
    monkeypatch.setattr(e, "build_slack", lambda data, g, date, test=False: ("t", []))
    monkeypatch.setattr(e, "all_games", lambda data: [game])
    monkeypatch.setenv("SLACK_DM_MODE", "on")
    e.dm_traders({}, "x", dt.datetime(2026, 10, 27, 22, 55, tzinfo=e.ET), 25, {}, "s")
    assert sends == [["U09T3QTC6SK", "U09BNHCQD5Z", sa.OWNER]]


def test_live_line_and_blowout_warning(monkeypatch):
    import update_data as u, email_report as e
    sb = {"events": [{"competitions": [{"status": {"type": {"state": "pre"}},
           "competitors": [{"homeAway": "home", "team": {"displayName": "Boston Celtics", "abbreviation": "BOS"}},
                           {"homeAway": "away", "team": {"displayName": "Milwaukee Bucks", "abbreviation": "MIL"}}],
           "odds": [{"provider": {"name": "DraftKings"}, "details": "BOS -11.5", "spread": -11.5}]}]},
                      {"competitions": [{"status": {"type": {"state": "pre"}},
           "competitors": [{"homeAway": "home", "team": {"displayName": "Washington Wizards", "abbreviation": "WSH"}},
                           {"homeAway": "away", "team": {"displayName": "Atlanta Hawks", "abbreviation": "ATL"}}],
           "odds": [{"provider": {"name": "DraftKings"}, "details": "ATL -2.5", "spread": 2.5}]}]}]}
    games = u.parse_lines(sb)
    assert games["MIL@BOS"]["fav"] == "BOS" and games["MIL@BOS"]["spread"] == 11.5
    assert games["ATL@WAS"]["fav"] == "ATL" and games["ATL@WAS"]["spread"] == 2.5
    monkeypatch.setattr(e, "_blowout", {"by_spread": {"2.5": 0.05, "11.5": 0.45}})
    data = {"lines": {"date": "2026-11-04", "games": games}}
    g = {"date": "2026-11-04", "time": "19:30", "away": "MIL", "home": "BOS"}
    assert e.blowout_for(data, g)[4] == 0.45                                         # big favorite: warning
    assert e.blowout_for(data, {**g, "away": "ATL", "home": "WAS"}) is None          # small spread: nothing
    assert e.blowout_for(data, {**g, "date": "2026-11-05"}) is None                  # line from another day: nothing


def test_expected_minutes_history(tmp_path):
    import update_data as u
    path = str(tmp_path / "eh.csv")
    data = {"schedule": [{"date": "2026-11-04", "time": "19:30", "away": "CHI", "home": "NYK"}],
            "sportsline": {"date": "2026-11-04", "read_at": "2026-11-04T22:00:00+00:00",
                           "players": [{"player": "Jose Alvarado", "team": "NYK", "min": 19.0},
                                       {"player": "Somebody Else", "team": "BOS", "min": 30.0}]}}
    before = dt.datetime(2026, 11, 4, 22, 0, tzinfo=dt.timezone.utc)
    assert u.save_expected_history(data, before, path) == 1                     # only teams playing, before tip
    data["sportsline"]["players"][0]["min"] = 21.0
    u.mark_expected_sent(data, data["schedule"][0], "2026-11-04T23:20:00+00:00", path)
    after = dt.datetime(2026, 11, 5, 1, 0, tzinfo=dt.timezone.utc)       # 7:30 PM ET = 00:30 UTC (winter time)
    assert u.save_expected_history(data, after, path) == 0                      # tipped: left alone
    r = u.read_expected_history(path)[("2026-11-04", "NYK", "Jose Alvarado")]
    assert (r["expected"], r["at_send"], r["game"]) == ("19", "21", "CHI@NYK")
    # a player SportsLine stops listing before tip is marked dropped
    data["sportsline"].update({"read_at": "2026-11-04T23:00:00+00:00", "players": [{"player": "Mikal Bridges", "team": "NYK", "min": 30.0}]})
    u.save_expected_history(data, before, path)
    h = u.read_expected_history(path)
    assert h[("2026-11-04", "NYK", "Jose Alvarado")]["dropped_at"] == "2026-11-04T23:00:00+00:00"
    assert h[("2026-11-04", "NYK", "Mikal Bridges")]["dropped_at"] == ""


def test_stale_sportsline_hides_expected(monkeypatch):
    import email_report as e
    monkeypatch.setattr(e, "injuries_for", lambda data, team, date: [{"player": "Kelly Oubre", "st": "out"}] if data.get("hurt") else [])
    data = {"sportsline": {"date": "2026-11-02", "players": [{"player": "Jalen Slawson", "team": "IND", "min": 5.0},
                                                              {"player": "Kelly Oubre", "team": "IND", "min": 30.0}]},
            "lineups": {"IND": {"date": "2026-11-02", "starters": [{"name": "Kelly Oubre"}, {"name": "Jalen Slawson"}]}}}
    assert not e.sportsline_stale(data, "IND", "2026-11-02")
    data["lineups"]["IND"]["starters"].append({"name": "Braden Smith"})            # starter SportsLine doesn't list
    assert e.sportsline_stale(data, "IND", "2026-11-02")
    data["lineups"]["IND"]["starters"].pop()
    data["hurt"] = True                                                              # listed player is out, given 30
    assert e.sportsline_stale(data, "IND", "2026-11-02")


def test_expected_minutes_mix(monkeypatch):
    import update_data as u
    fx = lambda n: open(os.path.join(os.path.dirname(__file__), "fixtures", n), errors="ignore").read()
    rw = u.parse_rotowire_minutes(fx("rotowire_projected_minutes.html"))
    assert rw and len({p["team"] for p in rw}) == 1 and all(p["min"] > 0 for p in rw)      # away team only, no Out
    fp = u.parse_fantasypros(fx("fantasypros_daily.html"))
    assert len(fp) == 10 and fp[0]["player"] == "Shai Gilgeous-Alexander" and fp[0]["team"] == "OKC"
    monkeypatch.setattr(u, "today_et", lambda: dt.date(2026, 11, 4))
    data = {"fantasypros": {"date": "2026-11-04", "players": [{"player": "Tyrese Maxey", "team": "PHI", "min": 36.0}]},
            "rotowire_minutes": {"date": "2026-11-04", "players": [{"player": "Tyrese Maxey", "team": "PHI", "min": 35.0},
                                                                    {"player": "Kelly Oubre", "team": "PHI", "min": 28.0}]},
            "sportsline": {"date": "2026-11-04", "players": [{"player": "Kelly Oubre", "team": "PHI", "min": 30.0},
                                                              {"player": "Cade Cunningham", "team": "DET", "min": 34.0}]}}
    mix = {p["player"]: (p["min"], p["src"]) for p in u.mix_expected(data)["players"]}
    assert mix == {"Tyrese Maxey": (36.0, "FantasyPros"), "Kelly Oubre": (28.0, "RotoWire"), "Cade Cunningham": (34.0, "SportsLine")}


def test_basketball_monster_lineups_fill_in_when_rotowire_has_not_confirmed():
    import update_data as u
    bm = u.parse_bm_lineups(open(os.path.join(os.path.dirname(__file__), "fixtures", "bm_lineups.html"), errors="ignore").read())
    assert bm["HOU"]["verified"] is False and len(bm["HOU"]["starters"]) == 5
    verified = [t for t, v in bm.items() if v["verified"]]
    assert len(verified) == 2
    t = verified[0]
    data = {"lineups": {t: {"date": "2026-11-15", "confirmed": False, "starters": [{"pos": "PG", "name": "Someone Else"}]},
                        "HOU": {"date": "2026-11-15", "confirmed": False, "starters": []}}, "depth": {}}
    assert u.merge_bm_lineups(data, bm, dt.date(2026, 11, 15)) == verified
    assert data["lineups"][t]["confirmed"] and data["lineups"][t]["source"] == "Basketball Monster"
    assert data["lineups"]["HOU"]["confirmed"] is False                   # projected only: left alone


def test_schedule_reads_bolded_hybrid_games():
    """Nov 16 2026: hybrid-feed games are bolded with an emoji in front and were skipped (no group DM)."""
    import slack_assign as sa
    t = ("*_NBA_* :nba:\n"
         ":hybrid-time: *7:00 PM - Orlando Magic @ Boston Celtics* - <@U1|Adam B> Cores / <@U2|Luke M> Props\n"
         "7:00 PM - Chicago Bulls @ Cleveland Cavaliers - <@U3|Ian M> Cores / <@U4|Blake G> Props\n"
         "&gt; :warning: *Bolded NBA games are on the Hybrid Feed*\n\n*_NHL_* :nhl:\n"
         "7:30 PM - Montreal Canadiens @ New York Rangers - <@U5|Mike W>\n")
    s = sa.parse_schedule(t)
    assert set(s) == {("ORL", "BOS"), ("CHI", "CLE")}
    assert [p["role"] for p in s[("ORL", "BOS")]] == ["Cores", "Props"]


def test_tip_times_corrected_from_espn():
    """Nov 17 2026: the schedule feed had UTA@LAC at 11 PM; ESPN (and the trader schedule) said 10:30 PM ET."""
    import update_data as u
    sb = {"events": [{"date": "2026-11-18T03:30Z", "competitions": [{"status": {"type": {"state": "pre"}}, "competitors": [
        {"homeAway": "away", "team": {"displayName": "Utah Jazz"}}, {"homeAway": "home", "team": {"displayName": "LA Clippers"}}]}]}]}
    tips = u.parse_tips(sb)
    assert tips == {"UTA@LAC": ("2026-11-17", "22:30")}
    sched = [{"date": "2026-11-17", "time": "23:00", "away": "UTA", "home": "LAC"}]
    assert u.fix_tip_times(sched, tips) == ["UTA@LAC 23:00 -> 22:30"] and sched[0]["time"] == "22:30"


def test_pause_stops_sending(monkeypatch):
    import slack_assign as sa
    monkeypatch.setenv("SLACK_DM_MODE", "on")
    monkeypatch.setattr(sa, "PAUSED", True)
    assert sa.mode() == "off"
    monkeypatch.setattr(sa, "PAUSED", False)
    monkeypatch.setattr(sa, "OWNER_ONLY", True)
    assert sa.mode() == "test"


def test_unchanged_nba_report_status_keeps_first_seen_time():
    """Nov 17 2026: Avdija Q on the NBA report since 2:33 PM; a 7:29 PM "won't play" must beat our 7:30 re-read of it."""
    old = [{"player": "Deni Avdija", "from": "2026-11-17", "st": "q", "at": "2026-11-17T19:33:19+00:00"}]
    new = [{"player": "Deni Avdija", "from": "2026-11-17", "st": "q", "at": "2026-11-18T00:30:02+00:00"},
           {"player": "Other Guy", "from": "2026-11-17", "st": None, "at": "2026-11-18T00:30:02+00:00"}]
    u.keep_status_since(new, old)
    assert new[0]["at"] == "2026-11-17T19:33:19+00:00" and new[1]["at"] == "2026-11-18T00:30:02+00:00"
    changed = [{"player": "Deni Avdija", "from": "2026-11-17", "st": None, "at": "2026-11-18T00:45:00+00:00"}]
    u.keep_status_since(changed, old)          # a CHANGE (Q -> out) is new news and keeps its new time
    assert changed[0]["at"] == "2026-11-18T00:45:00+00:00"


def test_rotowire_lineup_page_decides_tonight():
    """Nov 17 2026: RotoWire's lineup page tag beats an older 'questionable' anywhere else; its starters are playing."""
    import email_report as e
    d = {"lineups": {"POR": {"date": "2026-11-17", "confirmed": True, "starters": [{"pos": "PG", "name": "Damian Lillard"}]}},
         "injuries": [
             {"team": "POR", "player": "Deni Avdija", "src": "NBA report", "kind": "G", "st": "q", "from": "2026-11-17",
              "through": "2026-11-17", "override": True, "at": "2026-11-18T00:30:02+00:00"},
             {"team": "POR", "player": "Deni Avdija", "src": "RotoWire", "kind": "O", "st": "out", "through": "2026-11-17"},
             {"team": "POR", "player": "Damian Lillard", "src": "CBS", "kind": "G", "through": "2026-11-19"}]}
    got = {i["player"]: i["st"] for i in e.injuries_for(d, "POR", "2026-11-17")}
    assert got == {"Deni Avdija": "out"}


def test_sixth_man_is_never_questionable():
    """Nov 18 2026: Maxey (GTD, not in PHI's confirmed lineup) was named 6th man."""
    import email_report as e
    d = {
        "schedule": [{"date": "2026-11-18", "time": "19:00", "away": "PHI", "home": "ORL"}],
        "depth": {"PHI": {"PG": "Tyrese Maxey/Anfernee Simons", "SG": "VJ Edgecombe/Kelly Oubre", "SF": "A/B", "PF": "C/D", "C": "E/F"}},
        "lineups": {"PHI": {"date": "2026-11-18", "confirmed": True, "starters": [
            {"pos": "PG", "name": "Anfernee Simons"}, {"pos": "SG", "name": "VJ Edgecombe"}, {"pos": "SF", "name": "A"},
            {"pos": "PF", "name": "C"}, {"pos": "C", "name": "E"}]}},
        "injuries": [{"team": "PHI", "player": "Tyrese Maxey", "src": "RotoWire", "kind": "G", "st": "q", "through": "2026-11-18"}],
        "season_minutes": {}}
    title, blocks = e.build_slack(d, d["schedule"][0], "2026-11-18")
    six = [b for b in blocks if "6th man" in json.dumps(b)]
    assert six and "Maxey" not in json.dumps(six)


def test_out_anywhere_is_out_unless_confirmed_starter():
    import email_report as e
    rec = lambda src, st: {"team": "PHI", "player": "Tyrese Maxey", "src": src, "kind": "G", "st": st, "through": "2026-11-18"}
    d = {"lineups": {"PHI": {"date": "2026-11-18", "confirmed": False, "starters": [{"pos": "PG", "name": "Tyrese Maxey"}]}},
         "injuries": [rec("RotoWire", "q"), rec("ESPN", "out")]}
    assert e.injuries_for(d, "PHI", "2026-11-18")[0]["st"] == "out"
    d["lineups"]["PHI"]["confirmed"] = True          # in a confirmed starting five: he is playing
    d["injuries"] = [rec("ESPN", "out")]
    assert e.injuries_for(d, "PHI", "2026-11-18") == []


def test_covered_by_other_team_game():
    """Nov 21 2026: MIL@PHI (1 PM) was "Covered by other team": no traders, so it was never sent, even in owner-only mode."""
    import slack_assign as sa
    t = ("*_NBA_* :nba:\n"
         ":hybrid-time: *1:00 PM - Milwaukee Bucks @ Philadelphia 76ers* - _Covered by other team_\n"
         "8:00 PM - LA Clippers @ Dallas Mavericks - <@U1|Blake G> Cores / <@U2|Nathan N> Props\n"
         "*_NHL_* :nhl:\n1:00 PM - Edmonton Oilers @ Carolina Hurricanes - _Covered by other team_\n")
    assert sa.covered_games(t) == {("MIL", "PHI")}
    assert sa.parse_schedule(t)[("MIL", "PHI")] == []


def test_covered_game_is_skipped_without_alert(monkeypatch):
    import email_report as e, slack_assign as sa
    text = "*_NBA_* :nba:\n:hybrid-time: *1:00 PM - Milwaukee Bucks @ Philadelphia 76ers* - _Covered by other team_\n"
    monkeypatch.setattr(sa, "fetch_schedule", lambda tok, day: text)
    posts = []
    monkeypatch.setattr(sa, "dm", lambda *a: posts.append(a)); monkeypatch.setattr(sa, "group_dm", lambda *a: posts.append(a))
    monkeypatch.setattr(sa, "OWNER_ONLY", True); monkeypatch.setenv("SLACK_DM_MODE", "on")
    d = {"schedule": [{"date": "2026-11-21", "time": "13:00", "away": "MIL", "home": "PHI"}], "depth": {}, "injuries": []}
    now = dt.datetime(2026, 11, 21, 12, 56, tzinfo=e.ET)
    log = {}
    e.dm_traders(d, "x", now, 25, log, "")
    assert posts == [] and log["dm 2026-11-21 MIL@PHI"].startswith("skipped")


def test_timer_uses_espn_tip_times():
    """Nov 29 2026: schedule had MIA@CLE at 18:00, ESPN 15:30; the timer slept past it."""
    import gate
    d = {"schedule": [{"date": "2026-11-29", "time": "18:00", "away": "MIA", "home": "CLE"},
                      {"date": "2026-11-29", "time": "16:00", "away": "LAL", "home": "MEM"}]}
    gate.fix_schedule(d, [("2026-11-29", "MIA", "CLE", "15:30"), ("2026-11-29", "GSW", "LAC", "20:30")])
    now = dt.datetime(2026, 11, 29, 18, 55, tzinfo=dt.timezone.utc)      # 1:55 PM ET
    secs, tip = gate.next_start(d, now, {})
    assert tip.strftime("%H:%M") == "15:30" and secs == 65 * 60
    assert any(g["away"] == "GSW" for g in d["schedule"])
