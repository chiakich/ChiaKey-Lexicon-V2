# 千秋輸入法綜合詞庫 V2

<img width="256" height="256" alt="chiakey-lexicon-icon" src="https://github.com/user-attachments/assets/222e1ddb-65b4-419c-88df-1f10b841ef49" />

千秋輸入法綜合詞庫 V2（ChiaKey Lexicon V2）是[千秋輸入法（ChiaKey）](https://github.com/chiakich/ChiaKey)下一代詞庫的建置專案。

[V1](https://github.com/chiakich/ChiaKey-Lexicon) 的權重是各來源分數校準後的排序值，來源之間只能靠人工調整互相比較。V2 改成從真實文本計數，unigram 與 bigram 存的都是機率的 log10，同音詞怎麼選由語料決定：

- 語料來源：政府新聞稿、立法院公報、司法院裁判書、全國法規資料庫、PTT、噗浪與正體中文維基。
- bigram 收錄語料中出現兩次以上的詞對，句首與句尾另有獨立的先驗。
- 多音字各讀音的比例，取自 g2pW 標注的實際用法。
- 詞表與讀音在 `sources/`，2026-12-11 從 V1 匯出一次，之後與 V1 各自維護。

V1 會繼續發佈，直到 V2 取代它。設計見 [docs/Design.zh-TW.md](docs/Design.zh-TW.md)，詞庫格式見 ChiaKey 的 `Docs/LexiconV2Contract.md`。

> 歡迎贊助與支持！您的贊助將支持本詞庫的持續開發、更新與維護。
>
> 台灣以外：[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/A0A21UAIV9)\
> 台灣信用卡 / Apple Pay / ATM / 超商代碼：[綠界贊助連結](https://p.ecpay.com.tw/2A3B186)

## 建置

語料原文不進這個 repo，只有統計結果（`data/`，不進版控）。各語料的來源與格式見 [docs/Corpus.zh-TW.md](docs/Corpus.zh-TW.md)。

```bash
tools/fetch_stats.sh                                         # 下載統計包（stats.lock）
tools/fetch_libchewing_lm.sh                                 # 取得 libchewing 的語言模型（混入 30%）
# 或在有語料的機器上重新計數：CORPUS_ROOT=../ChiaKey-Lexicon/tmp tools/count_corpus.sh data/counts
./build.sh k10s3                                             # -> out/k10s3.db
eval/score.sh k10s3                                          # 各測試集答對句數（dev 切分）
python3 eval/compare.py NEW k10s3                            # 兩個建置逐句比較，McNemar 檢定
tools/package.sh k10s3 2026.12.1 out/pkg                     # 打包成 format 3 套件 out/pkg/f3，統計包需有 trigram 計數（簽章由 release workflow 做）
```

做成套件：ChiaKey 的 `Scripts/make-dev-lexicon-v2.sh`。

## 目錄

| 路徑 | 內容 |
|---|---|
| `build.sh` | 建置；預設即採用的設定 k10s3 |
| `tools/` | 建置各步驟、計數、讀音、libchewing 匯入工具 |
| `crates/segment/` | 重新計數用的斷詞程式（Rust） |
| `sources/` | 詞與讀音、引擎用的表、熱詞、讀音補充、異體字、人工 bigram；各檔授權見 [sources/README.md](sources/README.md) |
| `corpus/local/` | 語料清單與爬蟲（不進版控） |
| `eval/` | 評分；`probe.tsv` 是公開的探測句，`acceptance/` 是發佈前驗收句，其他測試集在 ChiaKey 的 `tmp/` |
| `stats.lock` | 建置用的統計包版本 |
| `chewing-lm.lock` | 建置用的 libchewing 語言模型版本 |

## 授權

- 建置程式：MIT，見 [LICENSE](LICENSE)。
- 本專案新建的資料（讀音補充、異體字表、熱詞、人工 bigram、語料統計）：CC BY 4.0。
- 取自其他專案的詞表與讀音依各來源的授權，見 [sources/README.md](sources/README.md)。
- 教育部辭典的讀音照原文保存（CC BY-ND 3.0 TW），修正另存在自建檔。

## 致謝

- **新酷音 / libchewing**、**Rime / rime-essay**、**唯音輸入法 / KeyKey-Boneyard**、**Mozc**、**國家教育研究院《通用詞頻表》**：詞表與讀音的來源。
- **行政院、大陸委員會、中央研究院、客家委員會、新北市政府**：依政府資料開放授權條款釋出的新聞稿。
- **立法院議事暨公報資訊網 / g0v `ly.govapi.tw`**：立法院公報發言。
- **司法院資料開放平臺**：依政府資料開放授權條款第 1 版釋出的裁判書，只用來計算統計。
- **法務部全國法規資料庫**：法律與命令全文（政府資料開放授權條款第 1 版）。
- **環境部、農業部、漁業署、國家發展委員會、內政部警政署、中央研究院、食品藥物管理署、衛生福利部、勞動部勞動力發展署、財政部關務署、國家科學及技術委員會、台灣中油**：政府資料開放平臺上的新聞稿與公告（政府資料開放授權條款第 1 版）。
- **PTT、噗浪與中文維基百科**：論壇、公開貼文與百科文本；PTT 文本取自 Hugging Face 上的公開資料集。
- **教育部《國語辭典簡編本》《重編國語辭典修訂本》**：多音詞的標準讀音。姓名標示：中華民國教育部。
- **CNS11643 中文標準交換碼全字庫**：罕用字的注音（政府資料開放授權條款第 1 版）。姓名標示：數位發展部。
- **g2pW**：多音字讀音標注模型。
- **OpenCC**：簡體字與異體字對照。
- **金妤律師**：提供法律交流與意見。惟本致謝不構成其對本專案的正式法律意見、法律代理或任何擔保；本專案資料、授權與使用所生責任均不由其承擔。
