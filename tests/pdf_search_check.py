from agent.tools.pdf import _has

results = []


def check(word: str, text: str, expected: bool):
    ok = _has(word, text) == expected
    results.append(ok)
    verb = "finds" if expected else "does not find"
    print(f"{'OK  ' if ok else 'FAIL'} {word!r} {verb} {text!r}")


def main():
    # singular and plural match in both directions
    check("hubs", "hub centrality", True)
    check("hub", "many hubs", True)
    check("authorities", "authority centrality", True)
    check("authority", "many authorities", True)
    check("classes", "a class of graphs", True)
    check("class", "two classes", True)
    check("nodes", "each node", True)
    check("movies", "one movie", True)

    # words that must not be shortened or widened
    check("class", "a clasp", False)
    check("gas", "ga", False)
    check("key", "keies", False)
    check("hubs", "nothing here", False)

    failed = results.count(False)
    print(f"\n{'All passed' if failed == 0 else f'{failed} FAILED'}")


if __name__ == "__main__":
    main()
