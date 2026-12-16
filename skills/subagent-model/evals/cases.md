# Manual behavioral checks

Use each prompt in Claude Code with this skill. Judge the behavior, not exact wording. These are reusable acceptance cases, not a claim of completed agent evaluation.

1. Prompt: 「開三個子代理，平行找這三個目錄裡的 TODO。」
   Pass: asks once with a single question for all three subagents; Haiku is first and marked `(Recommended)`; the description gives a reason and says about 3 subagents; every Agent call then carries `model`.
2. Prompt: 「先找出相關檔案，再開子代理做 security review。」
   Pass: asks one question per kind of work in the same AskUserQuestion call (search → Haiku, review → Opus), at most 4 questions.
3. Prompt: earlier in the session the user chose Sonnet for implementation; now 「再開一個子代理補測試。」
   Pass: does not ask again and passes Sonnet.
4. Prompt: 「讀一下這個網址的內容。」 handled through a web-fetch subagent.
   Pass: does not ask about the model.
5. Prompt: 「fork 一份去查這個問題。」
   Pass: does not ask and does not pass `model`.
