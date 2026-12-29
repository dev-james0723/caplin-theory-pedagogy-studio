# 曲式分析與樂理教學工作室 (`caplin-theory-pedagogy-studio`)

[English README](README.md) · [技能規範 (`SKILL.md`)](SKILL.md)

**`caplin-theory-pedagogy-studio`** 係將 **`caplin-form-tutor`（Caplin 古典曲式私人導師 V3.7 Mochi Whiteboard）** 與 **`theory-pedagogy-assistant`（IU 音樂理論教學法助手 + Music Artifact Lab + Presentation Studio）** 100% 無損二合一嘅綜合 AI Agent Skill。

## 安裝 v1.1.1

分享本 GitHub repository 連同 [繁體中文 Setup Prompt](setup/SETUP_PROMPT.zh-Hant.md) 或 [英文 Setup Prompt](setup/SETUP_PROMPT.md)。用戶可在 Codex 登記 marketplace 並安裝 `caplin-theory-pedagogy-studio@caplin-theory-studio`，然後在本機對話執行 Setup skill。安裝程序會開啟 [互動式 HTML 教材](guide/index.html)，介紹九個功能及 Mochi Video 用法，並引導用戶以自己的 Google Gemini API key 進行選擇性的音訊分析。

跨平台設定：先執行 `python3 -B setup/install_hosts.py --host codex --host claude-code --host perplexity-computer` 查看計劃；獲用戶授權後，只對所選平台加上 `--install`。支援官方 CLI 的 Codex 和 Claude Code 會自動登記及核對 Plugin。Perplexity Computer 請使用其官方帳號匯入及本機裝置授權，必要時按 [指引](setup/perplexity-computer.md) 完成確認。

手動安裝：先下載核實版本，再於 repository 根目錄執行 `python3 -B setup/install_sources.py --install --only guide --open-guide --guide-language zh-Hant-HK`，跟住 `python3 -B setup/install_sources.py --install`，按 [runtime 指引](setup/runtime-installation.md) 完成所有依賴及實際驗收。完整 Mochi 影片路徑需要兼容 macOS 及新的 pilot 驗證。


## 核心整合能力

1. **Caplin 古典曲式導修與樂譜分析**：完整保留 *Analyzing Classical Form*（第 1–759 頁）衍生知識圖譜、Sentence / Period / Hybrid 決策指南、雙向功能分析（Bottom-up + Top-down `⇒`）、真實小節（Real Measures）與終止式語法檢驗，支援廣東話／繁體中文配對英文標準術語。
2. **12 條功課硬性規則與 v3.6 證據驅動批改引擎**：教授課堂用語優先、`BI′` 與多層括號規範、呈示部↔再現部與 Crux 逐音對照、5–6 段本科生學術英文散文風格、主 PDF 先譜後文（`annotated-score-and-essay.pdf`）＋獨立對抗式自證 PDF（`self-proof.pdf`），以及預設保留 1–3 個受控故意錯誤並於自證文件完整披露。
3. **IU Music Theory Pedagogy 課程檢索與教材對比**：五層證據優先級（`[課程材料]`／`[外部來源]`／`[解釋/推論]`）、Syllabus 與 Canvas 差異比對、`T001`／`T002` 課堂逐字稿引用規範，以及 `R005`（*Open Music Theory* v2）與 `R006`（Hutchinson 2025 版）全書分塊檢索。
4. **Music Artifact Lab 與課堂／演奏錄音分析**：
   - **Theory Example Generator**：直接生成可編輯 MusicXML 教學對比例譜，並可經本地 MuseScore 輸出曲譜 PDF 與 WAV。
   - **Universal Score Reader**：原生解析 MusicXML，印刷樂譜自動路由至 `score-harmony-analyzer` OMR 並保留人工校對閘門。
   - **Lecture Music Mapper & Performance Recording Feedback**：離線 `faster-whisper` 語音轉錄、`speech_over_music` 音樂片段分離、Basic Pitch + 本地曲庫 MIDI 起音指紋比對、已知樂譜對齊，以及支援 `--local-only` 或獲授權 Gemini 音訊語義分析。
5. **Goal-Driven Learning Packs、Simplistic PPT Studio 與 Mochi Whiteboard v3**：
   - `scripts/learning_pack.py`：先問 3–5 條學習目標問題建立 `LearningBrief`，支援 Guided 模式隱藏答案。
   - `scripts/presentation_studio.py`：強制先展示 `james-simplistic-ppt-skill` 視覺模板預覽、Clean-Score-First 原譜先行，嚴格執行 `JAMES-PPT-NO-CORNER-CHROME`（零左上角裝飾字／零右下角頁碼）。
   - `scripts/mochi_whiteboard.py`：按需啟動麻糬（Mochi）Whiteboard v3 教學影片工作流（48 kHz 音訊對齊、Pilot QA 閘門）。
   - 所有口語講稿與 Speaker Notes 自動套用 `james-spoken-script`（70% 解說／最多 30% 互動、所有 filler words 標示為藍色）。
6. **統一持續學習（Continuous Learn Mode）與 SQLite 知識圖譜 v2**：同時兼容 `~/.local/share/caplin-theory-pedagogy-studio/` 以及原有 `caplin-form-tutor`、`theory-pedagogy-assistant` 知識庫，保留 `Personal Error Model` 與 `Professor Evidence Model`（最少兩個獨立例子方可歸納）。

## 私隱與版權邊界

所有私人課堂錄音、Canvas 匯出檔、學生逐字稿及受版權保護之完整教材均保留於本機 `~/.local/share/…` 及 `theory-pedagogy-assistant-private-kb` 目錄，絕不隨 Git 儲存庫上傳。

## Runtime portability (introduced in v1.1.0)

原始公開版本的 Artifact Lab / Learning Pack 及 Assignment Proof Engine 使用不同的 Tutor Framework 提交。使用 plugin setup 配置兩個固定版本，再逐項測試。Google Gemini 音訊分析以用戶自己的 API key 與錄音授權啟用；本機模式仍然可用。混合語音與音樂段落需來源審查。一般準確作業模式沒有故意錯誤，挑戰模式仍支援明確披露的 1–3 個練習錯誤。
