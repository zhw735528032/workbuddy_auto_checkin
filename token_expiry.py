#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查 Secret 中 WorkBuddy token 的剩余有效期，供过期提醒 workflow 使用。

只解码 JWT 的 exp 声明，不打印、不落盘 token。
输出：
  GITHUB_OUTPUT 中写入 near（true/false）与 report（Markdown 片段）
"""

import base64
import datetime
import json
import os

TOKENS = (
    ("WB_ACCESS_TOKEN", "主号"),
    ("WB_ACCESS_TOKEN_ALT1", "备用号"),
)
BEIJING = datetime.timezone(datetime.timedelta(hours=8))


def exp_of(token):
    payload = token.split(".")[1]
    payload += "=" * (-len(payload) % 4)
    return int(json.loads(base64.urlsafe_b64decode(payload))["exp"])


def main():
    warn_days = float(os.environ.get("WARN_DAYS", "7"))
    now = datetime.datetime.now(datetime.timezone.utc)
    lines = []
    near = False

    for name, label in TOKENS:
        token = os.environ.get(name)
        if token:
            token = "".join(token.split())
        if not token:
            lines.append("- %s（`%s`）：未配置" % (label, name))
            continue
        try:
            expires_at = datetime.datetime.fromtimestamp(exp_of(token), datetime.timezone.utc)
            when = expires_at.astimezone(BEIJING).strftime("%Y-%m-%d %H:%M")
            left = (expires_at - now).total_seconds() / 86400
            if left <= warn_days:
                near = True
            if left < 0:
                lines.append("- %s（`%s`）：已过期（%s）" % (label, name, when))
            else:
                lines.append("- %s（`%s`）：%s 到期，剩余约 %d 天" % (label, name, when, int(left)))
        except Exception as e:
            # 解析失败也按“需要人工检查”处理，但绝不输出 token
            near = True
            lines.append("- %s（`%s`）：无法解析有效期（%s）" % (label, name, type(e).__name__))

    report = "\n".join(lines)
    print(report)

    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write("near=%s\n" % ("true" if near else "false"))
            f.write("report<<__WB_REPORT_EOF__\n%s\n__WB_REPORT_EOF__\n" % report)


if __name__ == "__main__":
    main()
