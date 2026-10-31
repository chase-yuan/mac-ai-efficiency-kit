#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
USE_SYMLINK=false

for arg in "$@"; do
    case "$arg" in
        --link|-s)
            USE_SYMLINK=true
            ;;
        --help|-h)
            echo "Usage: ./install.sh [--link|-s]"
            echo "  --link, -s    Create symbolic links instead of copying files"
            exit 0
            ;;
    esac
done

echo "=========================================="
echo "  Mac AI Efficiency Kit - 自动化安装引擎  "
echo "=========================================="

# 1. 智能推断或确认知识库 (Vault) 路径
if [ -n "${VAULT_DIR}" ]; then
    TARGET_VAULT="${VAULT_DIR}"
elif [ -d "${HOME}/Vault/MyObsidian" ]; then
    TARGET_VAULT="${HOME}/Vault/MyObsidian"
elif [ -d "${HOME}/Documents/Obsidian" ]; then
    TARGET_VAULT="${HOME}/Documents/Obsidian"
elif [ -d "${HOME}/Vault" ]; then
    TARGET_VAULT="${HOME}/Vault"
else
    TARGET_VAULT="${HOME}/Documents/AI_Workspace"
fi

echo "1. 知识库路径已绑定: ${TARGET_VAULT}"

# 预先创建标准工作流子目录，避免首次使用因目录缺失报错
mkdir -p "${TARGET_VAULT}/CLI Chats"
mkdir -p "${TARGET_VAULT}/English/Sentence Analysis"
mkdir -p "${TARGET_VAULT}/English/Chat Translation"
mkdir -p "${TARGET_VAULT}/English/Article Deconstructions"
mkdir -p "${TARGET_VAULT}/YouTube Digests/Raw Transcripts"
mkdir -p "${TARGET_VAULT}/Learning Maps"

# 2. 识别本地受支持的 AI 环境目标目录
TARGET_DIRS=()

# Google Antigravity / Gemini CLI
TARGET_DIRS+=("${HOME}/.gemini/config")

# OpenAI Codex CLI (若已初始化或用户希望支持)
if [ -d "${HOME}/.codex" ]; then
    TARGET_DIRS+=("${HOME}/.codex")
fi

# Claude Code (若已初始化或用户希望支持)
if [ -d "${HOME}/.claude" ]; then
    TARGET_DIRS+=("${HOME}/.claude")
fi

# 3. 部署技能与规则
TOTAL_SKILLS=$(find "${SCRIPT_DIR}/skills" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')

for base_dir in "${TARGET_DIRS[@]}"; do
    skills_dest="${base_dir}/skills"
    rules_dest="${base_dir}/rules"
    mkdir -p "${skills_dest}"
    mkdir -p "${rules_dest}"

    echo "2. 正在部署至 ${base_dir} (模式: $([ "$USE_SYMLINK" = true ] && echo "软链接" || echo "复制"))..."

    if [ "$USE_SYMLINK" = true ]; then
        for s in "${SCRIPT_DIR}/skills/"*; do
            sname="$(basename "$s")"
            rm -rf "${skills_dest}/${sname}"
            ln -sf "$s" "${skills_dest}/${sname}"
        done
        for r in "${SCRIPT_DIR}/rules/"*; do
            rname="$(basename "$r")"
            rm -rf "${rules_dest}/${rname}"
            ln -sf "$r" "${rules_dest}/${rname}"
        done
    else
        cp -R "${SCRIPT_DIR}/skills/"* "${skills_dest}/"
        cp -R "${SCRIPT_DIR}/rules/"* "${rules_dest}/"

        # 适配本地真实路径替换占位符
        find "${skills_dest}" "${rules_dest}" -type f \( -name "*.md" -o -name "*.py" -o -name "*.json" \) \
          -exec sed -i '' "s|\${VAULT_DIR:-$HOME/Documents/AI_Workspace}|${TARGET_VAULT}|g" {} + 2>/dev/null || true
    fi

    # 赋予执行权限
    find "${skills_dest}" -name "*.py" -exec chmod +x {} + 2>/dev/null || true
done

echo "=========================================="
echo " 安装完成！共部署 ${TOTAL_SKILLS} 项核心技能与全局规则规范"
echo " 知识库目录: ${TARGET_VAULT}"
echo "=========================================="
