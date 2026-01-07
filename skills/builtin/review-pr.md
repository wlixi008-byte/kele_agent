---
name: review-pr
description: |
  审查 GitHub Pull Request。当用户请求审查代码、检查 PR 时使用。
location: system
tools:
  - Bash
  - Read
  - Grep
author: KELE Agent
version: 1.0.0
---

# PR 审查技能

审查 Pull Request 时：

## 1. 获取 PR 信息

使用 GitHub CLI 获取 PR 详情：
```bash
gh pr view <number> --json title,body,files,commits
gh pr diff <number>
```

## 2. 分析代码更改

检查以下方面：
- 代码质量和可读性
- 潜在的 bug 或错误
- 安全问题
- 性能影响
- 测试覆盖率

## 3. 提供审查反馈

按以下格式输出审查结果：

### 概述
[PR 的整体评价]

### 优点
- [列出做得好的地方]

### 需要改进
- [列出需要修改的问题]

### 建议
- [可选的改进建议]
