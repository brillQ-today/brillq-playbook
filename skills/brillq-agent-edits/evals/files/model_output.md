Sure! Here is the fix so that discounts are applied before VAT:

```diff
--- a/pricing.py
+++ b/pricing.py
@@ -14,3 +14,4 @@
 def gross_total(items):
     net = net_total(items)
-    return round(net * (1 + VAT_RATE), 2)
+def gross_total(items, percent=0):
+    net = discount(net_total(items), percent)
+    return round(net * (1 + VAT_RATE), 2)
```

The rest of the file stays the same.
