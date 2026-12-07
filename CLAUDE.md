# Project context (carried over from the claude.ai planning chat, Oct 6 2026)

## Goal
A daily/weekly NBA injury and minutes report for the 2026-27 season. For every game: who is out or questionable,
a likely replacement and minutes increase (from depth charts), projected starters, projected rotation, and last
season's minutes per game. Later: post the report to Slack automatically. Owner works at a sportsbook (Fanatics),
so this feeds betting/trading decisions. Accuracy and honest uncertainty matter more than polish.

## What exists
- index.html: single-file page. Calendar (Oct 2026 to Apr 2027); click a day for a Slack-style report modeled on the
  "IP Trader Bot Starting Pitcher Report" screenshot: time + matchup with team logos, colored status dots, "Next up"
  lines, a "Minutes up" line, projected starters (adjusted for injuries), projected rotation, legend at the bottom.
  "Copy as Slack message" builds the Slack text. Reads data.json; falls back to an embedded Oct 6 snapshot.
- data.json: currently a SEED built from the embedded snapshot. pipeline/update_data.py overwrites it.
- pipeline/update_data.py: pulls schedule (fixturedownload.com JSON, UTC to ET), injuries (CBS, Covers, ESPN JSON,
  X beat writers classified with Claude Haiku), RealGM depth charts, minutes from a published Google Sheet CSV
  (MINUTES_CSV_URL). A failed source keeps its last good data, flagged stale.
- .github/workflows/update-data.yml: runs the pipeline 3x/day, commits data.json. Pages serves the site.
- tests/test_pipeline.py: 8 passing tests, but only against fixtures I wrote, NOT real pages.

## Known status (be honest about this)
- Schedule feed format: verified from a real response.
- CBS, Covers, ESPN parsers: run against live pages on Oct 6 2026 and fixed (Covers used <b> + abbreviated names).
  Tests use the real Covers layout. Questionable/Doubtful/Probable now map to the page's status keys.
- RealGM depth charts: 403 from both here and GitHub Actions; removed. Replaced (Oct 6 2026, user's choice) by
  ESPN depth chart JSON (site.api.espn.com .../teams/{1-30}/depthcharts). ESPN lists players under several
  positions; each bench player is kept at his best-ranked position and the top 5 bench players count as rotation.
- RotoWire (rotowire.com/basketball/nba-lineups.php, robots.txt allows it): expected/confirmed starters for today
  go in data.json "lineups" and replace depth-chart starters on the page; "may not play" entries become RotoWire
  injury records valid for that day only.
- .github/workflows/update-data.yml: added Oct 6 2026 (was missing from the upload).
- X beat writers: X has no free read access (pay per post read, ~$0.005 each, as of 2026); user chose not to pay
  and not to scrape. pipeline/beat_writers.json holds 44 verified handles in case that changes.
- Beat-writer news (Oct 9 2026, user's choice): RotoWire NBA RSS (rotowire.com/rss/news.php?sport=NBA). It only
  returns the latest 5 items, so update_data.py checks it on every 10-minute run (even when no game is close) and
  keeps items for 3 days in data.json "news", tagged with the team from the depth chart. Shown per team (last 36 h)
  on the board, email and Slack as "Beat-writer news" with the writer and outlet. Oct 20 2026 (user): only items about
  injuries, suspensions, minutes/restrictions are shown (news_relevant / newsRelevant); contracts and lineup notes are hidden.
  Oct 26 2026 (user): one item per player, his newest only. Name keys (norm_name / normName) have no spaces, so
  "Nae Qwan" (Covers) and "NaeQwan" (CBS) are the same player.
- News -> status (Oct 9 2026, user's rule): apply_news() reads status words (out / doubtful / questionable /
  will play = probable) and turns them into injury records with "override": a beat writer's status beats CBS/ESPN/
  Covers/RotoWire on the page, email and Slack ("per <writer>"); the newest writer report wins. The day comes from
  the text ("Sunday's game" -> that date only; none named -> posted day + next day; "said Friday" is skipped).
  "Minutes restriction" phrases -> data["restrictions"] -> big red warning at the top of that game everywhere.
- Season minutes (Oct 9 2026): ESPN byathlete stats (regular season) -> data["season_minutes"]: current season
  refreshed every 12 h (morning run picks up last night), last + prior season fetched once. Email/Slack show
  "Name (35)" = this season's MPG (since Oct 26 2026 as soon as he has played), else last season (Oct 19 2026: only this + last season are used, never
  older; ESPN answers an unstarted season with the last one, so that counts as no data). Big change = 5+ min vs the last
  season he played (5+ games now, 10+ then): yellow highlight + "+N min vs 2025-26" badge in the pre-game email,
  and a weekly email (Mondays 9 AM ET, or Run workflow > weekly_email) listing all of them. Nothing until 2026-27
  games are played.
  Nov 3 2026 (user): the "+N min vs 2025-26" badges and yellow highlights are OFF on the board, email and Slack
  (MINUTES_CHANGE_ENABLED / CHANGES_ENABLED); the weekly changes email is unchanged.
- Slack injury lines (Nov 3 2026, user): the "→ ⬆️ Replacement" arrow only shows for injured depth-chart starters
  (also the "⬆️ in for" marks on the bench), and no "steps in" text.
  A team with no injuries shows no Injuries section at all (no "No injuries listed").
- Board layout: starters & bench are inside a closed "Starters & bench" dropdown; injuries, alerts, news visible.
- Depth charts: embedded set covers only 22 of 30 teams (RealGM page was truncated in the chat). The pipeline run
  should fill all 30. HoopsHype blocks automated access.
- Minutes shifts are a heuristic (changed Oct 6 2026 at the user's request): all vacated minutes (last-season MPG, or
  30/18/6 by tier) go to ONE player, the next healthy player below at the same position (else top bench player at an
  adjacent position). Shown as "Minutes up: Name +N" under each injured player; "Next up" lines were removed.
- Page shows today only (ET); if no games today, the next game day. Calendar removed. Injured player names link to
  the source page with a #:~:text= fragment that jumps to the name.
- Workflow also runs every 10 min, 11 AM-1 AM ET, with --pregame 90 (was 45; widened Oct 21 2026 to catch confirmed
  lineups for the Props DMs): refreshes only if a game tips within 90 min,
  then pipeline/email_report.py --window 25 emails each game once (email_log.json), about 20 min before tip.
  Oct 26 2026: pre-game emails OFF (PREGAME_EMAIL=False; the Slack group DMs replace them). Weekly email still on.

- Matchup minutes alerts (Oct 9 2026): pipeline/build_matchup_alerts.py reads the user's NBA_Mins_VS_Teams.xlsx
  (Team_Chart method: each player's avg minutes vs every opponent from Player_vs_Team_Grid; "Avg Mins" = mean of
  those 30). Alert when vs-opponent avg is 5+ min above/below Avg Mins AND 5+ games vs that team (game count from the
  Top100_vs_Opponent sheet, whose averages match the grid exactly) -> pipeline/matchup_alerts.json (top 100 players). Shown on page and in email as "usually plays more/fewer minutes vs X" (no numbers, user's
  choice).
  The xlsx itself is not in the repo; re-run the builder when the user sends a new copy.
  Oct 26 2026: REMOVED for now at the user's request (MATCHUP_ALERTS=False in email_report.py and index.html); kept for later.

- Slack (Oct 9 2026, TESTING ONLY, user's DMs): pipeline/email_report.py also posts one Block Kit message per game to
  SLACK_WEBHOOK_URL (secret), same layout as the email; tracked in email_log.json as "slack <date> A@H". Workflow
  "Run workflow" has a test_slack checkbox that posts the next game now, marked [TEST]. Don't point it at a shared
  channel until the user says testing is over.
- Trader DMs (Oct 20 2026, built, NOT sending yet): pipeline/slack_assign.py reads the daily "<m/d> IP Trader
  Schedule" message (posted ~8:30 AM MT by the team's existing IP Trader Bot app in #in-play-trading, C06U8AW81K2),
  takes the NBA section ("7:00 PM - A @ B - <@U..|Name> Cores / <@U..|Name> Props") and email_report.dm_traders() DMs
  (Oct 26 2026: one GROUP DM per game with the bot + that game's Props AND Cores traders, like the football reports;
  one-on-one bot DMs are invisible because the bot's Messages tab is off; Oct 27 2026: a game with only ONE listed trader
  gets the owner added so it is a visible group DM) the game's Slack report as soon as both teams' RotoWire lineups are confirmed, else 10 min before tip (user's rule, Oct 26 2026) (Oct 21 2026, user's rule; Cores etc. get nothing; just the report, no extra line) (logged as "dm <date> A@H"). Needs the user's own new
  app (also named IP Trader Bot, App ID A0CALRVPDBM, install awaiting admin approval) with bot scopes chat:write,
  im:write, channels:history, added to #in-play-trading, token in secret SLACK_BOT_TOKEN. Repository variable
  SLACK_DM_MODE: on by default since Oct 26 2026 (user switched it on; variable can set off / test).
  slack_assign.ALSO_INCLUDE adds people to every group DM on a date (the user on Oct 26 2026). The user
  said: don't send anything until approved; turn on test first. The schedule channel lives in workspace T04DVTM1BB6
  (FBG Enterprises Opco); the new app was created in "Fanatics Betting and Gaming" (T030UFQJYEL): it must be
  installed where #in-play-trading is.

- Teammate-minutes backtest (Oct 15 2026, separate from the site; nothing on the site uses it): backtest/.
  fetch_espn.py (ESPN scoreboard + summary box scores, 2024-25 and 2025-26 regular season; NBA cdn/stats block us,
  bref terms forbid bulk download) -> build_dataset.py -> backtest.py -> make_report.py (REPORT.md),
  make_sheet.py (results.xlsx), make_csv.py (one-tab CSV uploaded to the user's Drive as a Google Sheet).
  ESPN omits most inactive players, so "missing while on the team" = inactive (out); an absence counts for its
  first 10 games. Result: simple model ~54% #1-pick hit vs 45% next man up, 38% random; boosted ranker ~56% in
  walk-forward. Main signal: last-3-games trend, then low baseline, then past response when a similar player was out.

## Next steps, in order
1. Run pytest, then the pipeline against the live sites. Fix each parser against the real response and update tests.
2. Serve index.html locally (python -m http.server) and check all 30 teams render with injuries and depth charts.
3. Help set up the GitHub repo, Pages, and Actions secrets (X_BEARER_TOKEN, ANTHROPIC_API_KEY, MINUTES_CSV_URL).
   Never ask the user to paste secrets into chat.
4. Then add the daily Slack post (webhook) using the same text as slackText() in index.html.

## Style preferences
Plain language, no jargon, short answers. The user is not a developer: say exactly where to click.

- Unattended safety (Oct 26-27 2026, user: run without them; only before games; always send before tip, never after;
  Oct 27: "a couple of runs before each slate", not every 5 min): crons = 7 AM ET refresh, a quick check every 30 min
  ("0,30 15-23,0-3 * * *" UTC), Monday email. The "gate" job (pipeline/gate.py) lets a check proceed only if a game
  tips within 45 min without its group DM (reads email_log.json; user: start ~30 min before the games). That run then STAYS ON (watch
  step, up to 5 h, job timeout 330): email_report.py --next-wait says how long to sleep (until 30 min before the next
  tip, 30 min at a time; every 3 min inside that), then refresh (update_data --pregame 90) + send + save (commit
  email_log.json after every check, so a stopped run never causes a repeat), until every game today is sent.
  Oct 27 2026, user: "make sure it goes 30 mins before" -> .github/workflows/pregame-timer.yml: starts 8 AM ET, reads
  today's tips (gate.py --next-start), SLEEPS until 30 min before each game and starts update-data.yml (workflow_dispatch,
  GITHUB_TOKEN with actions: write), then waits for the next game; hands over to a fresh copy of itself before the
  6-hour job limit. Doesn't depend on GitHub's cron punctuality. The half-hourly checks remain as a backup.
  Group DMs: lineups confirmed, else 10 min before tip, never after tip. Steps are continue-on-error; the owner gets an
  email if a step fails (once an hour) or a game tips without its group DM. The RotoWire news RSS is now read only
  around games and in the morning, so some news items can be missed.
- Presser Wire (Oct 26 2026, user's choice; the user's company OK'd the use): update_data.fetch_presserwire reads two
  pages, at most every 15 min (their terms: no wholesale copying or bulk scraping): presserwire.com/nba/injury-report.html
  = the NBA's OFFICIAL injury report -> injury records src "NBA report" with override (newest override wins vs beat
  writers) and a new status "avail" = Available (✅); and /nba/availability.html + the report's attached quotes ->
  data["presserwire"]["notes"], shown per team (36 h, injury/minutes only via news_relevant) as "Press conferences".
- Minutes per game (Oct 26 2026, user: most up to date): this season's MPG as soon as a player has played (CUR_MIN_GAMES
  = 1, board too); last season's only when he hasn't, labelled "(7.9 MPG, 2025-26)". Season minutes refresh every 2 h.
- Bot token (Oct 26 2026): the user was given the team's EXISTING IP Trader Bot token (app A0B2GVBAAF6, bot
  B0B37B4MR5M, workspace T030UFQJYEL, scopes incl. chat:write, mpim:write, channels:history, users:read); it can read
  #in-play-trading. The user pasted it in chat; it belongs only in the SLACK_BOT_TOKEN secret, never in a file.
  SLACK_TEST_CHANNEL (repo variable, optional): where test-mode posts go so they are visible.
- Slack report (Oct 27 2026, user): injury lines show no source names; each player out / doubtful gets his replacement
  (replacements_for: next healthy player below him at his depth-chart position) as "→ ⬆️ Name steps in", and the
  replacement is marked "⬆️ in for X" in starters / bench. Beat-writer news lists MINUTES news only (NEWS_MINUTES:
  restrictions, limits, more / fewer minutes), board too; status news still sets statuses.
- Back-to-back warning (Oct 26 2026, user's rule; Nov 4 2026: the 2nd game just says "2nd game of a back-to-back", no
  opponent from last night): when a team plays the 1st or 2nd game of games on consecutive
  days (ET, from the schedule), a yellow "🔁 BACK-TO-BACK: <team> · 2nd game of a back-to-back: played @ NYK last night"
  (or "1st game ...: vs MIA tomorrow 7:30 PM ET") line sits at the top of that game in the email, Slack and board
  (email_report.back_to_back / b2bHTML).
- Oct 26 2026: Dolly expected minutes taken out of the email, Slack and board too (EXPECTED_ENABLED=False in
  email_report.py; update_data.py only loads expected_minutes.json if DOLLY_EXPECTED_MINUTES=on). Kept for later.
- Oct 22 2026: DOLLY DISCONNECTED at the user's request (Dolly was lagging). dolly-minutes 1.2.0 has no Dolly host
  permission or content script; prop-compare 0.23.0 has no Dolly permission and DOLLY_DISABLED=true (no Ours columns).
  The user turned both off in Chrome. Don't reconnect anything to Dolly unless the user asks; if they do, make it lighter
  first (dolly-minutes checked document.body.textContent on every Dolly page every 60 s).
- Dolly expected minutes (Oct 19 2026, UAT for now; prod later): its OWN extension, dolly-minutes/ (kept separate
  from the prop-compare DK/FD props extension, user's choice), reads "Expected Mins." off Dolly's Rosters screen
  (text only) and saves expected_minutes.json to the repo with the user's own fine-grained GitHub key (this repo
  only, typed into the extension's popup). update_data.py copies it into
  data.json; email/Slack/board show "Dolly expected minutes" when 3+ above/below the average (last season until 15
  games this season). Oct 19 2026, user chose option A: the user opens each game's Rosters screen; the extension does
  NOT use the Dolly sign-in token to fetch anything (Dolly's API needs a bearer token; capture removed).
  email_report.py re-reads expected_minutes.json at send time when it is newer than data.json's copy (fresh_expected_minutes). A fully
  unattended version would need a feed from the Dolly team.

- SportsLine projected minutes (Oct 27 2026, user's request; the user's company OK'd the use): update_data.fetch_sportsline
  reads sportsline.com/nba/expert-projections/simulation/ (robots.txt allows it; at most every 15 min; today's games only)
  -> data["sportsline"]. Slack starters / bench show " 📈 Expected 36 min (+6.2)" (user, Oct 27: say "Expected", not "SportsLine"). Oct 27: no `PROB` tag next to names in Slack; probable is listed only under Injuries; and no "Expected starters (RotoWire, not confirmed)" label above the starters when SportsLine's projection is 5+
  min above or below his MPG (email_report.sportsline_tags, SL_DIFF). FanDuel's projections were declined: they sit
  behind fanduel.com/research/api, which robots.txt disallows. Board doesn't show SportsLine yet.
- Fixes from Colton's review (Oct 27 2026): a failed Slack group DM is no longer marked sent (retried on the next check,
  before tip only); names drop accents properly (Jokić -> nikolajokic, also on the board); the "(13.7 MPG, 3 GP)" games-played
  count was added then REMOVED the same day at the user's request; clock change: code already uses America/New_York, the weekly email
  now has 13:00 and 14:00 UTC Monday crons and only the one at 9 AM Eastern sends; schedule read uses ET midnight.
  Dolly accent matching is moot while Dolly is off.
- Oct 27 2026: a code push (merge) now only runs the tests, in its own concurrency group (update-data-push). Before, a
  push run went into the watch step on old code and held the update-data group for hours; the timer's 7 PM run waited.
  Runs now check out the newest main (not the queued commit) and pull before each watch check, so a run that waited in
  line never resends a game it missed in the log.
- Oct 27 2026 (user): "put me in all the groups going forward" -> slack_assign.ALWAYS_INCLUDE = [OWNER]: the owner is in every
  game's group DM.
- Oct 28 2026 (user): press-conference quotes removed from Slack, email and board (PRESSERS_ENABLED=False in
  email_report.py and index.html). The official NBA injury report from Presser Wire still sets statuses.
- Blowout warning (Nov 4 2026, user): backtest/blowout.py fetches 5 regular seasons (2021-22 to 2025-26, 6,147 games)
  of ESPN closing spreads (summary pickcenter "consensus"; 2023-24 and 2024-25 have none, so the middle of the pre-game
  lines in ESPN's core odds list) + final scores -> backtest/data/spreads.csv; `table` fits a logistic curve (favorite
  wins by 15+) -> pipeline/blowout_table.json. Rates: 0-2.5 pts 17%, 7-8.5 27%, 11-12.5 38%, 13-14.5 47%, 15+ 61%.
  update_data.fetch_lines reads today's DraftKings spread from ESPN's scoreboard on every refresh -> data["lines"];
  Slack shows "42% chance of a blowout" in bold (just that, no emoji; user Nov 4 2026) only when the chance
  is >= BLOWOUT_MIN (0.30 since Nov 4 2026, user; about 9+ point favorites; was 0.40). Closing line stands in for "30 min before tip" (not kept for
  past games).
- Press quotes back (Nov 4 2026, user): PRESSERS_ENABLED=True, boiled down to facts by rules (user won't add an
  Anthropic key): email_report.QUOTE_FACTS turns phrases into short facts ("on a minutes limit", "played under 16
  minutes", "sat the last 15 minutes", "around 30-32 minutes", "told to shoot more", "may rest"...), each credited to the
  first player named in its sentence -> "Coby White: on a minutes limit; played under 16 minutes". A note with no fact
  is dropped; "on a back-to-back" is only added next to another fact.
  Nov 4 2026 (user): "don't include press quotes yet" -> PRESSERS_ENABLED=False again (Slack, email, board); rules kept.
- Expected-minutes history (Nov 4 2026, user: "start storing expected minutes and saving when you send the messages"):
  pipeline/expected_history.csv (date, game, team, player, expected, read_at, at_send, sent_at). update_data
  .save_expected_history writes SportsLine's numbers on every refresh for games not yet tipped (last pre-tip read wins);
  email_report.dm_traders -> update_data.mark_expected_sent records what the report showed when it went out. The workflow
  commits the file. Back-filled from git history of data.json for Oct 27 - Nov 4 (1,371 rows).
  dropped_at (Nov 4 2026): a player SportsLine stopped listing before tip (ruled out, scratched) keeps his old number but
  is marked dropped, so a stale projection is not read as "expected to play". SportsLine is slow on late scratches and
  does not move minutes to deep bench players much (Nov 2 IND: Slawson 5 expected, played 41).
  Nov 4 2026: email_report.sportsline_stale hides the "Expected" tags for a team when SportsLine is behind on the lineup:
  a healthy RotoWire starter it does not list, or a player it still gives 10+ min who is out / doubtful. Timing was not
  the issue: SportsLine kept the stale IND numbers even after tip.
- Expected minutes = a MIX (Nov 4 2026, user): update_data.mix_expected -> data["expected_mix"]: FantasyPros daily
  projections (fantasypros.com/nba/projections/daily-overall.php, only the top 10 are free) first, then RotoWire's
  projected minutes (rotowire.com/basketball/projected-minutes.php, free for AWAY teams only; home teams are
  subscriber-only and skipped), then SportsLine for everyone else. Each read at most every 15 min; robots.txt allows all
  three. email_report.sportsline_tags uses the mix; when SportsLine is stale for a team only its SportsLine-sourced
  numbers are dropped. expected_history.csv has a "source" column. Other sites checked: DailyFantasyFuel (no minutes),
  lineups.com (403), Basketball Monster (login).
- Nov 15 2026: a 1 PM ET game (IND@PHI) got no group DM: GitHub ran the 7 AM refresh 5.5 h late and the pre-game timer
  ("0 12 * * *") 6 h late, and skipped the half-hourly backups 10 AM-12:30 PM. Fix: the timer now never stops.
  gate.next_start looks 2 days ahead, so after the last game the timer keeps sleeping (handing over every 5 h 45 min)
  until 30 min before the next day's first game; its cron is now only a backup restart every 2 hours ("17 */2 * * *").
- Lineup check (Nov 15 2026, user: reports' starters didn't match): Nov 5-14, 93 of 98 teams had all 5 right; RotoWire
  confirmed 89 of 90 right (BOS Nov 10 changed after confirmation); the misses were the 4 games sent at the 10-minute
  mark with RotoWire's EXPECTED lineup (e.g. OKC@POR Nov 10 sent 10:50 PM, RotoWire confirmed McCain at 10:51).
  email_log "dm" stamps now record the real send time (they showed the run's start, so fallback sends looked early).
  Second lineup source: Basketball Monster (basketballmonster.com/nbalineups.aspx, robots.txt allows, free; a starter's
  cell has class "verified" once announced). update_data.parse_bm_lineups + merge_bm_lineups: a team RotoWire hasn't
  confirmed but BM has verified gets BM's starters (names matched to ours by last name), confirmed=True,
  source "Basketball Monster". NBA's own stats/lineup files were not used (stats.nba.com blocks automated access).
- Nov 15 2026 (user): the group-DM fallback moved from 10 to 5 minutes before tip (PROPS_FALLBACK_MIN = 5), so more
  lineups are confirmed (RotoWire or Basketball Monster) before an unconfirmed one is sent. Still never after tip.
- Nov 15 2026 (user): "just send the 6th man from the bench" -> the Slack report's bench line is now "6th man: Name (MPG)",
  only the bench player with the most minutes a game (avg_minutes). Replacements still show in Injuries.
- Nov 15 2026 (user): back-to-back lines just say "1st/2nd game of a back-to-back" (no opponent or time), and in Slack
  each team's line sits right above that team's section instead of both at the top. Board text matches.
- Lighter GitHub load (Nov 15 2026, user): update-data backup check hourly at :40 ("40 15-23,0-3 * * *", was every 30
  min; gate SOON_MIN 70 so every game still gets one); pre-game timer backup restart every 6 h ("17 */6 * * *");
  backtest-live hourly ("15 15-23,0-4"). The watch loop saves (commit + Pages build) at once after a send or a new
  expected-minutes row, otherwise at most every 15 min (was every 3 min); pulls use --autostash, and a data file left
  unparseable after a pull is restored.
- Nov 15 2026: update_data reuses the schedule for 6 h and the ESPN depth charts (30 requests) for 60 min instead of
  reading them on every check (status shows "reused": true). Lineups, injuries and lines are still read every check.
- backtest/minutes_page.py (Nov 16 2026, user asked to rebuild the page): `python backtest/minutes_page.py OUT.html`
  builds the "Minutes when a starter or key bench player is out" page (tabs "By team" and "Biggest differences") from
  backtest/data/box_<season>.csv, data.json depth charts and pipeline/expected_history.csv. Not part of the bot.
  Nov 16 2026 (user): every number needs 2+ games (MIN_GAMES), teammates out in the same games share a row, compact
  "healthy -> out" tables, games list folded under "Every game".
  Nov 16 2026 (user): tabs "Biggest misses" (2026-27 games with a key teammate out, expected vs played, 0-minute games left
  out) and "Minutes changes" (the weekly email list: MPG vs last season, 5+ apart, 5+ / 10+ games). Rules: a non-coach
  DNP (injury, rest) is "not available", not 0; 0s before a player's first real game are dropped; key teammates exclude
  players benched by the coach in >25% of their games (Danny Wolf); team-games with more than 3 key teammates out are
  left out (IND Nov 2); differences under 4 minutes show "no change".
  Nov 16 2026 (user): "Minutes changes" now compares the last 7 days with this season before them (4+ apart; 2+ games
  this week, 3+ before), not last season. The weekly email itself still compares with last season.
  Each row opens a game log (date, opponent, minutes, expected, started/bench/coach DNP; last week in bold).
  Nov 16 2026 (user): each row has a "Why" (Teammate injuries / Teammates back / Back from injury / Rotation change, with
  details: who was out, starting lineup or bench, coach DNPs). left_injured(): a game a player left hurt (under half his
  average of 3+ earlier games, then missed the next team game; Curry Nov 11, 6 min) counts nowhere on the page.
  The "Why" shows only after clicking a player (user, Nov 16 2026), above his game log.
- Nov 16 2026: ORL@BOS and HOU@MIA got no group DM: the schedule bolds hybrid-feed games (":hybrid-time: *7:00 PM - A @ B* - ...")
  and slack_assign.parse_schedule skipped those lines; dm_traders then marked a game with no traders as sent. Fixed: emoji
  and * are stripped before matching, and a game with no traders is NOT marked sent (retried; owner emailed if it tips unsent).
- Nov 17 2026: the fixturedownload schedule had wrong tip times (UTA@LAC 11 PM, really 10:30; CHA@LAL 10 PM, really 11), so
  a fallback send could land after tip. update_data.parse_tips / fix_tip_times: on every refresh, today's times are
  corrected from ESPN's scoreboard (status lines.tip_times_fixed).
- Nov 17 2026 (user): "hold off on sending things until everything is fixed" -> slack_assign.PAUSED = True: mode() is "off"
  whatever SLACK_DM_MODE says (no group DMs, no unsent-game alerts). Set PAUSED = False only when the user says to resume.
- Nov 17 2026: POR@MIN report listed Deni Avdija (ruled out at 7:29 PM, RotoWire news) as the 6th man: the NBA report's
  record carried OUR read time (7:30), so its old "questionable" (on the report since 2:33 PM) counted as newer.
  update_data.keep_status_since: an NBA-report status keeps the time it first appeared; only a change is new.
- Nov 17 2026 (user): "just get the lineup info from the most reliable source" -> email_report.ROTOWIRE_DECIDES: when
  RotoWire's lineup page has tonight's lineup for a team, its tags (Out, GTD...) set those players' statuses and its
  starters count as playing; other sources only fill players it doesn't list. Check of Nov 5-16 sends vs box scores:
  RotoWire lineup page 0 wrong of 234 calls, NBA report 3 of 242, the old mix 13 of 262 (most were healthy scratches);
  "questionable" in our reports drops from 11 to 3.
- Nov 17 2026 (user): "have the info send to me so I can verify before it starts sending to other people" ->
  slack_assign.OWNER_ONLY = True (PAUSED = False): mode() is "test": every report goes to the owner's DM with the bot,
  marked [TEST] with who it would have gone to (SLACK_TEST_CHANNEL ignored). OWNER_ONLY = False only when the user says.
- Nov 18 2026 (user): minutes page can show OUR prematch points O/U lines in the click-through (By team teammate table,
  Every game, Minutes changes game log): `python backtest/minutes_page.py OUT.html --lines lines_map.json`. Lines come
  from Snowflake ([beta] Snowflake Agents connector, TRADING_AGENT_20260623, read only): V_TRADING_SPORTSBOOK_MART,
  leg_market_type 'BASKETBALL:FT:PROPPTS', prematch, line parsed from leg_selection of the last wager before tip
  (only games someone bet). Internal betting data: the lines file and that page are NEVER committed (repo is public).
- Nov 18 2026 (user): game logs on the minutes page also show actual POINTS (backtest/fetch_points.py -> backtest/data/
  points_2026-27.csv from ESPN summaries; re-run it to add new games). Plain number, no arrows (user).
- Nov 18 2026 (user): minutes page tab 5 "Points when out": pairs where a player scores PTS_SIG (4)+ points a game more/less
  with a key teammate out, or (with --lines) goes over our points line OVER_SIG (30)+ percentage points more/less often.
  2+ games each way, "Only 3+ games each way" checkbox; rank by points or over-rate difference; click a row for the games.
- Nov 18 2026 (user): pairs where a key teammate is out and the player plays LESS (4+ minutes down) are left out of every
  tab (By team, Biggest differences, Points when out; Minutes changes drops "Teammate injuries" rows going down, none so far).
  Biggest misses (expected vs played) is unchanged. Points when out: over-rate shown as two plain % columns.
- Nov 18 2026 (user): "we can return to sending alerts out to people" -> OWNER_ONLY = False: group DMs to the game's traders
  (+ owner) again.
- Nov 18 2026: PHI@ORL report named Tyrese Maxey (GTD) the 6th man: Basketball Monster had verified PHI's lineup with
  Simons at PG (Maxey held out), RotoWire still had Maxey "Ques", so he stayed on the bench list with the most MPG.
  The 6th man is now never a questionable / GTD player (he still shows under Injuries).
- Nov 18 2026 (user): "if a player is listed as out somewhere then they are removed" -> email_report.OUT_ANYWHERE: any
  source's OUT for tonight makes him out (beats RotoWire's tag and newer "questionable" news), unless he is in a CONFIRMED
  starting five. Backtest of all 160 sent reports: 0 players marked out who played (same as before).
- Nov 19 2026 (user): "stop sending until further notice" -> slack_assign.PAUSED = True (no group DMs, no alerts).
- Nov 20 2026 (user): "send all of these to my dms going forward until I am sure of the fix" -> PAUSED = False,
  OWNER_ONLY = True: every report to the owner's DM with the bot, marked [TEST] with who it would have gone to.
- Nov 24 2026: owner DMs Nov 20-23 checked vs box scores: 31 reports, 62 teams, 61 with all 5 starters right (NOP Nov 20
  sent at the 5-minute mark with RotoWire's expected lineup), every 6th man played, nobody listed out played. The one
  game without a report, MIL@PHI Nov 21 1 PM, was "Covered by other team" in the trader schedule. User: covered games
  need no DM -> slack_assign.covered_games; dm_traders logs them "skipped: covered by other team" (no retries, no alert).
- Nov 24 2026 (user): "lets start that again" -> OWNER_ONLY = False: group DMs to each game's traders (+ owner) again.
- Nov 29 2026: MIA@CLE (3:30 PM) got no report: the schedule feed had it at 6 PM and no refresh corrected it (GitHub never
  ran the 6 AM refresh; a backup check ran 9 h late), so the timer slept until the 4 PM games. gate.py now reads ESPN's
  scoreboard (today + tomorrow, standard library) before choosing the next wake-up and in the backup gate
  (espn_tips / fix_schedule): ESPN's tip time wins, games missing from the schedule are added.
- Dec 7 2026 (user): "disable the bot sending messages, we have it set up elsewhere now; also stop GitHub sends and checks for
  now" -> PAUSED = True, and the update-data, pregame-timer and backtest-live workflows are DISABLED in GitHub (Actions >
  workflow > "Enable workflow" turns each back on). Running runs were cancelled.
