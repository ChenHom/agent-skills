---
name: delegate
description: |
  Hand a task to Codex, Agy (Antigravity CLI), or a second Claude Code account (Claude B) and bring back the result, after checking remaining quota. Use when the user asks to give a task to Codex, Gemini, Agy, or Claude B, or wants a second opinion.
  把任務交給 Codex、Agy（Gemini）或 Claude B（另一個 Claude 帳號）做並取回結果。使用者說「給 codex 看」「問 codex」「交給 codex 做」「問 gemini」「問 agy」「交給 claude b」「問 B 帳號」「第二意見」時使用。
---

# 交給 Codex／Agy／Claude B

對方看不到這段對話。任務要寫清楚目標、相關檔案路徑、要回什麼格式和長度。

## 派給 Codex／Agy 前先查額度

目標：不要在重置前用完；真的用完，離重置要在 30 分鐘內。

```zsh
~/.claude/skills/delegate/quota.py
```

列出 Codex、Agy Gemini、Agy Claude 各自 5 小時與每週的剩餘、重置時間、配速餘裕（Codex 先讀環境變數 `QUOTA_JSON_URL` 指的 quota.json，沒設或讀不到就問本機 `codex app-server`；Agy 來自 `agy usage --json`）。

- 配速餘裕＝剩餘% −（距重置 − 30 分）÷ 視窗長度。負數（標「超速」）表示照目前的平均速度，會在重置前 30 分鐘以上就用完。一個工具看兩個視窗裡較低的那個。
- 不派：任一視窗剩餘低於一份工作的用量（還不知道就先抓 15%），而且距重置超過 30 分。距重置 30 分內的可以放心用完。
- 分配：照使用者自己的守則（例如個人 CLAUDE.md）派給哪個工具、哪些自己做；沒有守則就派使用者指定的工具。查到的額度優先於守則裡的輪流順序。全部超速時照樣派餘裕最大的，相關的小項合併成一份，回報時用一行說明額度狀況。
- 全部都不能派：最近的重置在 30 分內就等，不然自己做。
- 交辦後再跑一次：前後的差額就是這個工具一份工作的用量（本 session 估算用），也順便確認日誌沒有額度錯誤。
- quota.json 沒設、讀不到、超過 15 分鐘沒更新或沒有 Codex 資料時，腳本會自動改問本機 `codex app-server`；兩邊都查不到才把 Codex 當成未知，交辦後看 `codex.log` 有沒有額度錯誤。

## Codex：要讀或改 repo 的任務

不改檔（審查、第二意見、查程式）：

```zsh
codex exec -s read-only -C <repo> -o <scratchpad>/codex.md - > <scratchpad>/codex.log 2>&1 <<'EOF'
<任務>
EOF
cat <scratchpad>/codex.md
```

- `-C` 要指到 git repo 或 worktree，不能是放多個 repo 的上層目錄。
- 要改檔：改用 `-s workspace-write`，只在 worktree 裡跑，跑完用 `git -C <worktree> diff` 自己看過。
- 結果檔是空的就看 `codex.log`。

## Agy：不用碰檔案的任務

Agy 在 print 模式下：預設模式會直接改檔不問；`--mode plan` 不會改檔，但只要它想跑終端機指令就整次沒有輸出。所以一律用 `--mode plan`，並把它需要的內容直接放進任務：

```zsh
(cd <scratchpad> && agy --mode plan --model gemini-4-neon-high --print-timeout 600s -p "$(printf '<任務>\n\n'; cat -n <檔案>)")
```

- `-p` 放最後，它會把緊接的下一個參數當成任務。
- 輸出出現 `no output produced` 表示它想跑指令被擋了：補上它要的內容再跑，或改交給 Codex。
- 用 `--model` 指定模型；不帶會用 agy 設定裡的預設模型。`agy models` 可以列出全部（例如 Neon 有 low／medium／high／xhigh）。
- Gemini 額度用完（輸出有額度錯誤）時，改帶 `--model claude-opus-5-5-high` 用 agy 裡的 Claude 繼續；Sonnet 5.5 也有 low／medium／high。
- **要它改檔**（實作）：在 worktree 裡用 `--mode accept-edits --sandbox`，並用 `--settings <檔>` 放行唯讀指令，否則它一跑 `find ... | sort` 之類的指令就整次中斷、什麼都沒改。放行規則只寫程式名稱：`{"permissions":{"allow":["command(find)","command(grep)","command(sort)"]}}`；寫成 `command(find *)` 不會生效。不要放行 `bash`、`git`、`docker`（等於什麼都能跑），任務裡寫明只能用哪些指令、語法檢查由我跑。`--output-format stream-json` 看得到它被擋的是哪個指令（`step_update` 的 `ERROR`）。
- Gemini 與 Claude 兩種模型的額度分開算，可以輪流用來分攤：這一份用 `gemini-4-neon-high`、下一份用 `claude-opus-5-5-high`，同時平行的兩份各用一個。

## Claude B：另一個 Claude 帳號

B 的設定目錄是 `~/.claude-b`（第一次要先登入：`CLAUDE_CONFIG_DIR=~/.claude-b claude`，進去後 `/login`）。B 會讀工作目錄裡的 CLAUDE.md、`.claude/settings.json` 和專案 skill，但看不到 `~/.claude` 的個人守則、記憶和全域 skill，所以任務要寫完整。

不改檔（審查、第二意見、查程式）：

```zsh
(cd <repo> && CLAUDE_CONFIG_DIR=~/.claude-b claude -p --permission-mode dontAsk \
  --disallowedTools "Edit Write NotebookEdit" > <scratchpad>/claude-b.md 2> <scratchpad>/claude-b.log <<'EOF'
<任務>
EOF
)
cat <scratchpad>/claude-b.md
```

- `dontAsk` 會擋掉沒放行的指令，讀檔、grep 照常可用；專案 settings 已放行的指令仍會執行。
- 不要用 `--permission-mode plan`：print 模式下它只交計畫、不做事。
- 要改檔：改用 `--permission-mode acceptEdits`，只在 worktree 裡跑，跑完用 `git -C <worktree> diff` 自己看過；要跑測試這類指令，用 `--allowedTools` 放行。
- 結果檔是空的就看 `claude-b.log`；出現登入或額度錯誤，改派給 Agy／Codex。

## 共通

- 預估超過 2 分鐘的放背景執行，做完再讀結果。
- 結果是對方的意見；回報前自己確認關鍵事實（檔案行號、指令、版本）。
