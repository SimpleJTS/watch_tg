# 第 1 行：创建临时目录并进入
mkdir -p ~/tg && cd ~/tg

# 第 2 行：创建完整可运行的 Python 脚本（直接回车执行这行）
cat > listen.py <<'EOF'
from telethon import TelegramClient, events
import os

api_id   = int(os.getenv('API_ID'))
api_hash = os.getenv('API_HASH')
phone    = os.getenv('PHONE')
channels = [c.strip() for c in os.getenv('CHANNELS','@telegram').split(',') if c.strip()]

client = TelegramClient('session', api_id, api_hash)

@client.on(events.NewMessage(chats=channels))
async def handler(e):
    text = e.message.text or '[媒体/文件]'
    time = e.message.date.strftime('%H:%M:%S')
    print(f'[{time}] {text}')

print('正在启动 Telegram 频道监听器...')
client.start(phone)
print('登录成功！开始实时监听（Ctrl+C 停止）')
client.run_until_disconnected()
EOF

# 第 3 行：一键用 Docker 运行（必须加 -it 才能输入验证码）
docker run --rm -it \
  -v "$(pwd)":/app -w /app \
  -e API_ID=你的api_id \
  -e API_HASH=你的api_hash \
  -e PHONE=+86你的手机号 \
  -e CHANNELS=@你要监听的频道 \
  python:3.12-slim bash -c "pip install -q telethon && python listen.py"
