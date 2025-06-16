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

log_dir="stop_node_logs"
mkdir -p "$log_dir"

failed_ips=()

for ip in "${ip_list[@]}"; do
  logfile="$log_dir/${ip}.log"
  # 使用 tee 将输出同时写入控制台和日志文件
  {
    echo "=== $ip 停止开始 ($(date)) ==="

    # 使用一个标记来控制是否跳过当前 IP
    SKIP_CURRENT_IP=false

    # 执行 SSH 命令
    ssh_output=$(ssh -i "$key" -p "$port" \
      -o StrictHostKeyChecking=no -o ConnectTimeout=10 \
      "${user}@${ip}" bash <<EOF
      # 检查 screen 会话是否存在
      if screen -ls | grep -q "$screen_name"; then
          echo "→ 停止旧 screen 会话 '$screen_name'..."
          if ! screen -S "$screen_name" -X quit; then
              echo "❌ 停止 screen 会话 '$screen_name' 失败！" >&2
              exit 1 # SSH 命令以失败退出
          fi
          echo "✅ screen 会话 '$screen_name' 已停止。"
      else
          echo "ℹ️ screen 会话 '$screen_name' 不存在或未运行，无需停止。"
      fi
EOF
    )
    
    # 检查 SSH 命令的退出状态码
    if [ $? -ne 0 ]; then
      echo "❌ $ip 停止 SSH 命令执行失败或停止 screen 失败，跳过此 IP。"
      echo "$ssh_output" # 输出远程命令的错误信息
      SKIP_CURRENT_IP=true
    else
      echo "$ssh_output" # 成功则输出远程命令的正常信息
    fi

    if [ "$SKIP_CURRENT_IP" = true ]; then
      failed_ips+=("$ip") # 将失败的 IP 添加到列表
      echo "--- $ip 停止因错误跳过 ---"
      continue # 跳过当前 IP 的剩余部分
    fi
    
    echo "✅ $ip 停止脚本执行完毕 ($(date))"
  } | tee "$logfile"

done

# 部署结果总结
echo -e "\n--- 停止总结 ---"
if [ ${#failed_ips[@]} -gt 0 ]; then
  echo "❌ 以下 IP 停止失败: ${failed_ips[*]}"
else
  echo "🎉 所有节点停止完成！"
fi
echo "所有日志请查看 $log_dir/ 下相应文件。"