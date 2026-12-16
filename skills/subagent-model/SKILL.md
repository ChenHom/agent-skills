---
name: subagent-model
description: |
  Ask the user which model to use before spawning Claude Code subagents, with a recommendation. Use right before calling the Agent tool or the Workflow tool. Skip for fork and web-fetch subagents, and when the user already chose a subagent model this session. Claude Code only.
  開子代理前先問使用者要用哪個模型，並附上建議。在呼叫 Agent 工具或 Workflow 工具之前使用；fork 和 web-fetch（只抓網頁）不用，使用者本 session 已指定過子代理模型時也不用。只適用 Claude Code。
---

# 子代理模型詢問

## 不用問的情況

- 使用者這次或本 session 稍早已指定子代理模型，且工作性質沒變
- `subagent_type` 是 `fork`：一律沿用主代理模型，`model` 參數無效
- `subagent_type` 是 `web-fetch`：只是抓網頁，跟呼叫一般工具一樣，不用問
- 環境變數 `CLAUDE_CODE_SUBAGENT_MODEL` 已設定：照它
- 呼叫端的 skill 自己已指定模型：照 skill

## 怎麼問

開子代理前用 AskUserQuestion 問一次。同一個任務要開多個子代理時，所有子代理一起問，不要每開一個就問一次。如果同一個任務裡混了不同性質的工作（例如先搜尋、再審查），每種性質各一題，最多 4 題。

- 選項：`Haiku`、`Sonnet`、`Opus`（其他模型由使用者從 Other 填）
- 建議的模型放第一個，label 結尾加 `(Recommended)`
- description 寫一句理由，再寫上這次大概要開幾個子代理

## 建議怎麼挑

| 工作性質 | 建議 | 理由 |
|---|---|---|
| 找檔案、grep 彙整、讀文件摘要、照固定模板的機械式改動 | Haiku | 不需要判斷，速度快也省用量 |
| 一般實作、寫測試、整理文件、中等規模研究 | Sonnet | 品質和用量的平衡 |
| code-review／security-review、驗證 findings、架構規劃、跨檔除錯、金流／權限／安全相關 | Opus | 判斷錯了代價高 |

拿不準的時候建議高一級。

## 問完之後

- 每次呼叫 Agent 都帶上 `model`
- 用 Workflow 時，先依 workflow-authoring 確認 `agent()` 指定模型的寫法，再把選定的模型帶進每個 `agent()`
- 本 session 之後遇到同性質的工作直接沿用這次的答案，不再問
