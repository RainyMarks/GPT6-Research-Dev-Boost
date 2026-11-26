"""Prose statistics for the abstract and introduction of an English paper draft.

Usage: python -X utf8 prose_stats.py <main.tex | draft.md | draft.txt> [more files]

For a .tex file it reads the abstract (\\abstract{...} as in the MDPI class, or the abstract
environment) and the section titled Introduction; for any other file it reads the whole text
as one block. For each block it prints the word and sentence counts, the mean and longest
sentence length, short sentences, numbers, logical connectors per 100 words, hedges, sentences
that end in a participial clause (", making ..."), and dashes, next to the range observed in
the abstracts and introductions of 55 CVPR/ICCV/NeurIPS award papers (2021-2025), as reported
by the Best-Paper-Writing-Skill project (CC BY 4.0). Values above the 90th percentile of those
papers are flagged with "check". The counts are heuristics: they point to sentences worth
rereading and are not a score.
"""
import re
import sys
from pathlib import Path

# median / 90th percentile of the award papers; sentence length is the mean
REF = {
    "abstract": {"words": (174, 219), "numbers": (1, 5.6), "connectors": (0.6, 1.6), "sent_len": (24, 29)},
    "introduction": {"words": (610, 900), "numbers": (4, 14.6), "connectors": (0.9, 1.4), "sent_len": (23, 29)},
}
CONNECTORS = ["however", "therefore", "thus", "moreover", "yet", "whereas", "in contrast", "instead",
              "specifically", "in particular", "as such", "importantly", "finally", "furthermore",
              "hence", "consequently", "nevertheless", "additionally"]
HEDGES = ["may", "might", "could", "likely", "suggest", "suggests", "possibly", "potentially"]
TAIL = re.compile(r",\s+(making|enabling|allowing|leading|resulting|bringing|extending|yielding|providing)\b[^.]*$")


def blocks(path):
    text = Path(path).read_text(encoding="utf-8")
    if not path.endswith(".tex"):
        return {"text": text}
    out = {}
    m = re.search(r"\\abstract\{(.*?)\}\s*\n", text, re.S) or re.search(
        r"\\begin\{abstract\}(.*?)\\end\{abstract\}", text, re.S)
    if m:
        out["abstract"] = m.group(1)
    m = re.search(r"\\section\*?\{Introduction\}(.*?)(?=\\section\*?\{|\Z)", text, re.S)
    if m:
        out["introduction"] = m.group(1)
    return out


def clean(s):
    s = re.sub(r"(?<!\\)%.*", "", s)
    s = re.sub(r"\\begin\{(figure|table)\*?\}.*?\\end\{\1\*?\}", " ", s, flags=re.S)
    s = re.sub(r"\\(cite[tp]?|ref|cref|Cref|label|eqref)\{[^}]*\}", "", s)
    s = re.sub(r"\\(begin|end)\{(itemize|enumerate)\}(\[[^]]*\])?", "", s)
    s = s.replace("\\item", " ").replace("~", " ").replace("\\,", " ").replace("\\%", "%")
    s = re.sub(r"\\(textbf|emph|textit|mathrm)\{([^}]*)\}", r"\2", s)
    s = re.sub(r"\$([^$]*)\$", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def report(name, raw):
    text = clean(raw)
    words = [w for w in text.split() if re.search(r"[A-Za-z0-9]", w)]
    sents = [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\\])", text) if len(s.split()) > 2]
    if not words or not sents:
        print(f"[{name}] empty")
        return
    nums = re.findall(r"(?<![A-Za-z/\d.])[+-]?\d+(?:\.\d+)?(?:\s*(?:--|–)\s*\d+(?:\.\d+)?)?(?![\d/])", text)
    low = " " + text.lower() + " "
    conn = sum(len(re.findall(r"\b" + c + r"\b", low)) for c in CONNECTORS)
    hedges = sum(len(re.findall(r"\b" + h + r"\b", low)) for h in HEDGES)
    tails = [s for s in sents if TAIL.search(s.rstrip("."))]
    dashes = raw.count("---") + raw.count("—") + len(re.findall(r"\s--\s", raw))
    lens = [len(s.split()) for s in sents]
    short = sum(1 for n in lens if n <= 12)
    runs = max((len(r) for r in re.findall(r"S+", "".join("S" if n <= 12 else "L" for n in lens))), default=0)
    ref = REF.get(name)

    def flag(key, value):
        if not ref:
            return ""
        med, p90 = ref[key]
        return f"  (award median {med}, p90 {p90}){'  check' if value > p90 else ''}"

    mean = sum(lens) / len(lens)
    print(f"[{name}]")
    print(f"  words {len(words)}{flag('words', len(words))}")
    print(f"  sentences {len(sents)}, mean length {mean:.1f}{flag('sent_len', mean)}, longest {max(lens)}")
    print(f"  short sentences (<=12 words) {short}, longest run of short sentences {runs}"
          f"{'  check' if runs >= 3 else ''}")
    print(f"  numbers {len(nums)}{flag('numbers', len(nums))}")
    print(f"  logical connectors {conn} = {100 * conn / len(words):.2f} per 100 words"
          f"{flag('connectors', 100 * conn / len(words))}")
    print(f"  hedges {hedges}, participial tails {len(tails)}, dashes {dashes}"
          f"{'  check' if tails or dashes else ''}")
    for s in sents:
        if len(s.split()) > 35:
            print(f"  long sentence ({len(s.split())} words): {s[:100]}...")
    for s in tails:
        print(f"  participial tail: ...{s[-90:]}")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for path in sys.argv[1:]:
        found = blocks(path)
        if not found:
            print(f"{path}: no abstract or introduction found")
        for name, raw in found.items():
            print(f"{path}")
            report(name, raw)


if __name__ == "__main__":
    main()
