# sources

`lexicon/`、`engine/` 在 2026-12-11 從 V1（ChiaKey-Lexicon 53ffead）匯出一次，之後由 V2 獨立維護。`tools/make_base.py` 用它們建出詞與讀音的底。

## lexicon/：詞與讀音

每列 `qstring<TAB>word<TAB>weight<TAB>tags`。`weight` 是 V1 的分數，只用在讀音之間的差距與語料沒有的詞；語料有的詞由統計決定。

| 檔案 | 列數 | 來源 | 授權 |
|---|---|---|---|
| `libchewing-data` | 155,763 | 新酷音 libchewing-data（`v4` 標記的列取自 v2026.12.10） | LGPL-2.1-or-later（[全文](licenses/libchewing-data.LGPL-2.1.txt)） |
| `rime-essay` | 165,166 | Rime essay，經 OpenCC t2tw | LGPL-3.0（[全文](licenses/rime-essay.LGPL-3.0.txt)） |
| `keykey-boneyard-bootstrap`、`keykey-punctuations-cin` | 5,541 | Yahoo! KeyKey（經 vChewing KeyKey-Boneyard） | BSD-3-Clause（[全文](licenses/yahoo-keykey.BSD-3-Clause.txt)） |
| `bpmf-ext-cin` | 12,916 | KeyKey Boneyard `bpmf-ext.cin` | 公有領域（[說明](licenses/bpmf-ext-cin.public-domain.txt)） |
| `reading-supplements` | 18,376 | 教育部《重編國語辭典修訂本》讀音 | CC BY-ND 3.0 TW，姓名標示：中華民國教育部 |
| `character-supplements` | 365 | 原本沒有讀音的字。讀音取自全字庫（2026-08-05 版 `Properties.zip`）；全字庫沒有，或 Unihan 的國語讀音帶聲調且與它不同的，另列 Unihan（經 macOS 內建資料取得），「嫑」的 ㄅㄧㄠˊ 取自 Wiktionary。建置時排在同音的原有繁體字後面 | 全字庫：政府資料開放授權條款第 1 版，姓名標示：數位發展部；Unihan：[Unicode License v3](licenses/unicode.Unicode-3.0.txt) |
| `chiaki-*`、`*-policy`、`generated-character-phrase-evidence` | 15,722 | 本專案 | CC BY 4.0 |

## engine/：引擎用的表

CIN 字表、標點、聯想詞、預載訊息，照 V1 資料庫原樣保存（`schema.sql` 是表結構）。來自 Yahoo! KeyKey（BSD-3-Clause），顏文字來自 Mozc（BSD-3-Clause，[全文](licenses/mozc.BSD-3-Clause.txt)）。`Mandarin-bpmf-cin` 的注音字表與 `associated_phrases` 在建置時由詞表產生（`tools/finish_tables.py`），這裡只存 CIN 屬性（`bpmf-cin-properties.tsv`）和詞表外的字（`bpmf-cin-extra.tsv`）。`ExtensionB-bpmf.tsv` 是 `bpmf-ext.cin` 的擴充 B 區字（公有領域，`tools/extension_b.py` 產生），傳統注音只在使用者打開選項時接在候選最後；只列在 ㄇㄡˇ 的 3,524 字照收，隨機抽查 12 字（加上 𩼣），全字庫標的國語讀音都是 ㄇㄡˇ。

## 其他

| 路徑 | 內容 | 授權 |
|---|---|---|
| `hotwords/` | 熱詞（`hotwords.tsv`）與收集程式的觀測狀態（`state.json`） | CC BY 4.0 |
| `readings/` | 讀音補充；`char-readings.tsv` 是常見打法的字讀音；`concise-readings.tsv` 取自教育部《國語辭典簡編本》 | CC BY 4.0；簡編本讀音 CC BY-ND 3.0 TW |
| `variants/` | 簡體與日文字形對照（OpenCC 產生） | CC BY 4.0 |
| `overlays/` | 人工 bigram | CC BY 4.0 |
| `order/eten-dos-order.tsv` | 倚天中文 DOS 注音（ㄅ半）的單字候選順序，取自 vChewing `lmPlainBopomofo`；只決定傳統注音模式的單字排列（`single_char_order`），不影響機率 | MIT-NTL（[全文](licenses/vchewing.MIT-NTL.txt)） |

libchewing-data 的語言模型（`static_lm.arpa`，CC BY 4.0，[全文](licenses/libchewing-model.CC-BY-4.0.txt)）不放在 repo；轉成 TSV 的版本放在本 repo 的 GitHub release（`chewing-lm.lock` 記 tag 與 sha256），建置時由 `tools/fetch_libchewing_lm.sh` 取得，以 30% 混入機率。
