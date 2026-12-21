import { describe, expect, it } from "vitest";
import { parseUnifiedDiff } from "../lib/diff";

const SAMPLE_DIFF = `diff --git a/app/calc.py b/app/calc.py
index 1111111..2222222 100644
--- a/app/calc.py
+++ b/app/calc.py
@@ -1,3 +1,3 @@
 def add(a, b):
-    return a - b
+    return a + b
 # end
diff --git a/tests/test_calc.py b/tests/test_calc.py
new file mode 100644
--- /dev/null
+++ b/tests/test_calc.py
@@ -0,0 +1,2 @@
+def test_add():
+    assert True
`;

describe("parseUnifiedDiff", () => {
  it("extracts changed files with addition and deletion counts", () => {
    const files = parseUnifiedDiff(SAMPLE_DIFF);
    expect(files).toHaveLength(2);
    expect(files[0].path).toBe("app/calc.py");
    expect(files[0].additions).toBe(1);
    expect(files[0].deletions).toBe(1);
    expect(files[1].path).toBe("tests/test_calc.py");
    expect(files[1].additions).toBe(2);
    expect(files[1].deletions).toBe(0);
  });

  it("returns empty list for blank diff", () => {
    expect(parseUnifiedDiff("   \n")).toEqual([]);
  });

  it("pairs removed and added lines into split change rows", () => {
    const files = parseUnifiedDiff(SAMPLE_DIFF);
    const calc = files[0];
    expect(calc.rows.map((r) => r.type)).toEqual([
      "hunk",
      "context",
      "change",
      "context",
    ]);
    expect(calc.rows[2].oldText).toBe("    return a - b");
    expect(calc.rows[2].newText).toBe("    return a + b");
  });
});
