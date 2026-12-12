## 01 guard-number-pre-check
- decision: pure `missing_numbers` in guard.py, called in the graph guard step only when `guard_reason` is None | why: keeps its signature and reasons; existing reasons win | rejected: inside `guard_reason`
- decision: tokenizer copied from tag critic-details-miss, not imported | why: that code was reverted | rejected: cherry-pick claims.py
- interview q: why must the number be in the quoted Evidence, not anywhere in the Release body? (the Critic judges against that span)
- gotcha: 27 existing tests tripped the rule (fakes paired digit Claims with digit-free Evidence); fake data only changed. bb 03 revision-cap test silently moved from Critic to guard rejections; fixed with digit-free texts.

## 02 eval-number-pre-check
- decision: pre-check rows removed from run_rows keys, merged back by id in set order | why: checkpoint stamp and prompt_sha256 untouched, old checkpoints stay valid | rejected: scoring them inside make_row
- decision: eval imports missing_numbers from guard | why: eval and pipeline can't drift | rejected: a copy
- interview q: why report rejected_supported separately from the FR change? (splits FR between the code and the Critic)
