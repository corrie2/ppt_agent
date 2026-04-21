$ErrorActionPreference = "Stop"

# Run from repository root: E:\workspace\agentdemo
# Optional: set API key before running.
# $env:KIMIAPIKEY = "your_key"

# Recommended command (local images only)
python .\agent1\ppt_agent.py `
  --title "1234" `
  --paper ".\agent1\fodder\123.pdf" `
  --image-dir ".\agent1\fodder\image" `
  --output "123_4.pptx" `
  --model "kimi2.5" `
  --base-url "https://api.moonshot.cn/v1" `
  --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --footer-text "Internal Use Only"

# If local images are not enough, use this instead:
# python .\agent1\ppt_agent.py `
#   --title "Curator Paper Presentation" `
#   --paper ".\agent1\fodder\curator.pdf" `
#   --image-dir ".\agent1\fodder\image" `
#   --output "curator_demo_web.pptx" `
#   --model "kimi2.5" `
#   --base-url "https://api.moonshot.cn/v1" `
#   --language "zh-CN" `
#   --total-slides 32 `
#   --max-regen 8 `
#   --allow-web-images `
#   --web-image-max 20 `
#   --footer-text "Internal Use Only"

