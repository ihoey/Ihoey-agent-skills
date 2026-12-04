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
│   └── setup.sh                     # Gemini 配置 + Codex 符号链接
└── skills/
    ├── custom/                      # 自研与维护的 Skill
    │   └── _template/
    │       └── SKILL.md
    └── vendor/                      # 第三方开源 Skill（如 grill-with-docs）
        └── SOURCES.json             # 记录上游仓库与版本来源
```

## 他人安装与使用（Gemini + Codex）

需要本机已安装 Git、Bash 和 Python 3。`setup.sh` 为 Gemini 登记仓库目录，并在 Codex 的 `~/.agents/skills` 中创建指向同一批 Skill 的符号链接。Skill 文件只保存在本仓库一份。

1. 克隆仓库并进入目录：

   ```bash
   git clone https://github.com/ihoey/Ihoey-agent-skills.git
   cd Ihoey-agent-skills
   ```

2. 预览配置变更。此命令不会写入文件：

   ```bash
   ./scripts/setup.sh --dry-run
   ```

3. 执行安装：

   ```bash
   ./scripts/setup.sh
   ```

   脚本会将当前克隆目录中的 `skills/custom` 和 `skills/vendor` 增量登记到 `~/.gemini/config/skills.json`，并将各 Skill 链接到 `~/.agents/skills`。如果 Gemini 原配置存在且需要新增条目，脚本会先生成带时间戳的备份。重复运行不会重复添加条目或链接；若 Codex 目标位置已有不同内容，脚本会报错，不会覆盖。

4. 验证安装结果：

   ```bash
   ./scripts/setup.sh --dry-run
   ```

   输出应显示 `Entries to add: none (already configured)` 和 `Codex links to add: none (already linked)`。之后可在 Gemini 和新启动的 Codex 会话中使用仓库内的 Skill；如果 Codex 没有发现新 Skill，重启 Codex。

5. 更新已安装的 Skill：

   ```bash
   git pull
   ```

   两边都引用克隆目录中的文件。已有 Skill 更新后无需重新安装；仓库新增 Skill 时，再运行一次 `./scripts/setup.sh` 建立新链接。请保留该目录；如果移动了它，先清理旧的 Gemini 路径和 Codex 链接，再在新位置运行脚本。

`to-spec` 和 `to-tickets` 在发布规格或任务前，还需要为目标项目配置 issue tracker 及其标签；仅挂载 Skill 不会创建这些项目设置。

## 项目级按需继承

在具体项目的 `.agents/skills.json` 中使用 `inherits` 继承并过滤。将示例路径改为自己的克隆位置：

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
