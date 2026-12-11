# Counts mismatches that are equal once 嘗周臺裏 are folded to 嚐週台裡.
import csv, sys
F = str.maketrans("嘗周臺裏", "嚐週台裡")
rows = csv.DictReader(open(sys.argv[1], encoding='utf-8'), delimiter='\t')
print(sum(1 for r in rows if r['got'].translate(F) == r['# expected'].translate(F)))
