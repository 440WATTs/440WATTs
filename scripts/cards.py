"""Draw the analytics cards in assets/cards from public GitHub data.

Run: python scripts/cards.py          (GITHUB_TOKEN is optional, it raises the rate limit)
     python scripts/cards.py --check  (self-check, no network)
"""
import collections
import datetime
import html
import json
import math
import os
import pathlib
import re
import sys
import urllib.request

USER = "440WATTs"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"
BLUE, TEAL, PURPLE, CARD = "#70a5fd", "#38bdae", "#bf91f3", "#1a1b27"
COLOURS = {"HTML": "#e34c26", "CSS": "#663399", "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "Python": "#3572a5"}
SPARE = ["#ff9e64", "#9ece6a", "#f7768e", "#7dcfff", "#bb9af7"]
MARK = "M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"


def fetch(url):
    headers = {"User-Agent": "profile-cards"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode("utf-8")


def api(path):
    return json.loads(fetch("https://api.github.com/" + path))


def parse_calendar(page):
    """Map each date to its contribution count, from the public calendar HTML."""
    ids = {}
    for cell in re.findall(r"<td[^>]*data-date[^>]*>", page):
        ids[re.search(r' id="([^"]+)"', cell)[1]] = re.search(r'data-date="([^"]+)"', cell)[1]
    tips = re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([\d,]+|No) contribution', page)
    days = {ids[i]: 0 if n == "No" else int(n.replace(",", "")) for i, n in tips if i in ids}
    if len(days) < 300:
        raise SystemExit("GitHub's calendar page changed: parse_calendar needs an update")
    return dict(sorted(days.items()))


def card(name, w, h, label, body):
    (ASSETS / "cards" / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-label="{html.escape(label)}"><style>text{{font:15px "Segoe UI",Ubuntu,"Helvetica Neue",sans-serif;fill:{TEAL}}}'
        f'.t{{font-size:22px;fill:{BLUE}}}.s{{font-size:12px}}.m{{text-anchor:middle}}.e{{text-anchor:end}}</style>'
        f'<rect width="{w}" height="{h}" rx="5" fill="{CARD}"/>{body}</svg>\n', encoding="utf-8")


def profile(user, days):
    months = collections.OrderedDict()
    for day, n in days.items():
        months[day[:7]] = months.get(day[:7], 0) + n
    names, values = list(months), list(months.values())
    top = max(values + [1])
    x0, x1, y0, y1 = 372, 772, 58, 186
    pts = [(x0 + i * (x1 - x0) / max(len(values) - 1, 1), y1 - v / top * (y1 - y0)) for i, v in enumerate(values)]
    line = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        mid = (ax + bx) / 2
        line += f"C{mid:.1f} {ay:.1f} {mid:.1f} {by:.1f} {bx:.1f} {by:.1f}"
    total = sum(days.values())
    years = (datetime.date.today() - datetime.date.fromisoformat(user["created_at"][:10])).days // 365
    rows = [f"{total:,} contributions in the last year", f"{user['public_repos']} public repositories",
            f"Joined GitHub {years} years ago", f"{sum(n > 0 for n in days.values())} active days in the last year"]
    body = f'<text class="t" x="28" y="46">{USER} ({html.escape(user["name"] or USER)})</text>'
    for i, row in enumerate(rows):
        y = 88 + i * 32
        body += f'<circle cx="34" cy="{y - 5}" r="4.5" fill="{PURPLE}"/><text x="52" y="{y}">{row}</text>'
    body += f'<text class="s e" x="{x1}" y="36">contributions per month</text>'
    body += f'<path d="{line}L{x1} {y1}L{x0} {y1}Z" fill="{PURPLE}"/>'
    for i, name in enumerate(names):
        if i % 2 == 0:
            month = datetime.date.fromisoformat(name + "-01").strftime("%b")
            body += f'<text class="s m" x="{pts[i][0]:.1f}" y="208">{month}</text>'
    for v in (0, top):
        body += f'<text class="s" x="{x1 + 10}" y="{y1 - v / top * (y1 - y0) + 5:.1f}">{v}</text>'
    card("profile.svg", 820, 226, f"{total} contributions in the last year", body)


def donut(name, title, counts):
    top = counts.most_common(5)
    total = sum(n for _, n in top) or 1
    spare = iter(SPARE)
    colours = [COLOURS.get(lang) or next(spare) for lang, _ in top]
    body, turn, around = f'<text class="t" x="24" y="44">{title}</text>', 0, 2 * math.pi * 50
    for i, (lang, n) in enumerate(top):
        y = 82 + i * 27
        body += (f'<rect x="24" y="{y - 12}" width="14" height="14" rx="2" fill="{colours[i]}"/>'
                 f'<text x="48" y="{y}">{html.escape(lang)}</text><text class="s e" x="212" y="{y}">{n / total:.0%}</text>'
                 f'<circle cx="310" cy="126" r="50" fill="none" stroke="{colours[i]}" stroke-width="26" '
                 f'stroke-dasharray="{max(n / total * around - 2, 1):.2f} {around:.2f}" transform="rotate({turn * 360 - 90:.2f} 310 126)"/>')
        turn += n / total
    card(name, 404, 214, f"{title}: " + ", ".join(f"{lang} {n / total:.0%}" for lang, n in top), body)


def hours(dates):
    counts = collections.Counter(datetime.datetime.fromisoformat(d).astimezone(IST).hour for d in dates)
    top = max(counts.values(), default=1)
    body = '<text class="t" x="24" y="44">Commits (UTC +5:30)</text>'
    for h in range(24):
        size = counts[h] / top * 104
        body += f'<rect x="{26 + h * 14.8:.1f}" y="{176 - size:.1f}" width="11" height="{max(size, 1.5):.1f}" fill="{PURPLE}"/>'
        if h % 6 == 0 or h == 23:
            body += f'<text class="s m" x="{31.5 + h * 14.8:.1f}" y="197">{h}</text>'
    body += f'<text class="s e" x="380" y="42">per hour, most {top}</text>'
    card("hours.svg", 404, 214, "Commits by hour of day, Indian time", body)


def stats(rows):
    body = '<text class="t" x="24" y="44">Stats</text>'
    for i, (label, n) in enumerate(rows):
        y = 82 + i * 27
        body += f'<text x="24" y="{y}">{label}</text><text class="e" x="212" y="{y}">{n:,}</text>'
    body += f'<path transform="translate(258 70) scale(4.4)" fill="{PURPLE}" d="{MARK}"/>'
    card("stats.svg", 404, 214, "Stats: " + ", ".join(f"{label} {n}" for label, n in rows), body)


def main():
    user = api(f"users/{USER}")
    repos = [r for r in api(f"users/{USER}/repos?per_page=100") if not r["fork"]]
    days = parse_calendar(fetch(f"https://github.com/users/{USER}/contributions"))

    commits, total_commits = [], 0
    for page in range(1, 11):  # shortcut: search returns 1,000 commits at most, switch to GraphQL past that
        found = api(f"search/commits?q=author:{USER}&per_page=100&page={page}")
        total_commits = found["total_count"]
        commits += found["items"]
        if len(commits) >= total_commits or not found["items"]:
            break
    prs, issues = (api(f"search/issues?q=author:{USER}+type:{t}&per_page=1")["total_count"] for t in ("pr", "issue"))

    per_repo = collections.Counter(c["repository"]["full_name"] for c in commits)
    language = {r["full_name"]: r["language"] for r in repos}
    for name in per_repo:
        if name not in language:
            language[name] = api(f"repos/{name}")["language"]
    by_repo = collections.Counter(r["language"] for r in repos if r["language"])
    by_commit = collections.Counter()
    for name, n in per_repo.items():
        if language[name]:
            by_commit[language[name]] += n

    stars = sum(r["stargazers_count"] for r in repos)
    (ASSETS / "cards").mkdir(exist_ok=True)
    profile(user, days)
    donut("languages-by-repo.svg", "Top languages by repo", by_repo)
    donut("languages-by-commit.svg", "Top languages by commit", by_commit)
    hours([c["commit"]["author"]["date"] for c in commits])
    stats([("Total stars", stars), ("Total commits", total_commits), ("Total PRs", prs),
           ("Total issues", issues), ("Contributed to", len(per_repo))])


def check():
    cells = "".join(f'<td data-date="2026-{i:03}" id="d{i}"></td><tool-tip for="d{i}">{"No" if i else "1,204"} contributions</tool-tip>' for i in range(300))
    assert sum(parse_calendar(cells).values()) == 1204


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
