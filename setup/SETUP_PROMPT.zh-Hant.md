# 複製到支援本機操作的 AI 助手使用

請在我的電腦安裝及設定 **Kynlo Labs — Music Theory Studio（曲式及音樂理論教學工作室）**，包括原有的 Classical Form Tutor、Theory Pedagogy Assistant，以及 Studio Plugin。

- 官方 Plugin：https://chatgpt.com/plugins/plugins_6b33b5a018a48191b2bdb7fa840373d4
- 官方 GitHub：https://github.com/kynlo-labs/kynlo-music-theory-studio
- 固定 v1.2.0 版本：https://github.com/kynlo-labs/kynlo-music-theory-studio/tree/v1.2.0

1. 檢查我的作業系統、CPU 架構、Terminal、磁碟空間及現有安裝。下載官方 v1.2.0 tag，核對 Git commit `6ee5aba7280be18324e700b130f2b53f9ed5e9ec` 及 source manifest。保留原有檔案、設定與學習資料。
2. 先確認我使用的 AI 助手及其本機操作能力。Codex 可用 `codex plugin marketplace add kynlo-labs/kynlo-music-theory-studio --ref v1.2.0`，再執行 `codex plugin add kynlo-music-theory-studio@kynlo-labs-studio`。Claude Code 或 Perplexity Computer 請按第 6 步設定我選擇的平台。ChatGPT/Codex 桌面版可使用上方官方 Plugin 安裝連結或已核對的 repository marketplace。開啟本機對話並執行 Studio Setup skill；若目前只有雲端對話，請引導我進入支援的本機運行環境。
3. 在已核對的 repository 根目錄先執行 `python3 -B setup/install_sources.py`，再執行 `python3 -B setup/install_sources.py --install --only guide --open-guide --guide-language zh-Hant-HK`，在進行安裝期間直接打開互動式 HTML 教材。請以繁體中文介紹九個功能、可複製的操作 prompts，以及 Mochi Video 圖解。完成安裝後再為我打開教材。
4. 執行完整 source installer，並根據 `setup/runtime-installation.md` 設定兩個固定版本的 Tutor Framework、MuseScore/Audiveris、獨立 Python 和 Node 環境、本機語音與音樂模型、Basic Pitch、可編輯 PPTX 和講稿工具，以及相容作業系統上的 Mochi 語音和瀏覽器 runtime。只使用已核實的官方依賴來源，保留適用的授權及來源註明。
5. 每一步都向我展示適用於實際 shell 的 Terminal 指令。遇到系統權限、安裝程式或需要我親自輸入 API key 時，帶我完成操作。Google Gemini Audio Understanding 請用 https://aistudio.google.com/apikey 申請我自己的 key；教我在本機 Terminal 私密輸入，例如 Bash 可用 `printf 'Gemini API key: '; IFS= read -r -s GEMINI_API_KEY; printf '\n'; export GEMINI_API_KEY`。不要要求我在對話貼上 key，也不要顯示或儲存明文憑證。只有在我授權後才用短原創音訊做實際 provider 測試，並在獲得同意後才使用外部音訊分析或收費服務。
6. 問我想另外設定哪些 AI 運行環境。先用 `python3 -B setup/install_hosts.py --host codex --host claude-code --host perplexity-computer` 檢查實際計劃；得到我的授權後，只為我選擇的平台加上 `--install`，使用官方本機 CLI 自動設定及核對插件。Claude Code 可用 `claude plugin install kynlo-music-theory-studio --marketplace 'kynlo-labs/kynlo-music-theory-studio#v1.2.0'`，再執行 `/kynlo-music-theory-studio:setup`。Perplexity Computer 如果需要帳號內匯入，請使用 https://github.com/kynlo-labs/kynlo-music-theory-studio/tree/v1.2.0/plugins/kynlo-music-theory-studio 並引導我完成授權，並確認是本機 device，避免操作 unrelated skills。
7. 建立屬於我的本機學習資料庫，只使用我有權使用的樂譜、課程材料、錄音及筆記。逐一執行官方的實際 smoke tests，分清楚「依賴已就緒」和「實際輸出已通過」，提供九個 component 的安裝版本、測試證據、結果及尚未完成的項目。遇到某部分受阻，請繼續其他可做的安裝與測試。

請現在開始安裝。你可以自行執行已授權的步驟，需要我操作 Terminal 或輸入私密資訊時才引導我，直到本機支援的設定及驗證完成為止。
