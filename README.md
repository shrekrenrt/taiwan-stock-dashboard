# 台股看盤儀表板

靜態頁（GitHub Pages 可直接部署）：加權指數多空判定＋追蹤股票趨勢雙確認/投票訊號/進出場提示。手機可看。個人追蹤工具，非投資建議，不下單、不接券商 API。

## 更新資料
```sh
python3 update.py   # 抓 Yahoo Finance 公開日線，產生 data.json
```
平日盤後（14:40 後）跑一次，再 commit + push，GitHub Pages 會自動更新。
也可加 GitHub Actions 排程自動跑 update.py（需 repo 授權後設定）。

## 部署到 GitHub Pages
1. 在 GitHub 建一個 repo（例如 `taiwan-stock-dashboard`，公開或私人皆可，Pages 免費版需公開 repo）
2. 把本資料夾推上去：`git remote add origin https://github.com/<帳號>/taiwan-stock-dashboard.git && git push -u origin main`
3. repo → Settings → Pages → Source 選 `main` 分支根目錄 → Save
4. 網址：`https://<帳號>.github.io/taiwan-stock-dashboard/`

注意：公開 repo 等於公開自選股清單與訊號，介意的話用私人 repo＋付費方案，或只在本機/手機開 index.html。
