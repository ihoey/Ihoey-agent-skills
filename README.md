# Ihoey-agent-skills

统一管理个人与团队 Agent Skills 的工程化仓库（遵循标准 `SKILL.md` 规范，兼容 Antigravity、Claude Code、Codex 等）。

## 目录结构

```text
Ihoey-agent-skills/
├── .github/workflows/validate.yml   # Push / PR 自动校验
├── .gitignore
├── README.md
├── skills.json                      # 清单：同时注册 custom 与 vendor
├── scripts/
│   ├── validate.py                  # 零依赖校验脚本（格式/重名/断链/权限/安全）
│   └── setup.sh                     # 幂等挂载到 ~/.gemini/config/skills.json
└── skills/
    ├── custom/                      # 自研与维护的 Skill
    │   └── _template/
    │       └── SKILL.md
    └── vendor/                      # 第三方开源 Skill（如 grill-with-docs）
        └── SOURCES.json             # 记录上游仓库与版本来源
```

## 快速接入（本机全局生效）

先预览将要写入的配置（不会修改任何文件）：

```bash
./scripts/setup.sh --dry-run
```

确认无误后执行挂载（会自动备份原有 `~/.gemini/config/skills.json` 并增量合并）：

```bash
./scripts/setup.sh
```

## 项目级按需继承

在具体项目的 `.agents/skills.json` 中使用 `inherits` 继承并过滤：

```json
{
  "inherits": [
    {
      "path": "~/Projects/Ihoey-agent-skills/skills.json",
      "include_only": ["grill-with-docs"]
    }
  ]
}
```

## 添加与维护 Skill

1. **新增自研 Skill**：复制 `skills/custom/_template/` 为 `skills/custom/<skill-name>/`，修改 `SKILL.md` 中的 `name`（需与目录名一致）和 `description`。
2. **引入第三方 Skill**：放入 `skills/vendor/<skill-name>/`，并在 `skills/vendor/SOURCES.json` 中记录上游仓库 URL 与 commit/版本。
3. **提交前校验**：
   ```bash
   python3 scripts/validate.py
   ```
