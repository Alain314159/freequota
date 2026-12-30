#!/usr/bin/env python3
"""Weekly FreeQuota analytics summary from the Worker /api/stats JSON.

Usage:
  python3 scripts/analytics_weekly.py            # fetch live stats
  python3 scripts/analytics_weekly.py stats.json # or a saved copy

Prints a Markdown summary: pageviews/uniques/sessions week over week,
top referrers/searches/zero searches, funnel, sponsor clicks, errors.
Aggregate/pseudonymous data only — see /privacy/ and data/ANALYTICS.md.
"""
import json
import sys
import urllib.request
from datetime import date

STATS_URL = ("https://free-tier-radar-donations.tienda-ul5r2q.workers.dev"
             "/api/stats")


def pct_change(new, old):
    if not old:
        return "n/a (no previous week)"
    return f"{100 * (new - old) / old:+.0f}%"


def top_lines(rows, limit=10):
    if not rows:
        return ["- (none yet)"]
    return [f"- {r['key']}: {r['count']}" for r in rows[:limit]]


def summarize(stats, today=None):
    today = today or date.today().isoformat()
    weekly = stats.get("weekly", {})
    cur, prev = weekly.get("last_7d", {}), weekly.get("previous_7d", {})
    visitors = stats.get("visitors", {})
    sessions = stats.get("sessions", {})
    lines = [
        f"# FreeQuota weekly analytics — {today}",
        "",
        "## Headline (last 7 days vs previous 7)",
        f"- Pageviews: {cur.get('pageview', 0)} "
        f"({pct_change(cur.get('pageview', 0), prev.get('pageview', 0))})",
    ]
    for label, key in [("Searches", "search"), ("Zero-result searches", "search_zero"),
                       ("Outbound clicks", "outbound_click"),
                       ("GitHub clicks", "github_click"),
                       ("Dataset clicks", "dataset_click"),
                       ("Badge fetches", "badge_fetch"),
                       ("Support views", "support_view"),
                       ("Pledges created", "pledge_created"),
                       ("Sponsor page clicks", "sponsor_click"),
                       ("Sponsor card views", "sponsor_card_view"),
                       ("Sponsor card clicks", "sponsor_card_click"),
                       ("Errors", "error")]:
        lines.append(f"- {label}: {cur.get(key, 0)} "
                     f"({pct_change(cur.get(key, 0), prev.get(key, 0))})")
    v7, v30 = visitors.get("last_7d", {}), visitors.get("last_30d", {})
    ip = stats.get("ip_visitors", {})
    s7 = sessions.get("last_7d", {})
    lines += [
        "",
        "## Daily IP-hash uniques (everyone except DNT/opt-out)",
        f"- IP uniques today / 7d / 30d (7d/30d = sum of daily uniques, "
        f"salt rotates daily): {ip.get('today', {}).get('uniques', 0)} / "
        f"{ip.get('last_7d', {}).get('uniques', 0)} / "
        f"{ip.get('last_30d', {}).get('uniques', 0)}",
        "- Contrast with Cloudflare dashboard (Pages/Workers analytics) "
        "for the same days: CF counts requests/visits at the edge "
        "(bots included), FreeQuota counts browser pageviews, so CF "
        "should be >= FreeQuota; a big gap means bots or a broken beacon.",
        "",
        "## Visitors & sessions (consenting, hashed cookie ID)",
        f"- Uniques today / 7d / 30d: {visitors.get('today', {}).get('uniques', 0)} / "
        f"{v7.get('uniques', 0)} / {v30.get('uniques', 0)}",
        f"- New vs returning (7d): {v7.get('new', 0)} new, {v7.get('returning', 0)} "
        f"returning ({v7.get('returning_share')} % returning)",
        f"- Cohort return rate (first seen 8-30d ago, back in last 7d): "
        f"{visitors.get('cohort_return_rate_30d')} %",
        f"- Sessions 7d: {s7.get('sessions', 0)}; pages/session: "
        f"{s7.get('pages_per_session')}",
        "",
        "## Top referrers (host only)", *top_lines(stats.get("top_referrers", [])),
        "", "## Top paths", *top_lines(stats.get("top_paths", [])),
        "", "## Top searches", *top_lines(stats.get("top_searches", [])),
        "", "## Zero-result searches (fix these first)",
        *top_lines(stats.get("top_zero_searches", [])),
        "", "## Gap signal (zero searches = missing service/synonym candidates)",
        *([f"- GAP candidate: {r['key']} ({r['count']}x) - check if a real "
           f"service/category is missing or a synonym is needed; do not add "
           f"unverified entries" for r in stats.get("top_zero_searches", [])[:10]]
          or ["- (no zero-result searches recorded yet)"]),
        "", "## Languages / devices / countries",
        *top_lines(stats.get("languages", []), 5),
        *top_lines(stats.get("devices", []), 5),
        *top_lines(stats.get("countries", []), 10),
        "", "## Filters & features",
        *top_lines(stats.get("filters", [])),
        *top_lines(stats.get("features", [])),
        "", "## Errors", *top_lines(stats.get("errors", [])),
        "",
        "## Actions this week",
        "- [ ] Zero-result searches reviewed; synonyms/services added where real",
        "- [ ] Sponsor slots/clicks checked against the 50-click guarantee",
        "- [ ] Donation/sponsor funnel drop-off noted",
        "",
    ]
    return "\n".join(lines)


def main():
    if len(sys.argv) > 1:
        stats = json.loads(open(sys.argv[1]).read())
    else:
        req = urllib.request.Request(STATS_URL, headers={"User-Agent": "freequota-weekly"})
        stats = json.loads(urllib.request.urlopen(req, timeout=30).read())
    print(summarize(stats))


if __name__ == "__main__":
    main()
