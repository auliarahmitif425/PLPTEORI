# MANAGEMENT - Latihan Semantic Analysis

Satu folder untuk semua jawaban. Jalankan semua perintah dari dalam folder ini.

| Jawaban | File / perintah |
|---|---|
| No. 1 Parse tree Tree-sitter | `python parse_tree.py` |
| No. 3 Code analyzer | `python -m pyflakes simple_order_management.py` dan `python -m mypy simple_order_management.py --check-untyped-defs` |
| No. 4 DSL EBNF + Lark | `python main.py` |

Instalasi: `pip install -r requirements.txt` (tambahkan `pyflakes mypy` untuk No. 3).

Struktur No. 4: `treesitter/` (parse dan ekstraksi CST), `dsl/` (grammar.lark, parser Lark, interpreter, evaluator), `rules/numeric.dsl` (aturan), `reports/` (laporan).
`main.py` membaca `simple_order_management.py` di folder ini. File lain bisa diberikan sebagai argumen: `python main.py <file.py> <aturan.dsl>`.
