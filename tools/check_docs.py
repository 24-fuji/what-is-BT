#!/usr/bin/env python3
"""ドキュメントの点検。リポジトリのどこからでも実行できる。

  python3 tools/check_docs.py
      リンク、見出しへのリンク、画像、コードの囲み、太字の崩れ、使われていない画像を調べる。

  python3 tools/check_docs.py --btcpp DIR --btros2 DIR
      さらに「出典:」の付いたコードが、手元のソースの同じ行と一致するかを調べる。
      DIR は BehaviorTree.CPP / BehaviorTree.ROS2 を取得したフォルダー。
"""
import argparse
import os
import re
import sys
import textwrap
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FENCE = re.compile(r"^( *)```.*?^\1``` *$", re.S | re.M)
QUOTE = re.compile(
    r"出典: \[`[^`]+` L\d+–L\d+\]\(https://github\.com/BehaviorTree/"
    r"(BehaviorTree\.(?:CPP|ROS2))/blob/[^/]+/([^#)]+)#L(\d+)-L(\d+)\)\n\n```\w*\n(.*?)\n```",
    re.S,
)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def blank_code(text):
    """コードの部分を、行数を変えずに消す。"""
    return FENCE.sub(lambda m: "\n" * m.group(0).count("\n"), text)


def slug(heading):
    heading = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    heading = re.sub(r"[`*]", "", heading).strip().lower()
    return re.sub(r"[^\w\- ]", "", heading).replace(" ", "-")


def bold_errors(line):
    """GitHub で太字にならない ** を探す(日本語の括弧の隣で起きやすい)。"""
    punct = lambda c: unicodedata.category(c)[0] in "PS"
    line = " " + re.sub(r"`[^`]*`", lambda m: "`" + "x" * (len(m.group(0)) - 2) + "`", line) + " "
    for i, m in enumerate(re.finditer(r"\*\*", line)):
        before, after = line[m.start() - 1], line[m.end()]
        opens = not after.isspace() and (not punct(after) or before.isspace() or punct(before))
        closes = not before.isspace() and (not punct(before) or after.isspace() or punct(after))
        if not (opens if i % 2 == 0 else closes):
            yield line[max(0, m.start() - 20) : m.end() + 10].strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--btcpp")
    ap.add_argument("--btros2")
    args = ap.parse_args()
    sources = {"BehaviorTree.CPP": args.btcpp, "BehaviorTree.ROS2": args.btros2}

    pages = {}
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in (".git", "build", "install", "log")]
        for f in files:
            if f.endswith(".md"):
                pages[os.path.join(d, f)] = read(os.path.join(d, f))
    anchors = {p: {slug(h) for h in re.findall(r"^#+ (.*)$", blank_code(t), re.M)} for p, t in pages.items()}

    problems, used, links, quotes = [], set(), 0, 0
    for path, text in sorted(pages.items()):
        name = os.path.relpath(path, ROOT)
        if len(re.findall(r"^ *(?:> *)?```", text, re.M)) % 2:
            problems.append(f"{name}: ``` の数が合わない")
        body = blank_code(text)
        for n, line in enumerate(body.split("\n"), 1):
            problems += [f"{name}:{n}: 太字が崩れる: {x}" for x in bold_errors(line)]
            for link in re.findall(r"\]\(([^)\s]+)\)", re.sub(r"`[^`]*`", "", line)):
                if re.match(r"[a-z]+:", link):
                    continue
                links += 1
                target, _, anchor = link.partition("#")
                full = os.path.normpath(os.path.join(os.path.dirname(path), target)) if target else path
                used.add(full)
                if not os.path.exists(full):
                    problems.append(f"{name}:{n}: リンク先がない: {link}")
                elif anchor and anchor not in anchors.get(full, ()):
                    problems.append(f"{name}:{n}: 見出しがない: {link}")
        for repo, file, a, b, code in QUOTE.findall(text):
            if not sources[repo]:
                continue
            quotes += 1
            src = os.path.join(sources[repo], file)
            want = read(src).split("\n")[int(a) - 1 : int(b)] if os.path.exists(src) else []
            if textwrap.dedent("\n".join(want)).strip() != textwrap.dedent(code).strip():
                problems.append(f"{name}: 引用がソースと違う: {file} L{a}-L{b}")

    for d, _, files in os.walk(os.path.join(ROOT, "docs", "images")):
        problems += [f"使われていない画像: {os.path.relpath(os.path.join(d, f), ROOT)}" for f in files if os.path.join(d, f) not in used]

    print("\n".join(problems))
    print(f"ページ {len(pages)}、リンク {links}、照合した引用 {quotes}、問題 {len(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
