#!/usr/bin/env python3
"""
Generate PERSPECTIVE.md from root index.html so AI agents and non-browser readers
get the complete text, tables, and live-sim links of the Open Perspective.
Adapted from CorelliaLab/five_fields/tools/page_to_md.py.
"""
from html.parser import HTMLParser
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
OUT = ROOT / "PERSPECTIVE.md"
VOID = {"meta", "link", "br", "hr", "img", "input", "source", "area", "base", "col", "embed", "param", "track", "wbr"}
SKIP = {"script", "style", "svg", "nav", "button"}


class Node:
    def __init__(self, tag, attrs, parent=None):
        self.tag, self.attrs, self.parent, self.kids = tag, dict(attrs), parent, []

    def cls(self):
        return (self.attrs.get("class") or "").split()


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root", {})
        self.cur = self.root
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            a = dict(attrs)
            if a.get("name", "").startswith("op:"):
                self.meta[a["name"][3:]] = a.get("content", "")
        n = Node(tag, attrs, self.cur)
        self.cur.kids.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.kids.append(data)


def find(n, pred):
    if isinstance(n, str):
        return None
    if pred(n):
        return n
    for k in n.kids:
        r = find(k, pred)
        if r:
            return r
    return None


class MD:
    def __init__(self, site, repo):
        self.site, self.repo = site.rstrip("/") + "/", repo.rstrip("/")

    def href(self, h):
        if not h:
            return ""
        if h.startswith("#"):
            return self.site + h
        if re.match(r"^[a-z]+:", h):
            return h
        return self.site + h

    def inline(self, n):
        if isinstance(n, str):
            return re.sub(r"\s+", " ", n)
        t, c = n.tag, n.cls()
        if t in SKIP:
            return ""
        inner = "".join(self.inline(k) for k in n.kids)
        if t in ("b", "strong"):
            return f"**{inner.strip()}**" if inner.strip() else ""
        if t in ("em", "i"):
            return f"*{inner.strip()}*" if inner.strip() else ""
        if t == "code":
            return f"`{inner}`"
        if t == "br":
            return "  \n"
        if t == "sup" and "cite" in c:
            return inner
        if t == "sub":
            return "_" + inner
        if t == "a":
            h = n.attrs.get("href", "")
            if h.startswith("#ref-"):
                return inner
            return f"[{inner.strip()}]({self.href(h)})"
        return inner

    def table(self, n):
        rows = []

        def walk(x):
            if isinstance(x, str):
                return
            if x.tag == "tr":
                rows.append([
                    self.inline(c).strip().replace("|", "\\|")
                    for c in x.kids
                    if not isinstance(c, str) and c.tag in ("td", "th")
                ])
            else:
                for k in x.kids:
                    walk(k)

        walk(n)
        if not rows:
            return ""
        w = max(len(r) for r in rows)
        rows = [r + [""] * (w - len(r)) for r in rows]
        out = ["| " + " | ".join(rows[0]) + " |", "|" + " --- |" * w] + [
            "| " + " | ".join(r) + " |" for r in rows[1:]
        ]
        return "\n".join(out)

    def lst(self, n, depth=0):
        out, i = [], 1
        for k in n.kids:
            if isinstance(k, str) or k.tag != "li":
                continue
            sub = [x for x in k.kids if not isinstance(x, str) and x.tag in ("ul", "ol")]
            text = "".join(
                self.inline(x) for x in k.kids if not (not isinstance(x, str) and x.tag in ("ul", "ol"))
            ).strip()
            mark = f"{i}." if n.tag == "ol" else "-"
            out.append("  " * depth + f"{mark} {text}")
            i += 1
            for s in sub:
                out.append(self.lst(s, depth + 1))
        return "\n".join(out)

    def raw_text(self, n):
        if isinstance(n, str):
            return n
        if n.tag in SKIP:
            return ""
        return "".join(self.raw_text(k) for k in n.kids)

    def block(self, n):
        if isinstance(n, str):
            t = re.sub(r"\s+", " ", n).strip()
            return [t] if t else []
        t, c = n.tag, n.cls()
        nid = n.attrs.get("id", "")
        if t in SKIP or "sim-key" in c or "diag-key" in c or nid in ("video-error-banner", "blindfold-hint"):
            return []
        if t == "pre":
            lang = "bibtex" if nid == "bibtex-source" else ""
            body = self.raw_text(n).strip("\n")
            return [f"```{lang}\n{body}\n```"] if body else []
        if t == "section" and nid.startswith("layer-"):
            label_map = {
                "layer-surface": "Depth 01 / Surface — Visual Abstract",
                "layer-verification": "Depth 02 / Verification — Kill Criteria & Audits",
                "layer-formalism": "Depth 03 / Formalism — Architecture, Ablations & Lineage",
            }
            hdr = label_map.get(nid, nid)
            out = [f"---\n\n## {hdr}"]
            for k in n.kids:
                out += self.block(k)
            return out
        if t in ("h1", "h2", "h3", "h4"):
            return ["#" * int(t[1]) + " " + self.inline(n).strip()]
        if t in ("p", "footer"):
            s = self.inline(n).strip()
            if "sub" in c:
                s = f"**{s}**"
            if "sub2" in c or "note" in c:
                s = f"*{s}*" if s else s
            return [s] if s else []
        if t in ("ul", "ol"):
            return [self.lst(n)]
        if t == "table":
            return [self.table(n)]
        if "buttons" in c:
            links = [self.inline(k).strip() for k in n.kids if not isinstance(k, str) and k.tag == "a"]
            return [" | ".join(links)] if links else []
        if "lab-grid" in c:
            items = []
            for k in n.kids:
                if not isinstance(k, str) and k.tag == "a":
                    h = self.href(k.attrs.get("href", ""))
                    title_el = find(k, lambda x: x.tag == "h4")
                    p_el = find(k, lambda x: x.tag == "p")
                    ttl = self.inline(title_el).strip() if title_el else h
                    desc = self.inline(p_el).strip() if p_el else ""
                    items.append(f"- **[{ttl}]({h})** — {desc}")
            return ["\n".join(items)] if items else []
        if "sim" in c and nid:
            sid, src = nid, (n.attrs.get("data-src") or "").split()
            files = ", ".join(f"[`{f}`]({self.repo}/blob/main/{f})" for f in src)
            return [f"> **Live simulation** (runs in the browser, not in this file): [open it]({self.site}#{sid}). Source: {files}."]
        if t == "details":
            out = []
            for k in n.kids:
                if not isinstance(k, str) and k.tag == "summary":
                    out.append(f"**▸ {self.inline(k).strip()}**")
                else:
                    out += self.block(k)
            return out
        if t == "figure":
            out = []
            for k in n.kids:
                if not isinstance(k, str) and k.tag == "figcaption":
                    out.append(self.inline(k).strip())
                else:
                    out += self.block(k)
            return out
        if t == "div" and ("cell" in c or "abstract" in c or "status" in c or "meta" in c):
            out, tag = [], None
            for k in n.kids:
                if not isinstance(k, str) and "tag" in k.cls():
                    tag = self.inline(k).strip()
                    continue
            body = []
            for k in n.kids:
                if not isinstance(k, str) and "tag" in k.cls():
                    continue
                body += (
                    self.block(k)
                    if not isinstance(k, str) and k.tag in ("ul", "ol", "p", "table", "div", "details")
                    else [self.inline(k)]
                )
            merged, buf = [], ""
            for b in body:
                if b is None:
                    continue
                if (b.startswith(("-", "1.", "|", "**▸", ">", "#")) and "\n" in b) or b.startswith(("- ", "| ", "1. ")):
                    if buf.strip():
                        merged.append(buf.strip())
                        buf = ""
                    merged.append(b)
                else:
                    buf += b
            if buf.strip():
                merged.append(buf.strip())
            if "status" in c:
                return [f"**Status:** {merged[0]}"] if merged else []
            if tag:
                out.append(f"**{tag}**")
            return out + merged
        out = []
        for k in n.kids:
            out += self.block(k)
        return out


def build():
    tr = Tree()
    tr.feed(SRC.read_text(encoding="utf-8"))
    site, repo = tr.meta.get("site", ""), tr.meta.get("repo", "")
    md = MD(site, repo)
    main = find(tr.root, lambda n: n.tag == "main")
    blocks = md.block(main)
    footer = find(tr.root, lambda n: n.tag == "footer")
    if footer:
        f_txt = md.inline(footer).strip()
        if f_txt:
            blocks.append("---\n\n" + f_txt)
    head = (
        f"<!-- Generated from index.html by tools/page_to_md.py. Do not edit by hand: edit index.html and re-run. -->\n\n"
        f"> **For agents and anyone reading without a browser.** This is the full text of the interactive Open Perspective at {site} "
        f"(source: {repo}). All three progressive depth layers (`01 / Surface`, `02 / Verification`, `03 / Formalism`) are extracted below. "
        f"The live simulation runs on the page and is linked with its source files. "
        f"Every benchmark number comes directly from `K2-thru-K5/verify.js` (`K2-thru-K5/benchmark_results.json`), "
        f"`K2_pymunk_port/verify.py`, and `K1_leak_excision/verify.js`.\n"
    )
    text = head + "\n" + "\n\n".join(b for b in blocks if b and b.strip()) + "\n"
    return re.sub(r"\n{3,}", "\n\n", text)


if __name__ == "__main__":
    text = build()
    if "--check" in sys.argv:
        ok = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("PERSPECTIVE.md is up to date" if ok else "PERSPECTIVE.md is out of date: run python3 tools/page_to_md.py")
        sys.exit(0 if ok else 1)
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(text.splitlines())} lines)")
