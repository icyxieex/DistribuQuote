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
remote_cmd_string="cd '$dir' && $py_cmd"

log_dir="restart_node_logs"
mkdir -p "$log_dir"

failed_ips=()

for ip in "${ip_list[@]}"; do
  logfile="$log_dir/${ip}.log"
  # 使用 tee 将输出同时写入控制台和日志文件
  {
    echo "=== $ip 部署开始 ($(date)) ==="

    # 使用一个标记来控制是否跳过当前 IP
    SKIP_CURRENT_IP=false

    # 执行 SSH 命令，并在远程检查 git pull
    ssh_output=$(ssh -i "$key" -p "$port" \
      -o StrictHostKeyChecking=no -o ConnectTimeout=10 \
      "${user}@${ip}" bash <<EOF
      set -e
      echo "→ 停止旧 screen 会话..."
      screen -S "$screen_name" -X quit 2>/dev/null || true

      echo "→ 进入 $dir 并拉取最新代码..."
      cd "$dir"
      # 使用 'git pull' 的退出状态码进行判断
      if ! git pull origin main; then
          echo "❌ Git pull 失败！" >&2
          exit 1
      fi
      echo "→ Git pull 成功。"

      echo "→ 启动新的 screen 会话..."
      # 使用 bash -c 包装命令，这通常能让 screen 更好地分离
      screen -dmS "$screen_name" bash -c "$remote_cmd_string"
EOF
    )
    
    # 检查 SSH 命令的退出状态码
    if [ $? -ne 0 ]; then
      echo "❌ $ip 部署 SSH 命令执行失败或 Git pull 失败，跳过此 IP。"
      echo "$ssh_output" # 输出远程命令的错误信息
      SKIP_CURRENT_IP=true
    else
      echo "$ssh_output" # 成功则输出远程命令的正常信息
    fi

    if [ "$SKIP_CURRENT_IP" = true ]; then
      failed_ips+=("$ip")
      echo "--- $ip 部署因错误跳过 ---"
      continue # 跳过当前 IP 的剩余部分
    fi

    echo "--- 检查远程 screen 状态 ---"
    # 等待一两秒让 screen 有时间启动
    sleep 2
    
    # 通过 ssh 检查 screen 列表，并判断是否包含目标 screen
    if ! ssh -i "$key" -p "$port" "${user}@${ip}" "screen -ls | grep -q \"$screen_name\""; then
      echo "❌ $ip 上的 screen 会话 '$screen_name' 未成功启动或不存在，跳过此 IP。"
      SKIP_CURRENT_IP=true
    else
      echo "✅ $ip 上的 screen 会话 '$screen_name' 已成功启动。"
    fi

    if [ "$SKIP_CURRENT_IP" = true ]; then
      failed_ips+=("$ip") # 将失败的 IP 添加到列表
      echo "--- $ip 部署因错误跳过 ---"
      continue # 跳过当前 IP 的剩余部分
    fi
    
    echo "✅ $ip 部署脚本执行完毕 ($(date))"
  } | tee "$logfile"

done

# 部署结果总结
echo -e "\n--- 部署总结 ---"
if [ ${#failed_ips[@]} -gt 0 ]; then
  echo "❌ 以下 IP 部署失败: ${failed_ips[*]}"
else
  echo "🎉 所有节点部署完成！"
fi
echo "所有日志请查看 $log_dir/ 下相应文件。"