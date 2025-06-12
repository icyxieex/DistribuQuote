#!/usr/bin/env bash
set -euo pipefail

# 读取 IP 列表
# 确保运行此脚本的机器上安装了 pyyaml (pip install pyyaml)
readarray -t ip_list < <(python3 - << 'EOF'
import yaml
try:
    with open('Config/node.yaml', 'r') as f:
        data = yaml.safe_load(f)
        if 'node_list' in data and data['node_list']:
            for node in data['node_list']:
                if 'node_ip' in node:
                    print(node['node_ip'])
except (IOError, yaml.YAMLError) as e:
    print(f"Error reading or parsing YAML file: {e}", file=sys.stderr)
    exit(1)
EOF
)

# 检查 ip_list 是否为空
if [ ${#ip_list[@]} -eq 0 ]; then
    echo "❌ IP 列表为空，请检查 Config/node.yaml 文件。"
    exit 1
fi

REMOTE_DIR="/home/johnny/DistribuQuote"       # 子节点代码路径
SCREEN_NAME="quote_node"                    # screen 会话名称
START_SCRIPT="python nodeMain.py"           # 子节点启动脚本
PORT="2205" # 这个变量未使用，可以注释掉

# 正确遍历 IP 列表
for ip in "${ip_list[@]}"; do
    echo "⬇️  开始更新并重启节点 $ip"

    # 使用 ssh 在远程节点上执行命令
    # 注意：这里假设你已经配置了到所有节点的免密 SSH 登录
    ssh -n "johnny@$ip" -p $PORT "
        set -e # 在远程会话中也开启错误即退
        echo '  -> 正在停止旧的 screen 会话...'
        # 停掉旧的 screen 会话
        screen -S '$SCREEN_NAME' -X quit 2>/dev/null || true

        echo '  -> 正在进入工作目录并拉取最新代码...'
        cd '$REMOTE_DIR'
        git pull

        echo '  -> 正在启动新的 screen 会话...'
        # 启动新的 screen 会话
        screen -dmS '$SCREEN_NAME' $START_SCRIPT
    "

    # 检查上一条 ssh 命令是否成功
    if [ $? -eq 0 ]; then
        echo "✅ 节点 $ip 已成功更新并重启"
    else
        echo "❌ 节点 $ip 操作失败"
    fi
    echo "------------------------------------"
done

echo "🎉 所有节点操作完成！"