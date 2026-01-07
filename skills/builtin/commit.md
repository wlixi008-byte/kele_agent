---
name: commit
description: |
  创建 Git 提交。当用户请求提交代码更改时使用此技能。
location: system
tools:
  - Bash
  - Read
author: KELE Agent
version: 1.0.0
---

# Git 提交技能

请按以下步骤创建 Git 提交：

1. 运行 `git status` 和 `git diff` 了解更改
2. 分析更改内容，起草简洁的提交信息
3. 使用 `git add` 添加相关文件
4. 创建提交，信息格式：

```
简短描述（不超过50字符）

详细说明（可选）

🤖 Generated with KELE Agent
```

5. 验证提交成功

## 注意事项

- 除非用户明确要求，否则不要推送到远程仓库
- 不要使用 `git commit --amend` 除非用户明确要求
- 如果没有更改需要提交，告知用户
