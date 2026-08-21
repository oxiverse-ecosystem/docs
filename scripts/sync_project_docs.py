#!/usr/bin/env python3
"""
sync_project_docs.py — Sync Oxiverse project docs into the Fumadocs site.

Source of truth: each project's repo docs (enumerated in PROJECTS below).
Target: C:/Users/Likhith/Documents/Projects/docs/content/docs/<slug>/

Behavior:
- Copies enumerated source .md files into the site as .mdx with frontmatter
  (title + description derived from the source H1 / first paragraph).
- Idempotent: rewrites a page only if its transformed content changed (hash).
- Regenerates each project's meta.json from the curated page order.
- Merges project slugs into content/docs/meta.json (top-level sidebar order)
  WITHOUT removing existing entries.
- Optionally smoke-tests rendering with `npm run dev` (--verify).

Does NOT touch content/docs/index.mdx (seeded manually) or app/lib code.
Does NOT push — the site repo currently has no remote.

Run:
  python scripts/sync_project_docs.py [--root DIR] [--verify] [--dry]
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

DOCS_ROOT_DEFAULT = r"C:/Users/Likhith/Documents/Projects/docs"
PROJECTS_BASE = r"C:/Users/Likhith/Documents/Projects"

# (source relative path under project base, target slug)
PROJECTS = {
    "intentforge": {
        "base": os.path.join(PROJECTS_BASE, "intentforge"),
        "pages": [
            ("README.md", "index"),
            ("API_REFERENCE.md", "api-reference"),
        ],
    },
    "ravana": {
        "base": os.path.join(PROJECTS_BASE, "ravana", "docs"),
        "pages": [
            ("README.md", "index"),
            ("ARCHITECTURE.md", "architecture"),
            ("API_REFERENCE.md", "api-reference"),
            ("GETTING_STARTED.md", "getting-started"),
            ("DEVELOPMENT.md", "development"),
            ("TESTING.md", "testing"),
            ("FAQ.md", "faq"),
            ("CONCEPTS.md", "concepts"),
            ("MODULES.md", "modules"),
            ("TRAINING.md", "training"),
            ("WHICH_ARCHITECTURE.md", "which-architecture"),
            ("BENCHMARKS.md", "benchmarks"),
            ("STANCE_REVERSAL.md", "stance-reversal"),
            ("CAPABILITY_META_IDENTITY.md", "capability-meta-identity"),
            ("CAPABILITY_POSSESSION_ATTRIBUTE_MINING.md", "capability-possession-attribute-mining"),
            ("CAPABILITY_OBJECT_DISAMBIGUATED_DATE_RECALL.md", "capability-object-disambiguated-date-recall"),
            ("CAPABILITY_DATE_RECALL_PARAPHRASE.md", "capability-date-recall-paraphrase"),
            ("CAPABILITY_DURATION_MINING.md", "capability-duration-mining"),
        ],
    },
}


def norm(text):
    return text.replace("\r\n", "\n").replace("\r", "\n")


def parse_frontmatter(text):
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            block = text[3:end].strip("\n")
            fm = {}
            for line in block.splitlines():
                m = re.match(r"^([A-Za-z0-9_\-]+):\s*(.*)$", line)
                if m:
                    fm[m.group(1).lower()] = m.group(2).strip().strip('"').strip("'")
            return fm, text[end + 4:]
    return {}, text


def strip_md(text):
    # Frontmatter `description` is rendered as PLAIN TEXT by Fumadocs/MDX, not
    # markdown. Source blurbs often contain **bold** / `code` / links — strip
    # them so the page subtitle doesn't show literal asterisks/backticks.
    t = text
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)        # **bold**
    t = re.sub(r"\*(.+?)\*", r"\1", t)            # *em*
    t = re.sub(r"`(.+?)`", r"\1", t)             # `code`
    t = re.sub(r"\[(.+?)\]\([^)]*\)", r"\1", t)  # [label](url)
    t = re.sub(r"<[^>]+>", "", t)                 # stray html
    return re.sub(r"\s+", " ", t).strip()


def derive_meta(body):
    title = None
    m = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
    if m:
        title = m.group(1).strip()
    desc = ""
    lines = body.splitlines()
    i = 0
    for idx, ln in enumerate(lines):
        if re.match(r"^#\s+", ln):
            i = idx + 1
            break
    buf = []
    for ln in lines[i:]:
        s = ln.strip()
        if s == "":
            if buf:
                break
            continue
        if s.startswith("#") or s.startswith("```") or s.startswith(">"):
            if buf:
                break
            continue
        buf.append(s)
        if len(" ".join(buf)) > 160:
            break
    desc = strip_md(" ".join(buf))[:160].strip()
    return title, desc


# Languages Shiki (fumadocs highlighter) is guaranteed to have bundled.
# Anything else is rewritten to `text` so the build never 500s.
SAFE_LANGS = {
    "bash", "sh", "shell", "zsh", "json", "jsonc", "js", "javascript", "jsx",
    "ts", "typescript", "tsx", "python", "py", "text", "plaintext", "md",
    "markdown", "yaml", "yml", "xml", "html", "css", "scss", "diff", "sql",
    "go", "rust", "c", "cpp", "toml",
}
# Explicit renames for common-but-unsupported fences.
RENAME_LANG = {"env": "bash", "mdx": "text", "mermaid": "text", "dotenv": "bash"}


def normalize_fences(body):
    # Allow leading indentation: docs sometimes indent code fences inside lists.
    fence = re.compile(r"^(?P<indent>[ \t]*)(```)([A-Za-z0-9_+#.\-]*)\s*$", re.MULTILINE)

    def repl(m):
        indent, pre, lang = m.group("indent"), m.group(2), m.group(3).lower()
        if lang == "":
            return m.group(0)
        if lang in RENAME_LANG:
            lang = RENAME_LANG[lang]
        if lang not in SAFE_LANGS:
            lang = "text"
        return f"{indent}{pre}{lang}"

    return fence.sub(repl, body)


def escape_braces(body):
    # In MDX, `{...}` is a JSX expression. Source docs use bare braces in
    # ASCII diagrams / tables (e.g. "{ goal: ... }"), which crashes the build.
    # Escape unescaped braces ONLY outside fenced code blocks (fences keep
    # their content literal).
    lines = body.split("\n")
    out = []
    in_fence = False
    fence_re = re.compile(r"^\s*```")
    for ln in lines:
        if fence_re.match(ln):
            in_fence = not in_fence
            out.append(ln)
            continue
        if in_fence:
            out.append(ln)
            continue
        ln = re.sub(r"(?<!\\)\{", "\\{", ln)
        ln = re.sub(r"(?<!\\)\}", "\\}", ln)
        out.append(ln)
    return "\n".join(out)


def fix_blockquote_breaks(body):
    # MDX/Markdown merges consecutive `>` blockquote lines into ONE paragraph,
    # collapsing "**Label:** value" API-metadata blocks into an unreadable blob.
    # Insert a hard <br/> between consecutive blockquote content lines so each
    # renders on its own line. Raw HTML passes through MDX unchanged.
    lines = body.split("\n")
    out = []
    prev_was_bq = False
    bq_re = re.compile(r"^\s*>\s?")
    for ln in lines:
        is_bq = bool(bq_re.match(ln)) and not ln.strip().startswith("```")
        if is_bq and prev_was_bq:
            # previous line was a blockquote line -> add a break before this one
            out.append("<br/>")
        out.append(ln)
        prev_was_bq = is_bq
    return "\n".join(out)


def build_mdx(src_path):
    raw = norm(src_path.read_text(encoding="utf-8", errors="replace"))
    fm, body = parse_frontmatter(raw)
    body = normalize_fences(body)
    body = escape_braces(body)
    body = fix_blockquote_breaks(body)
    title, desc = derive_meta(body)
    if fm.get("title"):
        title = fm["title"]
    if not title:
        title = src_path.stem
    if fm.get("description"):
        desc = fm["description"]
    if not desc:
        desc = f"Documentation for {title}."
    title_q = json.dumps(title)
    desc_q = json.dumps(desc)
    front = f"---\ntitle: {title_q}\ndescription: {desc_q}\n---\n\n"
    return front + body.lstrip("\n"), title


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def verify(root):
    print("=== VERIFY (dev server smoke) ===")
    # npm is resolved via the shell so the child inherits PATH that has nodejs.
    proc = subprocess.Popen(
        "npm run dev",
        cwd=str(root),
        shell=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(8)
    port = None
    for p in (3000, 3002, 3001, 3003):
        try:
            urllib.request.urlopen(f"http://localhost:{p}/docs", timeout=3)
            port = p
            break
        except Exception:
            continue
    if not port:
        print(" ! dev server not reachable within timeout; skipping smoke test")
        try:
            proc.terminate()
        except Exception:
            pass
        return
    paths = ["/docs"] + [f"/docs/{s}" for s in PROJECTS]
    ok = 0
    for p in paths:
        try:
            code = urllib.request.urlopen(f"http://localhost:{port}{p}", timeout=10).status
        except Exception:
            code = "ERR"
        print(f"   {p} -> {code}")
        if code == 200:
            ok += 1
    try:
        proc.terminate()
    except Exception:
        pass
    print(f"smoke: {ok}/{len(paths)} routes 200")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=DOCS_ROOT_DEFAULT)
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    root = Path(args.root)
    content = root / "content" / "docs"
    changes = []
    errors = []

    for slug, cfg in PROJECTS.items():
        base = Path(cfg["base"])
        dest_dir = content / slug
        if not base.exists():
            errors.append(f"source missing: {base}")
            continue
        dest_dir.mkdir(parents=True, exist_ok=True)
        slugs = []
        for rel, target in cfg["pages"]:
            src = base / rel
            if not src.exists():
                errors.append(f"missing {slug}/{rel}")
                continue
            try:
                out, _title = build_mdx(src)
            except Exception as e:
                errors.append(f"parse fail {slug}/{rel}: {e}")
                continue
            dest = dest_dir / f"{target}.mdx"
            slugs.append(target)
            existed = dest.exists()
            if existed and sha(dest.read_text(encoding="utf-8")) == sha(out):
                continue
            if args.dry:
                changes.append(f"[dry] would write {slug}/{target}.mdx")
            else:
                dest.write_text(out, encoding="utf-8")
                changes.append(f"wrote {slug}/{target}.mdx ({'updated' if existed else 'new'})")
        meta = {"pages": slugs}
        meta_txt = json.dumps(meta, indent=2) + "\n"
        meta_path = dest_dir / "meta.json"
        if not (meta_path.exists() and sha(meta_path.read_text(encoding="utf-8")) == sha(meta_txt)):
            if args.dry:
                changes.append(f"[dry] would write {slug}/meta.json")
            else:
                meta_path.write_text(meta_txt, encoding="utf-8")
                changes.append(f"wrote {slug}/meta.json")

    top = content / "meta.json"
    if top.exists():
        try:
            data = json.loads(top.read_text(encoding="utf-8"))
            pages = data.get("pages", [])
            added = False
            for slug in PROJECTS:
                if slug not in pages:
                    pages.append(slug)
                    added = True
            if added:
                data["pages"] = pages
                if args.dry:
                    changes.append("[dry] would update content/docs/meta.json")
                else:
                    top.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
                    changes.append("updated content/docs/meta.json (added slugs)")
        except Exception as e:
            errors.append(f"top meta parse: {e}")

    print("=== SYNC SUMMARY ===")
    for c in changes:
        print(" -", c)
    for e in errors:
        print(" ! ERROR:", e)
    print(f"changes={len(changes)} errors={len(errors)}")

    if args.verify and not args.dry:
        verify(root)

    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
