# 語料：來源與格式

語料原文不進版控。本文件記錄每份語料從哪裡來、重新取得後要整理成什麼格式，讓 `tools/count_corpus.sh` 能再次計數。重新取得的內容不會和原本逐字相同，計數結果也會不同；要重現已發佈的詞庫，請用已發佈的統計包。

## 共通格式

- UTF-8 純文字，一行一段（一篇文章、一則回覆或一個段落），不需要斷句。
- 斷詞工具不會跨行配對，所以同一段的文字要在同一行。
- 去除網址、Email、IP、帳號、暱稱等可識別資訊。

## 語料清單

`corpus/local/inputs.tsv`，每列一個來源，順序就是 `build.sh` 權重的順序：

```text
source<TAB>prep<TAB>path [path...]
```

- `path` 相對於 `CORPUS_ROOT`；多個檔案算同一個來源。
- `prep`：`plain`（直接計數）、`ptt-split`、`goss24`、`judgment`、`plurk-crawl`，見下。

## 各來源

| source | 內容 | 取得方式 | prep |
|---|---|---|---|
| `news` | 政府新聞：行政院、陸委會、中研院、客委會、新北市政府 | 各機關新聞稿開放資料，取「內容」欄位，一篇一行 | `plain` |
| `ly` | 立法院公報的院會與委員會發言 | 立法院公報開放資料，一段發言一行 | `plain` |
| `ptt-body` | PTT 文章內文 | Hugging Face `yuhuanstudio/PTT-pretrain-zhtw`（JSON 陣列，每筆一個 `text`） | `ptt-split` |
| `ptt-push` | PTT 推文 | 同上，與 `ptt-body` 共用同一個檔 | `ptt-split` |
| `wiki` | 中文維基百科，臺灣正體 | 維基百科 dump 轉臺灣正體，取一萬篇條目，一段一行 | `plain` |
| `plurk` | 噗浪舊樣本：熱門、匿名、公開個人頁的公開噗文 | 已由 `p4cap1000` 取代，可省略 | `plain` |
| `goss24` | PTT 八卦板問答 | Hugging Face 上的 PTT Gossiping 問答資料集（JSON 陣列，每筆 `article_id`、`question`、`answer`） | `goss24` |
| `judicial` | 司法院裁判書（2024 年 1–3 月） | 司法院資料開放平臺的每月裁判書包（會員下載，RAR 內每則一個 JSON），解開後一個月一個目錄 | `judgment` |
| `law` | 全國法規資料庫的法律與命令（廢止者除外） | 法務部的 `FalV.xml`、`MingLing.xml`，經 `tools/law_prep.py` 一條一行，再經 `tools/drop_gold_rows.py` | `plain` |
| `press` | 政府資料開放平臺上 15 個機關資料集的新聞稿與公告 | 各資料集的 JSON／CSV，經 `tools/press_prep.py` 一機關一檔，`tools/cap_sources.py 0.2` 合併，再經 `tools/drop_gold_rows.py` | `plain` |
| `p4cap1000` | 噗浪公開噗文與回覆 | 爬蟲，格式見下 | `plurk-crawl` |

### `ptt-split`

`tools/split_ptt.py` 把每篇的 `text` 拆成兩份：
- 內文：去掉表頭（作者、看板、時間等）和引言，按句號、問號、驚嘆號、分號切開，保留 8 字以上、含漢字的句子。
- 推文：去掉推文者帳號與時間，保留含 2 個以上漢字的推文。

### `goss24`

`tools/goss24_prep.py`：每篇文章的 `question` 只取一次，每則 `answer` 一行，只保留含 2 個以上漢字的文字。

### `judgment`

`tools/judgment_prep.py` 讀每則的 `JFULL`：接回固定寬度的斷行，略過「主文」或「理由」之前的案號與當事人欄，按句號、問號、驚嘆號切句，丟掉以當事人稱謂或「中華民國」等開頭的句子。同一個月內已出現三次以上的子句不再計入，免得制式文字主導計數。檔案依路徑排序讀取，結果固定。

權重 0.01：三個月約 1.4 億詞，是新聞的十幾倍，權重高了會壓過聊天用語。2026 年的裁判書另做成測試集，不進計數。

### `law`、`press`

- `press` 的資料集：環境部 6298、農業部 95057／95144、漁業署 25848、國發會 22927、警政署 7505、中研院 94021／94022／94024、食藥署 11060、衛福部 43602、勞發署 11205、關務署 95226、科技大觀園 41257、台灣中油 175903（data.gov.tw 編號）。陸委會與客委會已在 `news`，水利署的下載點擋程式存取，都不用。多數資料集只有近期的稿，要變多得定期累積。
- `cap_sources.py 0.2`：每個機關最多占合併後字數的 20%，超出的以固定種子抽樣。沒有上限時食藥署占近三成，「食用、市售、逾期」會蓋過聊天裡的同音詞。
- `drop_gold_rows.py`：凡含有測試集某列（6 字以上）的一整行都丟掉，免得測試句進入計數。測試集是私有的，所以這兩份計數無法只靠本專案重現，但輸入檔的雜湊記在 `inputs.sha256`。
- 權重：`law` 0.1（法條用語特殊，拉高會讓正式文體集變差），`press` 6（12 時聊天類明顯變差）。

### 詞 trigram（format 3）

`STEPS=trigrams GOLD_ROOT=<引擎 repo 的 tmp/> tools/count_corpus.sh OUT` 為 `TRIGRAM_SOURCES`（預設 `news,ly,ptt-body,wiki,plurk,ptt-push,goss24,p4cap1000,press`）各寫一個 `tri-<來源>.tsv`（前前詞、前詞、詞、次數）。文字先經 `drop_gold_rows.py`，同一來源出現兩次以上才寫出。只給 `STEPS=trigrams` 時不重算其他計數，可以用統計包原本的斷詞詞表（`SEG_LEXICON`，見統計包 `BUILD-INFO` 的雜湊）補出一份加掛的 trigram 計數；`STEPS=pairs,trigrams` 兩者都算。

### `plurk-crawl`

目錄下的 `out*.tsv`，每列一行清理過的文字：

```text
author_key<TAB>kind<TAB>text
```

- `author_key`：作者帳號經金鑰雜湊後的值，不可還原成帳號。金鑰和爬取狀態放在語料目錄之外，抓完即刪。
- `kind`：`post` 或 `reply`。
- `text`：去除網址、帳號、暱稱、電話等資訊後的一行。

`tools/plurk_prep.py` 依作者去重、每位作者最多取 1000 行（固定亂數種子），並把同一作者的行用「。」接成一行。這樣斷詞工具的文件數就是作者數，詞對要至少兩位作者用過才計入。

## 測試切分

`news` 含新北市新聞的測試半，`ly` 含立法院的測試半。目前的測試集都不是取自這兩份。之後要切 dev／test 時，必須避開它們，或者重新切分。
