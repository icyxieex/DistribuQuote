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
cmd="python nodeMain.py"
log_dir="restart_node_logs"

mkdir -p "$log_dir"

# 顺序部署
for ip in "${ip_list[@]}"; do
  logfile="$log_dir/${ip}.log"
  {
    echo "=== $ip 部署开始 ($(date)) ==="

    ssh -n -i "$key" -p "$port" \
      -o StrictHostKeyChecking=no -o ConnectTimeout=10 \
      "${user}@${ip}" bash <<EOF
      set -e
      echo "→ 停止旧 screen 会话..."
      screen -S "$screen_name" -X quit 2>/dev/null || true
      echo "→ 进入 $dir 并拉取最新代码..."
      cd "$dir"
      git pull origin main
      echo "→ 启动新的 screen 会话..."
      screen -dmS "$screen_name" $cmd
EOF

    echo "✅ $ip 部署成功 ($(date))"
  } &>> "$logfile"

  # 显示本台节点日志末尾（可选）
  echo "---- $ip 日志预览 ----"
  tail -n 5 "$logfile" || true
  echo "------------------------"
done

echo "🎉 所有节点部署完成！所有日志请查看 $log_dir/ 下相应文件。"