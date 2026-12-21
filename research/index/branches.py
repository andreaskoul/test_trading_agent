"""Research branch index: classify every remote branch from git and GitHub facts alone, and write
reports/research/BRANCHES.md and BRANCHES.json. Read-only on git; deletes nothing.

    python research/index/branches.py [OUT_DIR]  # needs `git fetch --prune origin` first and an authenticated `gh`
                                                 # OUT_DIR defaults to reports/research (the site build passes _site/research)

Classes (first match wins):
  records      long-lived data branches (fund-data, research-data, research-news-data, runner-heartbeat): never delete
  main         the default branch
  pr_base      the BASE of an open pull request (a stacked PR): deleting it closes that PR, so never archive it
  open_pr      not in main and carried by an open pull request: awaiting the owner's review
  merged       every commit already in main: safe to archive (tag archive/<name>, then delete, only on owner approval)
  superseded   not in main, no open PR, and every commit is contained in another branch that has an open PR
  unmerged     not in main, no open PR, not contained elsewhere: work that no PR carries (the 2026-11 F2 failure mode)
"""
import json
import os
import subprocess
import sys
from datetime import date, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RECORDS = {"fund-data", "research-data", "research-news-data", "runner-heartbeat"}
ACTIVE_DAYS = 14


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, check=True).stdout.strip()


def ancestor(a, b):
    return subprocess.run(["git", "-C", ROOT, "merge-base", "--is-ancestor", a, b]).returncode == 0


def main():
    refs = git("for-each-ref", "refs/remotes/origin", "--format=%(refname:short)|%(committerdate:short)|%(objectname)")
    rows = []
    for line in refs.splitlines():
        name, day, sha = line.split("|")
        b = name.removeprefix("origin/")
        if b == "HEAD" or name == "origin":
            continue
        rows.append(dict(branch=b, last_commit=day, sha=sha[:8]))
    prs = json.loads(subprocess.run(
        ["gh", "pr", "list", "--state", "open", "--limit", "200", "--json", "number,headRefName,baseRefName,title,updatedAt"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    pr_by = {p["headRefName"]: p for p in prs}
    base_of = {}
    for p in prs:
        if p["baseRefName"] != "main":
            base_of.setdefault(p["baseRefName"], []).append(p["number"])
    today = date.today()
    for r in rows:
        b = r["branch"]
        ref = f"origin/{b}"
        r["ahead_of_main"] = int(git("rev-list", "--count", f"origin/main..{ref}"))
        r["days_since_commit"] = (today - date.fromisoformat(r["last_commit"])).days
        if b in RECORDS:
            r["class"] = "records"
        elif b == "main":
            r["class"] = "main"
        elif b in base_of and b not in pr_by:
            r["class"], r["carried_by"] = "pr_base", "base of open PR " + ", ".join(f"#{n}" for n in base_of[b])
        elif b in pr_by:
            r["class"], r["pr"], r["pr_title"] = "open_pr", pr_by[b]["number"], pr_by[b]["title"][:90]
        elif r["ahead_of_main"] == 0:
            r["class"] = "merged"
        else:
            r["class"] = "unmerged"
    carriers = [r for r in rows if r["class"] == "open_pr"]
    for r in rows:
        if r["class"] != "unmerged":
            continue
        for c in carriers:
            if ancestor(f"origin/{r['branch']}", f"origin/{c['branch']}"):
                r["class"], r["carried_by"] = "superseded", f"{c['branch']} (PR #{c['pr']})"
                break
    # content check: does every file an unmerged branch changes exist, byte-identical, in main or an open-PR branch?
    tips = ["origin/main"] + [f"origin/{c['branch']}" for c in carriers]
    blobs = {}
    for t in tips:
        for line in git("ls-tree", "-r", t).splitlines():
            meta, path = line.split("\t", 1)
            blobs.setdefault(path, set()).add(meta.split()[2])
    for r in rows:
        if r["class"] != "unmerged":
            continue
        ref = f"origin/{r['branch']}"
        changed = [p for p in git("diff", "--name-only", f"origin/main...{ref}").splitlines() if p]
        here = {}
        for line in git("ls-tree", "-r", ref, "--", *changed).splitlines() if changed else []:
            meta, path = line.split("\t", 1)
            here[path] = meta.split()[2]
        unique = sorted(p for p, b in here.items() if b not in blobs.get(p, set()))
        r["files_changed"], r["files_unique"] = len(changed), len(unique)
        r["unique_sample"] = unique[:6]
        if changed and not unique:
            r["class"], r["carried_by"] = "superseded", "content: every changed file exists in main or an open PR"
    for r in rows:
        r["active"] = r["days_since_commit"] <= ACTIVE_DAYS and r["class"] not in ("merged", "main")
        if b_ := base_of.get(r["branch"]):
            r["base_of_open_pr"] = b_
    order = ["records", "main", "pr_base", "open_pr", "unmerged", "superseded", "merged"]
    rows.sort(key=lambda r: (order.index(r["class"]), r["days_since_commit"], r["branch"]))
    counts = {k: sum(r["class"] == k for r in rows) for k in order}
    out = dict(generated_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"), main=git("rev-parse", "--short", "origin/main"),
               counts=counts, branches=rows)
    dest = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "reports", "research")
    os.makedirs(dest, exist_ok=True)
    with open(os.path.join(dest, "BRANCHES.json"), "w") as f:
        json.dump(out, f, indent=1)
    md = [f"# Research branch index · generated {out['generated_utc'][:10]} from `main` {out['main']}", "",
          "Regenerate with `python research/index/branches.py` after `git fetch --prune origin`. Read-only: nothing is "
          "deleted. `merged` branches can be archived (tag `archive/<name>`, then delete) only on the owner's approval; "
          "`unmerged` branches hold work no pull request carries and need a decision.", "",
          "| class | branches |", "|---|---:|"] + [f"| {k} | {v} |" for k, v in counts.items()] + [""]
    titles = {"records": "Records (never delete)", "main": "Main", "pr_base": "Base of an open stacked PR (never archive)", "open_pr": "Awaiting owner review (open PR)",
              "unmerged": "Unmerged, no PR carries them (decide: open a PR, or archive)",
              "superseded": "Superseded (contained in a branch with an open PR)", "merged": "Merged into main (archivable)"}
    for k in order:
        sel = [r for r in rows if r["class"] == k]
        if not sel:
            continue
        md += [f"## {titles[k]} · {len(sel)}", "", "| branch | last commit | ahead of main | note |", "|---|---|---:|---|"]
        for r in sel:
            note = (f"PR #{r['pr']}: {r['pr_title']}" if k == "open_pr" else r.get("carried_by", ""))
            if k == "unmerged":
                note = (f"{r['files_unique']} of {r['files_changed']} changed files exist nowhere else, e.g. "
                        + ", ".join(f"`{p}`" for p in r["unique_sample"][:3]))
            md.append(f"| `{r['branch']}` | {r['last_commit']} | {r['ahead_of_main']} | {note} |")
        md.append("")
    with open(os.path.join(dest, "BRANCHES.md"), "w") as f:
        f.write("\n".join(md))
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
