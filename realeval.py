"""What the rule "no proposal without evidence when the reviewer rejects it" does to proposals made on
real customer content and labelled by hand. No model is called: the stored proposals are replayed.

    python3 realeval.py out/real-labels-1dec.json

The labels file is customer content and stays in out/ (git-ignored). Each item says what the reviewer
agent answered (true, false or null), what the old target said before ("was", empty when no earlier
version knows it), the old file's name when it was known (empty for a GUID only), the link's own
text, the proposed target's title and text, and a label: Right, Wrong or Can't tell. It fails when
the rule would hide a proposal labelled Right."""
import collections
import json
import sys

import refcheck
import refheal

LABELS = ("Right", "Wrong", "Can't tell")


def hidden(item):
    """The rule of heal_one (refheal.has_evidence), on what the stored proposal says."""
    if item["reviewer"] is not False:
        return False
    if item.get("was") or (item.get("old_name") and refcheck.is_dita_path(item["old_name"])):
        return False    # a picture's old name is not evidence (refheal.readable_old_name)
    target = " ".join(filter(None, [item.get("target_title"), item.get("target_text")]))
    return not refheal._says(item.get("link_text") or "", target)


def right_share(counts):
    decided = counts["Right"] + counts["Wrong"]
    return "%d of %d (%.0f%%)" % (counts["Right"], decided, 100.0 * counts["Right"] / decided) if decided else "none decided"


def main(path):
    data = json.load(open(path))
    items = data["items"]
    before = collections.Counter(item["label"] for item in items)
    shown = collections.Counter(item["label"] for item in items if not hidden(item))
    gone = collections.Counter(item["label"] for item in items if hidden(item))
    by = sorted({item.get("labelled_by", "?") for item in items})
    print("%d proposals, labelled by %s" % (len(items), ", ".join(by)))
    print("%-22s %s" % ("", "  ".join("%-10s" % label for label in LABELS)))
    for name, counts in (("shown before", before), ("shown with the rule", shown), ("hidden by the rule", gone)):
        print("%-22s %s" % (name, "  ".join("%-10d" % counts[label] for label in LABELS)))
    print("right, of those decided: before %s; with the rule %s" % (right_share(before), right_share(shown)))
    if gone["Right"]:
        print("FAIL: the rule hides %d proposal(s) labelled Right" % gone["Right"])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "out/real-labels-1dec.json"))
