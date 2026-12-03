def generate_report(results):
    print("NUMERIC TYPE ANALYSIS (Tree-sitter + DSL Lark)")
    print("=" * 100)
    for i, r in enumerate(results, 1):
        ln = "baris %-3d" % r["line"] if r["line"] else "         "
        print("%2d. %-6s %s  %-52s %s" % (i, r["status"], ln, r["rule"], r["detail"]))
    print("=" * 100)
    n = len(results)
    p = sum(1 for r in results if r["status"] == "PASS")
    f = sum(1 for r in results if r["status"] == "FAIL")
    e = sum(1 for r in results if r["status"] == "ERROR")
    print("Passed: %d/%d   FAIL: %d   ERROR: %d" % (p, n, f, e))
