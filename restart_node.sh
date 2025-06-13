#!/usr/bin/env bash
set -euo pipefail

# 读取 IP 列表
mapfile -t ip_list < <(python3 - << 'EOF'
import yaml, sys
try:
    data = yaml.safe_load(open('Config/node.yaml'))
    for n in data.get('node_list', []):
        ip = n.get('node_ip')
        if ip: print(ip)
except Exception as e:
    print(f"Error: {e}", file=sys.stderr); sys.exit(1)
EOF
)

[ ${#ip_list[@]} -gt 0 ] || { echo "❌ IP 列表为空"; exit 1; }

# 配置变量
user="johnny"
key="$HOME/.ssh/johnny_ssh_key"
port="2205"
dir="/home/johnny/DistribuQuote"
screen_name="quote_node"
# 修改这里，让 python 命令把所有输出都记录到日志
py_cmd="/home/$user/miniconda3/envs/dev/bin/python nodeMain.py"
log_file="$dir/node.log" # 在远程节点上记录 python 日志的文件
remote_cmd_string="cd '$dir' && $py_cmd"

log_dir="restart_node_logs"
mkdir -p "$log_dir"


for ip in "${ip_list[@]}"; do
  logfile="$log_dir/${ip}.log"
  > "$logfile" # 清空上次的本地部署日志
  {
    echo "=== $ip 部署开始 ($(date)) ==="

    ssh -i "$key" -p "$port" \
      -o StrictHostKeyChecking=no -o ConnectTimeout=10 \
      "${user}@${ip}" bash <<EOF
      set -e
      echo "→ 停止旧 screen 会话..."
      screen -S "$screen_name" -X quit 2>/dev/null || true

      echo "→ 进入 $dir 并拉取最新代码..."
      cd "$dir"
      git pull origin main

      echo "→ 清理旧的 Python 应用日志..."
      # 清空上次的远程应用日志，以便观察本次启动情况
      > '$log_file'

      echo "→ 启动新的 screen 会话 (日志记录在 $log_file)..."
      # 使用 bash -c 包装命令，这通常能让 screen 更好地分离
      screen -dmS "$screen_name" bash -c "$remote_cmd_string"
EOF

    echo "--- 检查远程 screen 状态 ---"
    # 等待一两秒让 screen 有时间启动
    sleep 2
    # 通过 ssh 检查 screen 列表
    ssh -i "$key" -p "$port" "${user}@${ip}" "screen -ls"
    
    echo "✅ $ip 部署脚本执行完毕 ($(date))"
    echo "请登录到 $ip 并检查 '$log_file' 获取应用启动详情。"

  } &>> "$logfile"

done

echo "🎉 所有节点部署完成！所有日志请查看 $log_dir/ 下相应文件。"